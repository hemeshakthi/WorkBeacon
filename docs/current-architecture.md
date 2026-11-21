# Current Architecture Analysis: LinkedIn Outreach AI v3.1.0 (Phase 0)

**Document Control:**
- **Product:** Ark Abroad Career Intelligence (Baseline: LinkedIn Outreach AI v3.1.0)
- **Specification Date:** 21 November 2026
- **Architecture Baseline:** Manifest V3 Standalone Extension (No Backend, Client-Side Free/BYO-Key Mode)

---

## 1. High-Level Architecture Diagram (Current Baseline)

```
┌────────────────────────────────────────────────────────────────────────┐
│                        CHROME BROWSER ENVIRONMENT                      │
│                                                                        │
│  ┌─────────────────────────┐            ┌───────────────────────────┐  │
│  │   Active LinkedIn Tab   │            │    Extension Action       │  │
│  │  (https://linkedin.com) │            │     (popup.html / JS)     │  │
│  └────────────┬────────────┘            └─────────────┬─────────────┘  │
│               │ (executeScript /                      │                │
│               │  sendMessage)                         │ (sendMessage / │
│               ▼                                       │  storage.local)│
│  ┌─────────────────────────┐                          │                │
│  │    content_script.js    │                          │                │
│  │ • auto-scroll (2400px)  │                          │                │
│  │ • positional DOM scrape │                          │                │
│  │ • India cities hardcoded│                          │                │
│  └────────────┬────────────┘                          │                │
│               │ (DOM JSON)                            │                │
│               ▼                                       ▼                │
│  ┌──────────────────────────────────────────────────────────────────┐  │
│  │              BACKGROUND SERVICE WORKER (background.js)           │  │
│  │                                                                  │  │
│  │  • Router (onMessage)                                            │  │
│  │  • Scraper coordinator                                           │  │
│  │  • normalizeProfile()                                            │  │
│  │  • buildHooks() (string heuristics, 60/90 char truncation)       │  │
│  │  • handleEnrich() [MOCK: fake delay(300), empty companyNews]     │  │
│  │  • localMessage() [Deterministic template, 0 questions, job ask] │  │
│  │  • callClaude() [Direct fetch, haiku-5-5, browser header]        │  │
│  └───────────────┬─────────────────────────────────┬────────────────┘  │
│                  │                                 │                   │
│                  ▼                                 ▼                   │
│     ┌────────────────────────┐        ┌─────────────────────────┐      │
│     │   chrome.storage.local │        │ External Anthropic API  │      │
│     │ • userApiKey (plain)   │        │ (api.anthropic.com/v1)  │      │
│     │ • userName, userBio    │        │ • claude-haiku-5-5      │      │
│     │ • resumeBase64 (UNUSED)│        │ • dangerous browser     │      │
│     │ • recentContacts (max5)│        │   direct header         │      │
│     └────────────────────────┘        └─────────────────────────┘      │
└────────────────────────────────────────────────────────────────────────┘
```

---

## 2. Component-by-Component Dissection

### 2.1 Manifest V3 Declaration (`manifest.json`)
- **Version:** `3.1.0`.
- **Service Worker:** `background.js` runs as an ephemeral background worker. It can be suspended by Chrome at any time when idle.
- **Action Surface:** `default_popup: "popup.html"`. Popups are destroyed when focus shifts away from the popup window, causing complete loss of unsaved input or pipeline state.
- **Permissions:** Requests `activeTab`, `storage`, `tabs`, `scripting`. As identified in the Permission Review, `tabs` is overprivileged and redundant given `activeTab`.

### 2.2 Content Script (`content_script.js`)
- **Lifecycle:** Injected on matching URLs (`https://www.linkedin.com/*`) at `document_idle`.
- **Auto-Scroll Behavior:** Calls `scrapeWithScroll()`, executing sequential `window.scrollTo` jumps down to 800px, 1600px, 2400px, and back to 0. This causes visual jitter for the user and triggers anti-automation flags on LinkedIn.
- **DOM Parsing Strategy:**
  - Name: `h1` text or `document.title.split('|')[0]`.
  - Headline: Scans paragraph tags containing pipe, at-sign, or job keywords (`/manager|engineer|developer.../i`).
  - Experience: Scans `<p>` tags and assumes sequential 3-line or 4-line blocks (`title`, `company`, `duration`, `location`).
  - **India City Hardcoding:** Line 122 tests `remote|onsite|on-site|hybrid|india|bengaluru|mumbai|delhi` to determine whether an experience item spans 4 lines. Fails on Australian cities (Melbourne, Sydney, Brisbane).
  - Activity Posts: Scans paragraph tags in the activity section for text length between 40 and 500 characters, ignoring whether the post is an authored post, a shared repost, or a comment.

