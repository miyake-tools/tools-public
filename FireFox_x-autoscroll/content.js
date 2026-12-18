"use strict";

const DEFAULT_SETTINGS = { enabled: true, delaySec: 0.5, unmute: true };
const MIN_VISIBLE_RATIO = 0.6; // 画面に6割以上見えている動画だけを「再生中」とみなす
const END_MARGIN_SEC = 0.4; // 残りがこの秒数を切ったら「再生終了」とみなす
const LOOP_JUMP_SEC = 1; // 再生位置がこれ以上巻き戻ったらループとみなす
const ADVANCE_COOLDOWN_MS = 1500; // 連続スクロール防止
const BELOW_MARGIN_PX = 10; // 現在の動画よりこれ以上下にあるものを「次」とみなす
const SEARCH_MAX_STEPS = 15; // 次の動画を探して1画面ずつ送る最大回数
const SEARCH_STEP_WAIT_MS = 700; // 1画面送った後、投稿の読み込みを待つ時間
const UNMUTE_CHECK_MS = 300; // 音声ONにした後、効いたかを確認するまでの時間
const UNMUTE_LABEL = /unmute|ミュート解除|ミュートを解除/i; // Xの「ミュート解除」ボタンの表記
const PLAYER_SEARCH_DEPTH = 8; // ミュート解除ボタンを探すとき、動画から遡る親要素の段数

let settings = { ...DEFAULT_SETTINGS };
let lastAdvanceAt = 0;
let pendingTimer = null;
let searchToken = 0; // 新しい検索が始まったら古い検索を打ち切るための番号
const lastTimeByVideo = new WeakMap();
const unmuteHandledSrc = new WeakMap(); // 動画ごとに、音声ONを済ませた再生元を覚える

function loadSettings() {
  browser.storage.local
    .get(DEFAULT_SETTINGS)
    .then((stored) => {
      settings = { ...DEFAULT_SETTINGS, ...stored };
    })
    .catch((err) => console.warn("[x-autoscroll] 設定の読み込みに失敗:", err));
}

browser.storage.onChanged.addListener((changes, area) => {
  if (area !== "local") return;
  const updated = Object.fromEntries(
    Object.entries(changes).map(([key, change]) => [key, change.newValue])
  );
  settings = { ...settings, ...updated };
  if (!settings.enabled) cancelPending();
});

const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

function visibleRatio(el) {
  const rect = el.getBoundingClientRect();
  if (rect.height === 0) return 0;
  const top = Math.max(rect.top, 0);
  const bottom = Math.min(rect.bottom, window.innerHeight);
  // 画面より背の高い動画でも、画面を埋めていれば 1 になるようにする
  return Math.max(0, bottom - top) / Math.min(rect.height, window.innerHeight);
}

function isScrollable(el) {
  const { overflowY } = getComputedStyle(el);
  return (overflowY === "auto" || overflowY === "scroll") && el.scrollHeight > el.clientHeight;
}

function findScrollableParent(el) {
  for (let node = el.parentElement; node; node = node.parentElement) {
    if (isScrollable(node)) return node;
  }
  return document.scrollingElement || document.documentElement;
}

// 基準位置より下にある動画のうち、いちばん近いものを返す。
// 間にある文字や画像だけの投稿は、ここで自然に飛ばされる。
function findNextVideo(current, referenceTop) {
  let nearest = null;
  let nearestTop = Infinity;
  for (const v of document.querySelectorAll("video")) {
    if (v === current) continue;
    const rect = v.getBoundingClientRect();
    if (rect.height === 0) continue;
    if (rect.top > referenceTop + BELOW_MARGIN_PX && rect.top < nearestTop) {
      nearest = v;
      nearestTop = rect.top;
    }
  }
  return nearest;
}

