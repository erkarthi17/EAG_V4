const MENU_ID = "opslens-investigate";

chrome.runtime.onInstalled.addListener(() => {
  chrome.contextMenus.create({
    id: MENU_ID,
    title: "Investigate with OpsLens",
    contexts: ["selection"],
  });
  chrome.sidePanel.setPanelBehavior({ openPanelOnActionClick: true });
});

chrome.contextMenus.onClicked.addListener((info, tab) => {
  if (info.menuItemId !== MENU_ID || !tab) return;
  // open() must run synchronously inside the user gesture, before any await.
  chrome.sidePanel.open({ tabId: tab.id });
  chrome.storage.session.set({
    selection: { text: info.selectionText || "", ts: Date.now() },
  });
});
