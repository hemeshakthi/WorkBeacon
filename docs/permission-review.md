# Permission and Platform Review: LinkedIn Outreach AI (Phase 0 Audit)

**Document Control:**
- **Product:** Ark Abroad Career Intelligence (formerly LinkedIn Outreach AI v3.1.0)
- **Specification Date:** 21 November 2026
- **Auditor:** Antigravity (Phase 0 Baseline Audit)
- **Status:** Baseline Completed

---

## 1. Inventory of Declared Permissions (`manifest.json`)

The supplied `manifest.json` declares the following API permissions and host permissions:

```json
{
  "manifest_version": 3,
  "name": "LinkedIn Outreach AI",
  "version": "3.1.0",
  "permissions": [
    "activeTab",
    "storage",
    "tabs",
    "scripting"
  ],
  "host_permissions": [
    "https://www.linkedin.com/*",
    "https://api.anthropic.com/*"
  ]
}
```

---

## 2. Granular Permission Analysis & Least-Privilege Assessment

| Permission / Host | Current Code Usage | Necessary for Current Baseline? | Principle of Least Privilege Assessment & Recommendation |
| :--- | :--- | :--- | :--- |
| **`activeTab`** | Invoked when popup is opened; grants access to the current tab URL and title. | **Yes** | **Keep.** Compliant with least privilege. Grants temporary access upon explicit user gesture without permanent background snooping. |
| **`storage`** | Used in `popup.js`, `background.js`, and `utils/cache.js` via `chrome.storage.local`. | **Yes** | **Keep.** Necessary for local caching. Must be restricted in later phases to ensure no unencrypted secrets or sensitive visa data are written to unencrypted storage. |
| **`tabs`** | Used in `background.js:59`: `chrome.tabs.query({ active: true, currentWindow: true })`. | **No (Redundant)** | **Remove.** When a user clicks an extension action, `activeTab` already provides access to `chrome.tabs.query` for the active tab in the current window. Declaring `"tabs"` grants broad access to every tab in the browser (triggering Chrome Web Store installation warnings) and is unnecessary. |
| **`scripting`** | Used in `background.js:70`: `chrome.scripting.executeScript({ target: { tabId }, files: ['content_script.js'] })`. | **Conditional** | **Phase out.** Currently used as an auto-fallback if content script injection fails. As the product moves to Side Panel with user-assisted context capture and manual paste, programmatic code injection into arbitrary tabs should be eliminated. |
| **`https://www.linkedin.com/*`** | Content script declaration and matching for `content_script.js`. | **High Risk** | **Constrain / Re-architect.** LinkedIn's User Agreement (Section 8.2) strictly prohibits automated scraping and third-party extensions that interact with the LinkedIn DOM. Automated scrolling and element harvesting present ban risks for candidate accounts. Evolving to user-initiated capture / paste eliminates scraping risk. |
| **`https://api.anthropic.com/*`** | Used in `background.js:212`: direct fetch to Anthropic messages endpoint. | **High Risk** | **Eliminate in Backend Phase.** Making direct AI calls from the browser exposes user API keys in plaintext and uses `'anthropic-dangerous-direct-browser-access': 'true'`. Once the Ark FastAPI backend proxy is introduced, all AI inference is proxied server-side. This host permission will be deleted completely. |

---

## 3. Platform Compliance & Regulatory Assessment

### 3.1 LinkedIn User Agreement Compliance (Section 8.2)
- **Current Defect:** `content_script.js` contains `scrapeWithScroll()`, which automatically triggers three synthetic scroll events down to 2400px and back to top, followed by DOM traversal of `<section>`, `<h1>`, `<p>`, and `<span>` elements.
- **Risk:** LinkedIn deploys client-side heuristics and rate-limiting sensors that detect automated scrolling and DOM traversal by extensions. Accounts detected using unapproved automation or scraping extensions risk restriction or permanent suspension.
- **Compliance Mandate:**
  1. Remove all auto-scrolling (`window.scrollTo`).
  2. Discontinue background DOM scraping.
  3. Adopt a user-initiated capture model: active tab URL/title capture with user-confirmed paste of role/company context, or permitted official integrations.

### 3.2 Chrome Web Store Policy Compliance
- **Single Purpose Policy:** The extension must have a single, clearly defined user-facing purpose.
- **User Data Privacy & Permissions Minimization:** Extensions must request only the minimum necessary permissions. Removing `"tabs"` and eliminating direct Anthropic host permissions significantly improves review approval probability and user trust.
- **Side Panel Transition:** Chrome's official Manifest V3 Side Panel API (`chrome.sidePanel`) is fully supported and recommended over transient popups for workflow extensions that require persistent state while browsing.

### 3.3 Australian Privacy Principles (OAIC APP 3 & APP 1.7–1.8)
- **APP 3 (Data Minimisation):** The extension currently captures raw About sections and past posts without user redaction or filtering.
- **Mandate:** Only collect and process information reasonably necessary. Separate candidate career profiles from sensitive work-rights/visa verification documents. Exclude raw immigration grant files and passport numbers from general LLM prompts.
