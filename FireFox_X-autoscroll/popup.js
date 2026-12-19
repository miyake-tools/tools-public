"use strict";

const DEFAULT_SETTINGS = { enabled: true, delaySec: 0.5, unmute: true };
const MAX_DELAY_SEC = 30;

const enabledInput = document.getElementById("enabled");
const delayInput = document.getElementById("delaySec");
const unmuteInput = document.getElementById("unmute");

function save(partial) {
  browser.storage.local
    .set(partial)
    .catch((err) => console.warn("[x-autoscroll] 設定の保存に失敗:", err));
}

browser.storage.local
  .get(DEFAULT_SETTINGS)
  .then((stored) => {
    enabledInput.checked = Boolean(stored.enabled);
    delayInput.value = stored.delaySec;
    unmuteInput.checked = Boolean(stored.unmute);
  })
  .catch((err) => console.warn("[x-autoscroll] 設定の読み込みに失敗:", err));

enabledInput.addEventListener("change", () => save({ enabled: enabledInput.checked }));
unmuteInput.addEventListener("change", () => save({ unmute: unmuteInput.checked }));

delayInput.addEventListener("change", () => {
  const value = Number(delayInput.value);
  const clamped = Number.isFinite(value) ? Math.min(Math.max(value, 0), MAX_DELAY_SEC) : DEFAULT_SETTINGS.delaySec;
  delayInput.value = clamped;
  save({ delaySec: clamped });
});
