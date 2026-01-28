document.addEventListener('DOMContentLoaded', () => {
  // --- Get references to HTML elements ---
  const pageUrlEl = document.getElementById('pageUrl');
  const trackedCountEl = document.getElementById('trackedCount');
  const logButton = document.getElementById('logCurrentPage');
  const recentListEl = document.getElementById('recentList');
  const settingsForm = document.getElementById('settingsForm');
  const webhookUrlEl = document.getElementById('webhookUrl');

  // --- Load initial state when popup opens ---

  // 1. Display the current tab's URL
  chrome.tabs.query({ active: true, currentWindow: true }, (tabs) => {
    const currentTab = tabs[0];
    if (currentTab && currentTab.url) {
      pageUrlEl.textContent = currentTab.url.length > 50 ? currentTab.url.slice(0, 47) + '...' : currentTab.url;
      pageUrlEl.title = currentTab.url;
    } else {
      logButton.disabled = true;
      pageUrlEl.textContent = 'No active tab found.';
    }
  });

  // 2. Load saved data from storage
  chrome.storage.local.get(['trackedJobs', 'webhookUrl'], (result) => {
    const trackedJobs = result.trackedJobs || [];
    trackedCountEl.textContent = trackedJobs.length;
    webhookUrlEl.value = result.webhookUrl || '';
    updateRecentList(trackedJobs);
  });

  // --- Event Listeners ---

  // 1. "Log This Page" button click
  logButton.addEventListener('click', () => {
    logButton.textContent = 'Logging...';
    logButton.disabled = true;

    // Tell background.js to start the logging process
    chrome.runtime.sendMessage({ action: 'logFromPopup' }, (response) => {
      if (chrome.runtime.lastError) {
        logButton.textContent = 'Error';
        console.error('Error:', chrome.runtime.lastError.message);
      } else {
        logButton.textContent = 'Logged!';
      }
      setTimeout(() => {
        logButton.textContent = 'Log This Page';
        logButton.disabled = false;
      }, 1500);
    });
  });

  // 2. Save settings when the form is submitted
  settingsForm.addEventListener('submit', (e) => {
    e.preventDefault(); // Prevent form from reloading the page
    const webhookUrl = webhookUrlEl.value;
    chrome.storage.local.set({ webhookUrl }, () => {
      // Provide visual feedback
      const saveBtn = document.getElementById('saveSettings');
      saveBtn.textContent = 'Saved!';
      setTimeout(() => {
        saveBtn.textContent = 'Save';
      }, 1000);
    });
  });

  // --- Helper Functions ---
  function updateRecentList(jobs) {
    if (jobs.length === 0) {
      recentListEl.innerHTML = '<li class="empty">No applications tracked yet.</li>';
      return;
    }
    // Display the last 5 tracked jobs
    recentListEl.innerHTML = jobs.slice(-5).reverse().map(job =>
      `<li><a href="${job.url}" title="${job.url}" target="_blank">${job.position || 'Unknown'} at ${job.company || 'Unknown'}</a></li>`
    ).join('');
  }
});
