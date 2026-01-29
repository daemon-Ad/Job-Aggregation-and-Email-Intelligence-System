// --- Badge Management ---
// Show a badge when a job page is detected
chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
  if (message.action === 'jobPageDetected') {
    // Show a badge on the extension icon
    chrome.action.setBadgeText({ text: '!', tabId: sender.tab.id });
    chrome.action.setBadgeBackgroundColor({ color: '#0066cc', tabId: sender.tab.id });
  }
});

// Clear the badge when the user navigates to a different tab
chrome.tabs.onActivated.addListener((activeInfo) => {
  chrome.action.setBadgeText({ text: '', tabId: activeInfo.tabId });
});

// Listen for the popup asking to log a job
chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
  if (message.action === 'logFromPopup') {
    chrome.tabs.query({ active: true, currentWindow: true }, (tabs) => {
      const activeTab = tabs[0];
      if (activeTab) {
        // Inject and execute the content script to get data
        chrome.scripting.executeScript({
          target: { tabId: activeTab.id },
          files: ['content.js']
        }, () => {
          // After injecting, send a message to the content script telling it to run
          chrome.tabs.sendMessage(activeTab.id, { action: 'extractJobData' }, (response) => {
            if (chrome.runtime.lastError) {
              console.error('Error getting data from content script:', chrome.runtime.lastError.message);
              sendResponse({ status: 'error', message: chrome.runtime.lastError.message });
            } else {
              console.log('Background received data:', response.jobData);
              // The content script now sends the data back to the main listener below
            }
          });
        });
      }
    });
    return true; // Keep message channel open for async response
  }

  // This listener handles the data sent back from content.js
  if (message.action === 'logJobApplication') {
    const jobData = { ...message.data, url: sender.tab.url, title: sender.tab.title };
    sendToBackend(jobData);
    updateTrackedJobs(jobData); // Update storage for the popup
    sendResponse({ status: 'success' });
  }
  return true;
});

// --- API Communication ---

const DEFAULT_WEBHOOK_URL = "http://localhost:5679/webhook/ef639907-3887-45a9-a5db-5654ffab87a9"

function sendToBackend(data) {
  chrome.storage.local.get(['webhookUrl'], (result) => {
    const url = result.webhookUrl;
    if (!url) {
      console.error('Webhook URL not set. Please configure it in the extension popup.');
      // Optionally notify user that URL is not set
      chrome.notifications.create({
        type: 'basic',
        iconUrl: 'icons/icon48.png',
        title: 'Configuration Needed',
        message: 'Please set your n8n webhook URL in the extension settings.'
      });
      return;
    }

    fetch(url, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data)
    })
    .then(response => {
      if (!response.ok) throw new Error(`HTTP error! Status: ${response.status}`);
      return response.json();
    })
    .then(result => {
      console.log('Successfully sent to backend:', result);
      chrome.notifications.create({
        type: 'basic',
        iconUrl: 'icons/icon48.png',
        title: 'Job Application Logged',
        message: `Tracked: ${data.position || 'Unknown'} at ${data.company || 'Unknown'}`
      });
    })
    .catch(error => {
      console.error('Error sending to backend:', error);
      // We can implement a retry mechanism here if needed
    });
  });
}

// --- Storage Management ---
function updateTrackedJobs(newJob) {
  chrome.storage.local.get(['trackedJobs'], (result) => {
    const trackedJobs = result.trackedJobs || [];
    // Add the new job and keep only the most recent 20
    const updatedJobs = [newJob, ...trackedJobs].slice(0, 20);
    chrome.storage.local.set({ trackedJobs: updatedJobs });
  });
}
