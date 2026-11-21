'use strict';

/**
 * Ark Abroad Career Intelligence - Content Script (Phase 4 Safe Context Capture)
 * 
 * POLICY NOTICE:
 * In strict compliance with LinkedIn Terms of Service, anti-scraping guidelines,
 * and user account safety protections:
 * - Prohibited DOM scraping, profile harvesting, and auto-scrolling are decommissioned.
 * - Tab references (URL and Title only) are captured exclusively via chrome.tabs/activeTab.
 * - Recipient details, observed public work, and job descriptions are entered or pasted
 *   directly by the user into the Side Panel with transparent pre-send review.
 */

chrome.runtime.onMessage.addListener((msg, sender, sendResponse) => {
  if (msg.action === 'scrapeProfile' || msg.action === 'captureContext') {
    sendResponse({
      success: true,
      data: {
        notice: 'Automated DOM scraping is disabled per LinkedIn policy. Please paste profile details manually in the Side Panel.',
        url: window.location.href,
        title: document.title
      }
    });
    return true;
  }
});
