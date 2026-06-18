// background service worker
chrome.sidePanel.setPanelBehavior({ openPanelOnActionClick: true });

// 监听来自content script的消息
chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
    if (message.type === 'data_collected') {
        console.log('收到数据:', message.data);
    }
});

console.log('简历采集助手 - background已启动');
