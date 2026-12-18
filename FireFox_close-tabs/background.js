"use strict";

const PARENT_ID = "close-tabs";

// 各メニュー項目と「閉じる対象かどうか」の判定。ピン留めタブは常に残す。
const ACTIONS = {
  "close-right": { title: "右側のタブをすべて閉じる", shouldClose: (tab, clicked) => tab.index > clicked.index },
  "close-left": { title: "左側のタブをすべて閉じる", shouldClose: (tab, clicked) => tab.index < clicked.index },
  "close-others": { title: "その他のタブをすべて閉じる", shouldClose: (tab, clicked) => tab.id !== clicked.id },
};

browser.runtime.onInstalled.addListener(() => {
  browser.menus.create({ id: PARENT_ID, title: "タブをまとめて閉じる", contexts: ["tab"] });
  for (const [id, { title }] of Object.entries(ACTIONS)) {
    browser.menus.create({ id, parentId: PARENT_ID, title, contexts: ["tab"] });
  }
});

async function findTabsToClose(actionId, clickedTab) {
  const { shouldClose } = ACTIONS[actionId];
  const tabs = await browser.tabs.query({ windowId: clickedTab.windowId });
  return tabs.filter((tab) => !tab.pinned && shouldClose(tab, clickedTab));
}

// 閉じるタブがない項目は灰色にする
browser.menus.onShown.addListener(async (info, tab) => {
  if (!info.contexts.includes("tab") || !tab) return;
  try {
    const counts = await Promise.all(
      Object.keys(ACTIONS).map(async (id) => [id, (await findTabsToClose(id, tab)).length])
    );
    for (const [id, count] of counts) {
      browser.menus.update(id, { enabled: count > 0 });
    }
    browser.menus.refresh();
  } catch (err) {
    console.error("[close-tabs] メニューの更新に失敗:", err);
  }
});

browser.menus.onClicked.addListener(async (info, tab) => {
  if (!(info.menuItemId in ACTIONS) || !tab) return;
  try {
    const targets = await findTabsToClose(info.menuItemId, tab);
    if (targets.length > 0) await browser.tabs.remove(targets.map((t) => t.id));
  } catch (err) {
    console.error("[close-tabs] タブを閉じられませんでした:", err);
  }
});
