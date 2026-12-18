"use strict";

const MENU_ID = "copy-tab-title";

browser.runtime.onInstalled.addListener(() => {
  browser.menus.create({
    id: MENU_ID,
    title: "タブのタイトルをコピー",
    contexts: ["tab"],
  });
});

// 複数のタブを選択した状態で、そのうちの1つを右クリックした場合は、選択中のタブすべてのタイトルを改行区切りでコピーする
async function collectTitles(clickedTab) {
  if (!clickedTab.highlighted) return [clickedTab.title];
  const highlighted = await browser.tabs.query({ windowId: clickedTab.windowId, highlighted: true });
  return highlighted.length > 1 ? highlighted.map((tab) => tab.title) : [clickedTab.title];
}

browser.menus.onClicked.addListener(async (info, tab) => {
  if (info.menuItemId !== MENU_ID || !tab) return;
  try {
    const titles = await collectTitles(tab);
    await navigator.clipboard.writeText(titles.join("\n"));
  } catch (err) {
    console.error("[copy-tab-title] コピーに失敗:", err);
  }
});