// Xのタイムラインは画面から離れた投稿をまだ読み込んでいないことがあるため、
// 次の動画が見つかるまで1画面ずつ送って読み込みを待つ。
async function advanceFrom(video) {
  const token = ++searchToken;
  const container = findScrollableParent(video);

  for (let step = 0; step < SEARCH_MAX_STEPS; step++) {
    if (!settings.enabled || token !== searchToken) return;

    // 画面外へ流れて現在の動画が外された場合は、画面の上端を基準にする
    const referenceTop = video.isConnected ? video.getBoundingClientRect().top : 0;
    const next = findNextVideo(video, referenceTop);
    if (next) {
      next.scrollIntoView({ behavior: "smooth", block: "center" });
      return;
    }

    container.scrollBy({ top: container.clientHeight || window.innerHeight, behavior: "auto" });
    await sleep(SEARCH_STEP_WAIT_MS);
  }
}

function cancelPending() {
  searchToken++;
  if (pendingTimer !== null) {
    clearTimeout(pendingTimer);
    pendingTimer = null;
  }
}

function scheduleAdvance(video) {
  const now = Date.now();
  if (!settings.enabled || pendingTimer !== null) return;
  if (now - lastAdvanceAt < ADVANCE_COOLDOWN_MS) return;
  if (visibleRatio(video) < MIN_VISIBLE_RATIO) return;

  lastAdvanceAt = now;
  pendingTimer = setTimeout(() => {
    pendingTimer = null;
    if (!settings.enabled) return;
    advanceFrom(video).catch((err) => console.warn("[x-autoscroll] スクロールに失敗:", err));
  }, Math.max(0, Number(settings.delaySec) || 0) * 1000);
}

function findUnmuteButton(video) {
  let node = video.parentElement;
  for (let depth = 0; node && depth < PLAYER_SEARCH_DEPTH; depth++, node = node.parentElement) {
    // 別の動画まで含む範囲に来たら、その動画のボタンを押さないよう打ち切る
    if (node.querySelectorAll("video").length > 1) break;
    const button = [...node.querySelectorAll("[aria-label]")].find((el) =>
      UNMUTE_LABEL.test(el.getAttribute("aria-label"))
    );
    if (button) return button;
  }
  return null;
}

// Xは自動再生をミュートで始めるので、画面の中心に来た動画ごとに1回だけ音声をONにする。
// 1回だけにしているのは、その後ユーザーが自分でミュートした場合はそれを尊重するため。
function unmuteOnce(video) {
  if (!settings.unmute) return;
  const src = video.currentSrc || video.src;
  if (unmuteHandledSrc.get(video) === src) return;
  if (visibleRatio(video) < MIN_VISIBLE_RATIO) return;
  unmuteHandledSrc.set(video, src);
  if (!video.muted && video.volume > 0) return;

  // Xのボタンを押すと画面上のスピーカー表示も揃う。見つからなければ動画を直接操作する。
  const button = findUnmuteButton(video);
  if (button) button.click();
  else video.muted = false;

  setTimeout(() => {
    if (video.muted) video.muted = false;
    if (video.volume === 0) video.volume = 1;
    // ブラウザが音声付き自動再生を止めた場合は、ミュートに戻して再生だけは続ける
    if (video.paused) {
      video.play().catch(() => {
        video.muted = true;
        return video.play();
      }).catch((err) => console.warn("[x-autoscroll] 再生の再開に失敗:", err));
    }
  }, UNMUTE_CHECK_MS);
}

// Xの動画やGIFはループ再生されることがあり、その場合 "ended" が発火しない。
// 「残りわずか」になった時点、または大きく巻き戻った（＝ループした）時点を再生終了とみなす。
function onTimeUpdate(event) {
  const video = event.target;
  if (!(video instanceof HTMLVideoElement) || video.paused) return;

  unmuteOnce(video);

  const prev = lastTimeByVideo.get(video) ?? 0;
  const now = video.currentTime;
  lastTimeByVideo.set(video, now);

  const { duration } = video;
  if (!Number.isFinite(duration) || duration <= 1) return;

  const nearEnd = now >= duration - END_MARGIN_SEC;
  const looped = prev - now >= LOOP_JUMP_SEC && prev >= duration * 0.8;
  if (nearEnd || looped) scheduleAdvance(video);
}

function onEnded(event) {
  if (event.target instanceof HTMLVideoElement) scheduleAdvance(event.target);
}

// メディアイベントはバブリングしないのでキャプチャで拾う（後から追加される動画にも効く）
document.addEventListener("timeupdate", onTimeUpdate, true);
document.addEventListener("ended", onEnded, true);

loadSettings();
