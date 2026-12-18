"use strict";

const DEFAULT_SETTINGS = { enabled: true, delaySec: 0.5 };
const SHORTS_PATH_PREFIX = "/shorts/";
const MIN_VISIBLE_RATIO = 0.6; // 画面に6割以上見えている動画だけを「再生中」とみなす
const END_MARGIN_SEC = 0.4; // 残りがこの秒数を切ったら「再生終了」とみなす
const LOOP_JUMP_SEC = 1; // 再生位置がこれ以上巻き戻ったらループとみなす
const ADVANCE_COOLDOWN_MS = 1500; // 連続スクロール防止

let settings = { ...DEFAULT_SETTINGS };
let lastAdvanceAt = 0;
let pendingTimer = null;
// YouTube は同じ <video> 要素を使い回して次のショートを再生するため、
// 直前の再生位置は「どのショートのものか（URL）」とセットで覚えておく
let lastPlayback = { path: "", time: 0 };

function loadSettings() {
  browser.storage.local
    .get(DEFAULT_SETTINGS)
    .then((stored) => {
      settings = { ...DEFAULT_SETTINGS, ...stored };
    })
    .catch((err) => console.warn("[YT-autoscroll] 設定の読み込みに失敗:", err));
}

browser.storage.onChanged.addListener((changes, area) => {
  if (area !== "local") return;
  const updated = Object.fromEntries(
    Object.entries(changes).map(([key, change]) => [key, change.newValue])
  );
  settings = { ...settings, ...updated };
  if (!settings.enabled) cancelPending();
});

function isShortsPage() {
  return location.pathname.startsWith(SHORTS_PATH_PREFIX);
}

// 通常動画のプレーヤーやミニプレーヤーではなく、ショート内の動画かどうか
function isShortsVideo(el) {
  return el instanceof HTMLVideoElement && el.closest("ytd-shorts") !== null;
}

function visibleRatio(el) {
  const rect = el.getBoundingClientRect();
  if (rect.height === 0) return 0;
  const top = Math.max(rect.top, 0);
  const bottom = Math.min(rect.bottom, window.innerHeight);
  return Math.max(0, bottom - top) / Math.min(rect.height, window.innerHeight);
}

function clickNextButton() {
  const button = document.querySelector(
    "ytd-shorts #navigation-button-down button, ytd-shorts #navigation-button-down a"
  );
  if (!button || button.disabled) return false;
  button.click();
  return true;
}

function scrollToNextReel() {
  const active = document.querySelector("ytd-shorts ytd-reel-video-renderer[is-active]");
  const next = active?.nextElementSibling;
  if (next) {
    next.scrollIntoView({ behavior: "smooth", block: "start" });
    return true;
  }
  const container = document.querySelector("ytd-shorts #shorts-inner-container");
  if (!container) return false;
  container.scrollBy({ top: container.clientHeight, behavior: "smooth" });
  return true;
}

// 「次の動画」ボタンが一番確実。見つからないときはスクロールで次へ進める
function advance() {
  if (!isShortsPage()) return;
  if (clickNextButton() || scrollToNextReel()) return;
  console.warn("[YT-autoscroll] 次のショートへ進む方法が見つかりませんでした");
}

function cancelPending() {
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
  const startPath = location.pathname;
  pendingTimer = setTimeout(() => {
    pendingTimer = null;
    // 待っている間にユーザーが自分で次へ進んでいたら何もしない
    if (settings.enabled && location.pathname === startPath) advance();
  }, Math.max(0, Number(settings.delaySec) || 0) * 1000);
}

// ショートはループ再生されるため "ended" が発火しない。
// 「残りわずか」になった時点、または大きく巻き戻った（＝ループした）時点を再生終了とみなす。
function onTimeUpdate(event) {
  const video = event.target;
  if (!isShortsPage() || !isShortsVideo(video) || video.paused) return;

  const path = location.pathname;
  const prev = lastPlayback.path === path ? lastPlayback.time : 0;
  const now = video.currentTime;
  lastPlayback = { path, time: now };

  const { duration } = video;
  if (!Number.isFinite(duration) || duration <= 1) return;

  const nearEnd = now >= duration - END_MARGIN_SEC;
  const looped = prev - now >= LOOP_JUMP_SEC && prev >= duration * 0.8;
  if (nearEnd || looped) scheduleAdvance(video);
}

function onEnded(event) {
  if (isShortsPage() && isShortsVideo(event.target)) scheduleAdvance(event.target);
}

// メディアイベントはバブリングしないのでキャプチャで拾う。
// YouTube はページ遷移なしで画面を切り替えるため、ショート以外のページでも常に待ち受けておく。
document.addEventListener("timeupdate", onTimeUpdate, true);
document.addEventListener("ended", onEnded, true);

loadSettings();