### 2.3 Background Service Worker (`background.js`)
- **Routing:** Handles action/type messages:
  - `scrapeProfile`: Queries active tab, sends message to content script or injects if absent.
  - `generateMessage`: Quick Mode generator. Checks for `userApiKey`; routes to `aiMessage()` if present or `localMessage()` if absent.
  - `TEST_API_KEY`: Verifies user's API key by making a live call to Claude Haiku with "Reply with the single word: OK".
  - `RUN_ENRICH`: Simulated L1 + L2 deep mode. Calls `normalizeProfile`, builds 3 string hooks, injects empty `companyNews: []`, waits `delay(300)`, and returns `enrich_complete`.
  - `RUN_GENERATE`: L3 generator. Calls `aiMessage()` or `localMessage()`.
  - `SAVE_RECENT` & `GET_RECENT`: Stale handlers. Duplicates `utils/cache.js`.
- **Text Processing:**
  - `truncate(s, n)`: String slice without word boundary awareness (`s.slice(0, n - 1) + '…'`).
  - `buildHooks()`: Generates at most 3 string hooks from post, title/company, skills, or education.
- **Direct AI Network Fetch:**
  - Endpoint: `https://api.anthropic.com/v1/messages`.
  - Model: `claude-haiku-5-5`.
  - Header: `'anthropic-dangerous-direct-browser-access': 'true'`.
  - Prompt: Directly embeds untrusted scraped text via `JSON.stringify` with no sanitization or prompt-injection defense.

### 2.4 Popup User Interface (`popup.html`, `popup.js`, `popup.css`)
- **Structure:** 3 tabs: `CURRENT`, `RECENT`, `SETTINGS`.
- **Mode Toggle:**
  - `Quick Mode`: Directly scrapes and produces message via local template or single AI call.
  - `Deep Mode`: Displays a 3-layer pipeline panel claiming "OpenAI — Profile Parser (L1)", "OpenAI — Web Enrichment (L2)", and "Message Writer (L3)". These layer descriptions are deceptive mocks—the code never touches OpenAI, never performs web enrichment, and uses local string formatting.
- **Settings & File Storage:**
  - Accepts user's personal Anthropic API key, user name, and user bio.
  - Accepts PDF file upload (up to 4MB) and encodes it as base64 in `pendingResume.base64`, written to `resumeBase64` in `chrome.storage.local`.
  - **Defect:** `resumeBase64` is never read by `background.js` or included in message generation prompts.

### 2.5 Cache Utility (`utils/cache.js`)
- Stores up to 5 contacts in `chrome.storage.local.recentContacts`.
- FIFO queue deduplicated by `profileUrl`.
- No lifecycle status (sent, replied, followed up).
- Terminates at "Copy" action.

---

## 3. Critical Architectural Flaws Identified

1. **Simulated AI Layers ("Deep Mode"):** False UI claims of multi-layer OpenAI parsing and web enrichment.
2. **Unused Resume Storage:** The candidate's resume is stored in base64 in extension storage but completely ignored by all downstream AI workflows.
3. **Prompt Injection Vulnerability:** Scraped profile `about` and `recentPosts` are injected raw into Claude's prompt string without XML/markdown delimiters or data framing.
4. **Credential Exposure:** User's API key is stored in plaintext in browser local storage and transmitted via browser fetch.
5. **No Persistence (Transient Popup):** Navigating or clicking in LinkedIn closes the popup and destroys all active state and drafted messages.
6. **No Shared Candidate Intelligence:** No persistent candidate skill graph, work-rights profile, or verified project evidence.
7. **Disregard for Ark Outreach Policy:** Free-mode templates ask 0 questions and violate first-contact rules by directly requesting jobs and referrals.
