console.log('Job Tracker content script loaded. Listening for apply clicks.');

// --- Confirmation Modal Logic ---
function showConfirmationModal(jobData) {
  // ... (modal code is unchanged) ...
  const existingModal = document.getElementById('job-tracker-confirm-modal');
  if (existingModal) existingModal.remove();

  const modal = document.createElement('div');
  modal.id = 'job-tracker-confirm-modal';
  modal.innerHTML = `
    <div id="job-tracker-modal-content">
      <h3>Log this Application?</h3>
      <p><strong>Position:</strong> ${jobData.position || 'Not found'}</p>
      <p><strong>Company:</strong> ${jobData.company || 'Not found'}</p>
      <p><strong>Job ID:</strong> ${jobData.jobId || 'Not found'}</p>
      <div id="job-tracker-modal-buttons">
        <button id="job-tracker-confirm-yes" class="btn-confirm-yes">✔ Yes, Log it</button>
        <button id="job-tracker-confirm-no" class="btn-confirm-no">✖ No</button>
      </div>
    </div>
  `;
  document.body.appendChild(modal);

  const style = document.createElement('style');
  style.innerHTML = `
    #job-tracker-confirm-modal { position: fixed; top: 0; left: 0; width: 100%; height: 100%; background-color: rgba(0,0,0,0.5); z-index: 10000; display: flex; align-items: center; justify-content: center; }
    #job-tracker-modal-content { background-color: white; padding: 25px; border-radius: 8px; width: 400px; box-shadow: 0 5px 15px rgba(0,0,0,0.3); font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; }
    #job-tracker-modal-content h3 { margin-top: 0; } #job-tracker-modal-content p { margin: 8px 0; }
    #job-tracker-modal-buttons { margin-top: 20px; display: flex; justify-content: flex-end; gap: 10px; }
    #job-tracker-modal-buttons button { border: none; padding: 10px 15px; border-radius: 5px; cursor: pointer; }
    .btn-confirm-yes { background-color: #28a745; color: white; } .btn-confirm-no { background-color: #dc3545; color: white; }
  `;
  document.head.appendChild(style);

  document.getElementById('job-tracker-confirm-yes').addEventListener('click', () => {
    chrome.runtime.sendMessage({ action: 'logJobApplication', data: jobData });
    modal.remove();
  });

  document.getElementById('job-tracker-confirm-no').addEventListener('click', () => {
    modal.remove();
  });
}

// --- Main Logic: Find and Attach Listeners ---
function findAndAttachListeners() {
    const selectors = [
        'a[href*="apply"]', 'button[data-testid*="apply"]',
        '.jobs-apply-button', '#apply_button', '.postings-btn.template-btn-submit',
        '[data-automation-id="adventureButton"]', 'button._applyButton_1w56v_25'
    ];
    const keywords = ['apply', 'easy apply', 'submit application', 'apply now'];

    let elements = Array.from(document.querySelectorAll(selectors.join(', ')));
    document.querySelectorAll('button, a').forEach(el => {
        if (keywords.some(keyword => el.textContent.trim().toLowerCase().includes(keyword))) elements.push(el);
    });

    [...new Set(elements)].forEach(element => {
        if (element.dataset.jobTrackerAttached) return;
        element.dataset.jobTrackerAttached = 'true';
        element.addEventListener('click', () => {
            const jobData = extractJobData();
            showConfirmationModal(jobData);
        }, { once: true });
    });
}

// --- Data Extraction Function (Now includes jobId) ---
function extractJobData() {
  const data = {
    company: null,
    position: null,
    location: null,
    source: null,
    applyUrl: window.location.href,
    jobId: null // Initialize to null
  };
  
  const url = window.location.href;
  
  // LinkedIn
  if (url.includes('linkedin.com/jobs/view')) {
    data.source = 'LinkedIn';
    data.position = document.querySelector('.jobs-unified-top-card__job-title')?.textContent.trim();
    data.company = document.querySelector('.jobs-unified-top-card__company-name a')?.textContent.trim();
    data.location = document.querySelector('.jobs-unified-top-card__job-location')?.textContent.trim();
    const jobIdMatch = url.match(/view\/(\d+)/);
    if (jobIdMatch) data.jobId = jobIdMatch[1];
  }
  // Greenhouse
  else if (url.includes('greenhouse.io')) {
    data.source = 'Greenhouse';
    data.company = document.querySelector('.company-name')?.textContent.trim();
    data.position = document.querySelector('.app-title')?.textContent.trim();
    data.location = document.querySelector('.location')?.textContent.trim();
    const jobIdMatch = url.match(/gh_jid=(\d+)/);
    if (jobIdMatch) data.jobId = jobIdMatch[1];
  }
  // Lever
  else if (url.includes('lever.co')) {
    data.source = 'Lever';
    data.company = document.querySelector('.main-header-text')?.textContent.trim();
    data.position = document.querySelector('.posting-headline h2')?.textContent.trim();
    data.location = document.querySelector('.location')?.textContent.trim();
    const jobIdMatch = url.match(/\/([a-f0-9\-]{36})/);
    if (jobIdMatch) data.jobId = jobIdMatch[1];
  }
  // Amazon Jobs
  else if (url.includes('amazon.jobs')) {
    data.source = 'Amazon Jobs';
    data.position = document.querySelector('h1.job-title')?.textContent.trim();
    data.company = 'Amazon';
    data.location = document.querySelector('.job-location-and-id .job-location')?.textContent.trim();
    data.jobId = document.querySelector('.job-location-and-id .job-id')?.textContent.match(/Job ID:\s*(.*)/i)?.[1].trim();
  }
  
  // --- Generic Fallback for Job ID ---
  if (!data.jobId) {
    const title = document.title;
    const bodyText = document.body.innerText;
    
    // Try to find it in the title or body text
    const genericMatch = title.match(/Job ID:\s*([a-zA-Z0-9\-]+)/i) || 
                         bodyText.match(/Job ID[:\s#]+([a-zA-Z0-9\-_]+)/i) ||
                         bodyText.match(/Requisition ID[:\s#]+([a-zA-Z0-9\-_]+)/i);

    if (genericMatch && genericMatch[1]) {
        data.jobId = genericMatch[1].trim();
    }
  }

  // --- Fallback for other data points ---
  if (!data.position) {
    data.position = document.querySelector('meta[property="og:title"]')?.content.trim() || document.title.split('-')[0].trim();
  }
  if (!data.company) {
    data.company = document.querySelector('meta[property="og:site_name"]')?.content.trim();
  }
  
  return data;
}

// --- Initial Setup ---
chrome.runtime.sendMessage({ action: 'jobPageDetected' });
findAndAttachListeners();
setInterval(findAndAttachListeners, 2000);