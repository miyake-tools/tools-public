"use strict";

const DEFAULT_SETTINGS = { enabled: true, delaySec: 0.5 };
const MIN_VISIBLE_RATIO = 0.6; // 画面に6割以上見えている動画だけを「再生中」とみなす
const END_MARGIN_SEC = 0.4; // 残りがこの秒数を切ったら「再生終了」とみなす
const LOOP_JUMP_SEC = 1; // 再生位置がこれ以上巻き戻ったらループとみなす
const ADVANCE_COOLDOWN_MS = 1500; // 連続スクロール防止

let settings = { ...DEFAULT_SETTINGS };
let lastAdvanceAt = 0;
let pendingTimer = null;
const lastTimeByVideo = new WeakMap();

function loadSettings() {
  browser.storage.local
    .get(DEFAULT_SETTINGS)
    .then((stored) => {
      settings = { ...DEFAULT_SETTINGS, ...stored };
    })
    .catch((err) => console.warn("[insta-autoscroll] 設定の読み込みに失敗:", err));
}

browser.storage.onChanged.addListener((changes, area) => {
  if (area !== "local") return;
  const updated = Object.fromEntries(
    Object.entries(changes).map(([key, change]) => [key, change.newValue])
  );
  settings = { ...settings, ...updated };
  if (!settings.enabled) cancelPending();
});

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

function findNextVideo(current) {
  const currentTop = current.getBoundingClientRect().top;
  return [...document.querySelectorAll("video")].find(
    (v) => v !== current && v.getBoundingClientRect().top > currentTop + 10
  );
}

function advanceFrom(video) {
  const next = findNextVideo(video);
  if (next) {
    next.scrollIntoView({ behavior: "smooth", block: "center" });
    return;
  }
  // 次の動画がまだ読み込まれていない場合は1画面分スクロールして読み込みを促す
  const container = findScrollableParent(video);
  container.scrollBy({ top: container.clientHeight || window.innerHeight, behavior: "smooth" });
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
  pendingTimer = setTimeout(() => {
    pendingTimer = null;
    if (settings.enabled) advanceFrom(video);
  }, Math.max(0, Number(settings.delaySec) || 0) * 1000);
}

// Instagramのリールはループ再生されるため "ended" が発火しない。
// 「残りわずか」になった時点、または大きく巻き戻った（＝ループした）時点を再生終了とみなす。
function onTimeUpdate(event) {
  const video = event.target;
  if (!(video instanceof HTMLVideoElement) || video.paused) return;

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
