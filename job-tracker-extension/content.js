// Immediately notify the background script that a job page has been detected
// This allows the background script to show a badge on the extension icon
chrome.runtime.sendMessage({ action: 'jobPageDetected' });

// This script runs on job application pages and extracts relevant data.
console.log('Job Tracker content script loaded and ready to extract data.');

// Function to extract job data from the current page
function extractJobData() {
  const data = {
    company: null,
    position: null,
    location: null,
    source: null,
    applyUrl: window.location.href // Default to current URL
  };
  
  const url = window.location.href;
  
  // --- LinkedIn ---
  if (url.includes('linkedin.com/jobs/view')) {
    data.source = 'LinkedIn';
    // Using a more specific selector for the main job title and company
    data.position = document.querySelector('h1.job-details-jd-header__title')?.textContent.trim() ||
                    document.querySelector('.jobs-unified-top-card__job-title')?.textContent.trim();
    data.company = document.querySelector('.job-details-jd-header__company-name a')?.textContent.trim() ||
                   document.querySelector('.jobs-unified-top-card__company-name a')?.textContent.trim();
    data.location = document.querySelector('.job-details-jd-header__location')?.textContent.trim() ||
                    document.querySelector('.jobs-unified-top-card__job-location')?.textContent.trim();
    // LinkedIn "Easy Apply" or direct apply buttons
    data.applyUrl = document.querySelector('a[data-job-id][data-apply-url]')?.href || url;
  }
  
  // --- Lever ---
  else if (url.includes('lever.co')) {
    data.source = 'Lever';
    data.company = document.querySelector('.main-header-text')?.textContent.trim();
    data.position = document.querySelector('.posting-headline h2')?.textContent.trim();
    data.location = document.querySelector('.location')?.textContent.trim();
    data.applyUrl = document.querySelector('.postings-btn.template-btn-submit.cerulean')?.href || url;
  }
  
  // --- Greenhouse ---
  else if (url.includes('greenhouse.io')) {
    data.source = 'Greenhouse';
    data.company = document.querySelector('.company-name')?.textContent.trim();
    data.position = document.querySelector('#header .app-title')?.textContent.trim();
    data.location = document.querySelector('.location')?.textContent.trim();
    data.applyUrl = document.querySelector('.app-button')?.href || url;
  }
  
  // --- Workday / MyWorkdayJobs ---
  else if (url.includes('workday.com') || url.includes('myworkdayjobs.com')) {
    data.source = 'Workday';
    // Workday selectors can be complex and often rely on data-automation-id
    data.position = document.querySelector('[data-automation-id="jobPostingHeader"]')?.textContent.trim() ||
                    document.querySelector('.WDQW.JobHeader')?.textContent.trim();
    data.company = document.querySelector('[data-automation-id="jobHeader"] .gwt-Label')?.textContent.trim() ||
                    document.querySelector('.GWTC.companyName')?.textContent.trim(); // Fallback for older workday
    data.location = document.querySelector('[data-automation-id="locations"]')?.textContent.trim() ||
                    document.querySelector('.GWTC.location')?.textContent.trim();
    // Workday apply button logic can be tricky; often a multi-step form. Default to current URL.
  }
  
  // --- Ashby ---
  else if (url.includes('ashbyhq.com')) {
    data.source = 'Ashby';
    data.position = document.querySelector('h1[data-ph-id="ph-page-container-h1"]')?.textContent.trim() ||
                    document.querySelector('h2._title_86jzd_1')?.textContent.trim();
    data.company = document.querySelector('a._company_86jzd_25')?.textContent.trim() ||
                    document.querySelector('._companyName_86jzd_1')?.textContent.trim();
    data.location = document.querySelector('div._location_86jzd_29')?.textContent.trim() ||
                    document.querySelector('div[data-ph-id="ph-page-container-div"] span')?.textContent.trim();
    data.applyUrl = document.querySelector('a._applyButton_86jzd_1')?.href || url;
  }

  // --- Workable ---
  else if (url.includes('workable.com')) {
    data.source = 'Workable';
    data.position = document.querySelector('.job-header h1')?.textContent.trim();
    data.company = document.querySelector('.job-header h2 span[itemprop="name"]')?.textContent.trim();
    data.location = document.querySelector('.job-header p[itemprop="addressLocality"]')?.textContent.trim();
    data.applyUrl = document.querySelector('#job-apply-button')?.href || url;
  }

  // --- iCIMS ---
  else if (url.includes('icims.com')) {
    data.source = 'iCIMS';
    data.position = document.querySelector('.iCIMS_JobTitle')?.textContent.trim();
    data.company = document.querySelector('.iCIMS_JobsTable.iCIMS_Header table span[itemprop="name"]')?.textContent.trim() ||
                   document.title.split(' - ')[0].trim(); // Fallback
    data.location = document.querySelector('.iCIMS_JobLocation')?.textContent.trim();
    data.applyUrl = document.querySelector('.iCIMS_Anchor_Button.iCIMS_ApplyButton')?.href || url;
  }

  // --- BambooHR ---
  else if (url.includes('bamboohr.com/jobs')) {
    data.source = 'BambooHR';
    data.position = document.querySelector('#job-title')?.textContent.trim();
    data.company = document.querySelector('.company-name-text')?.textContent.trim() ||
                   document.querySelector('#company-name')?.textContent.trim();
    data.location = document.querySelector('#location-text')?.textContent.trim() ||
                    document.querySelector('.location-text')?.textContent.trim();
    data.applyUrl = document.querySelector('#apply-button')?.href || url;
  }

  // --- SmartRecruiters ---
  else if (url.includes('smartrecruiters.com')) {
    data.source = 'SmartRecruiters';
    data.position = document.querySelector('.job-title')?.textContent.trim();
    data.company = document.querySelector('.company-name a')?.textContent.trim() ||
                   document.querySelector('.company-name')?.textContent.trim();
    data.location = document.querySelector('.job-location')?.textContent.trim();
    data.applyUrl = document.querySelector('.apply-button')?.href || url;
  }

  // --- Indeed ---
  else if (url.includes('indeed.com/viewjob')) {
    data.source = 'Indeed';
    data.position = document.querySelector('.jobsearch-JobInfoHeader-title')?.textContent.trim();
    data.company = document.querySelector('div.jobsearch-CompanyReview--link a')?.textContent.trim() ||
                   document.querySelector('[data-testid="inlineHeader-companyName"]')?.textContent.trim();
    data.location = document.querySelector('[data-testid="inlineHeader-jobLocation"]')?.textContent.trim();
    data.applyUrl = document.querySelector('.indeed-apply-button')?.href || url; // Easy Apply
  }

  // --- Glassdoor ---
  else if (url.includes('glassdoor.com/Job/')) {
    data.source = 'Glassdoor';
    data.position = document.querySelector('[data-test="jobTitle"]')?.textContent.trim() ||
                    document.querySelector('.css-1g5l6ep.e1tiznh30')?.textContent.trim();
    data.company = document.querySelector('[data-test="employerName"]')?.textContent.trim() ||
                   document.querySelector('.employerName')?.textContent.trim();
    data.location = document.querySelector('[data-test="location"]')?.textContent.trim() ||
                    document.querySelector('.location')?.textContent.trim();
    data.applyUrl = document.querySelector('.applyButton')?.href || url;
  }

  // Fallback: Try to get data from generic meta tags or title if platform-specific extraction fails
  if (!data.position) {
    data.position = document.querySelector('meta[property="og:title"]')?.content.trim() ||
                    document.querySelector('meta[name="twitter:title"]')?.content.trim() ||
                    document.title.split('-')[0].trim();
  }
  if (!data.company) {
    data.company = document.querySelector('meta[property="og:site_name"]')?.content.trim() ||
                   document.querySelector('meta[name="application-name"]')?.content.trim();
  }
  if (!data.location) {
    data.location = document.querySelector('meta[name="geo.placename"]')?.content.trim();
  }
  
  return data;
}

// Listen for messages from the background script
chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
  if (message.action === 'extractJobData') {
    const jobData = extractJobData();
    // Send extracted data back to the background script
    chrome.runtime.sendMessage({
      action: 'logJobApplication',
      data: jobData
    });
    // Send a response to the sender (background script) that we've processed the request
    sendResponse({ status: 'data_extracted', jobData: jobData });
  }
});
