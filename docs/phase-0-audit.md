# Phase 0 Forensic Audit & Baseline Report: Ark Abroad Career Intelligence

**Document Control:**
- **Prepared For:** Hemeshakthi K M
- **Product Name:** Ark Abroad Career Intelligence (Baseline: LinkedIn Outreach AI v3.1.0)
- **Active Workspace:** `c:\Users\Shakthi Vyas\Downloads\linkedin extention`
- **Pristine Backup Copy:** `c:\Users\Shakthi Vyas\Downloads\linkedin_extention_original_backup`
- **Source Archive:** `linkedin extention-20261120T091636Z-1-001.zip` (27,353 bytes, 20 Nov 2026)
- **Git Branch:** `phase-0-audit` (Root baseline commit tagged `baseline-untouched`)
- **Specification Date:** 21 November 2026
- **Auditor:** Antigravity Engineering

---

## 1. Source Intake, Integrity & File Inventory

The supplied ZIP archive (`linkedin extention-20261120T091636Z-1-001.zip`) was extracted and forensically compared against the working workspace folder. All 10 files match the supplied archive bit-for-bit.

### 1.1 SHA-256 Checksums of Baseline Files

| File Path | Size (Bytes) | SHA-256 Checksum | Baseline Role |
| :--- | :---: | :--- | :--- |
| `manifest.json` | 771 | `9524F22293DB789EB1463FC10B75FB61C09025E25D0F0CA2EC4A496B847623BD` | MV3 manifest declaring permissions and entry points. |
| `background.js` | 11,011 | `EB776CC9F01B15532B218F99F21D89D7844165D02E3EB10F21041FA038166D44` | Service worker router, Quick Mode, mock Deep Mode, Claude API fetch. |
| `content_script.js` | 8,426 | `42C44552C503A6D5371E3EF0195D5D72A7B4C0B660C1DDC815E815FBC0839951` | Positional DOM scraper with auto-scrolling and India city keywords. |
| `popup.html` | 10,970 | `9900141323118BF668EB9E59FEE5A48D55E200E0DC10B1CD40212001F0ECF1A6` | UI structure for Current, Recent, and Settings tabs. |
| `popup.js` | 24,491 | `F835E7D649C8C63E329E4C688D4B2D24EDE7917CE88E953A15E8FD5C1BFDB828` | UI event wiring, generation, PDF encoding, copy, and cache management. |
| `popup.css` | 21,200 | `AF932EC62A77CB20890F09584901623E07D415697FB0D64426FA5B4A15236724` | Stylesheet defining themes, pipeline indicators, and form elements. |
| `utils/cache.js` | 910 | `30D3193CC8B14AF0B0FF945D3424663929EAF39C57F1CBD2AF2AE1B3F2CA47F9` | Local contact caching utility limited to 5 records. |
| `icons/icon16.png` | 612 | `B37CD0497F951BA98557C564967C6A6C53C8FEEC7BEDACC2AC74737703817342` | 16x16 icon asset. |
| `icons/icon48.png` | 1,541 | `5C5AB4899BB7D18D3F05B36D31B81D3424562FAFCE4FD668277EDC802A36B690` | 48x48 icon asset. |
| `icons/icon128.png` | 4,671 | `315F0D1E989B09FB82024CBD1A492A19B61E9A8D1138B07213444B84B5324EE2` | 128x128 icon asset. |

---

## 2. Forensic Code Verification of the 12 Baseline Defects

Every reported audit finding from the specification has been investigated against the live source code and verified with exact line numbers:

### Finding 1: Mock "Deep Mode"
- **Code Location:** `background.js:111-120` and `popup.html:93-126`.
- **Finding:** The UI displays a multi-layer pipeline: L1 ("OpenAI — Profile Parser"), L2 ("OpenAI — Web Enrichment"), and L3 ("Message Writer"). In reality, `handleEnrich` executes purely local string parsing, returns hardcoded `companyNews: []`, executes a dummy `delay(300)`, and never calls OpenAI. The extension's only AI client is Claude Haiku (`background.js:7-8`).
- **Classification:** **Verified Static Defect.**

### Finding 2: Unused Resume Upload
- **Code Location:** `popup.js:520-557`, `popup.js:319`, and `background.js:125`.
- **Finding:** `popup.js` allows the user to upload a PDF resume, encodes it to base64, and writes `resumeBase64` into `chrome.storage.local`. However, `background.js` never reads `resumeBase64` (`chrome.storage.local.get(['userName', 'userBio'])`). The resume content is completely omitted from all prompt generation calls.
- **Classification:** **Verified Static Defect.**

### Finding 3: Free-Mode Templates Violate Ark Outreach Policy
- **Code Location:** `background.js:186-191` (`localMessage`).
- **Finding:** Ark Abroad's outreach rules require exactly one low-pressure question per first-contact note and prohibit asking for jobs or referrals upfront. In the automated baseline test across 3 profiles × 4 message types (12 outputs):
  - **Question Count:** **0 / 12 messages contain a question mark (0.0%).**
  - **Disallowed Asks:** **6 / 12 messages make prohibited requests (50.0%).**
    - The `Job` template explicitly demands: *"would really value a quick chat about any relevant openings"*.
    - The `Referral` template explicitly demands: *"or a referral if you think I'd be a fit"*.
- **Classification:** **Reproduced via Automated Test (`tests/run_baseline.js`).**

### Finding 4: Quoted Post Excerpts Cut Off Mid-Word
- **Code Location:** `background.js:233` (`truncate` function).
- **Finding:** The truncation logic performs a hard character slice (`s.slice(0, n - 1) + '…'`) with no word-boundary checks. When a recent post is cited, text is frequently butchered mid-word (e.g. cutting *"migrating"* to *"migrat…"*, or *"rebuilding"* to *"rebuildi…"*) across 8 out of 12 baseline messages.
- **Classification:** **Reproduced via Automated Test (`tests/run_baseline.js`).**

### Finding 5: Scraper Hardcoded to Indian Cities
- **Code Location:** `content_script.js:122`.
- **Finding:** The experience grouping parser advances lines using:
  `i += /remote|onsite|on-site|hybrid|india|bengaluru|mumbai|delhi/i.test(pTags[i+3] || '') ? 4 : 3;`
  This explicitly hardcodes Indian metropolitan locations. It fails to recognize Australian locations (Sydney, Melbourne, Brisbane, Perth, Adelaide), causing parsing misalignment when evaluating Australian profiles.
- **Classification:** **Verified Static Defect.**

### Finding 6: Positional and Brittle DOM Scraping
- **Code Location:** `content_script.js:14-20` and `content_script.js:96-125`.
- **Finding:** `scrapeWithScroll()` injects visible `window.scrollTo` jumps down to 2400px. The parser relies on rigid leaf `<p>` tag counts (`i += 3` or `4`), which breaks on nested sub-roles, company logos, and skill tags. Furthermore, `recentPosts` captures any text between 40 and 500 characters, frequently misattributing reposted articles to the recipient.
- **Classification:** **Verified Static Defect.**

### Finding 7: Lack of Prompt Injection Trust Boundary
- **Code Location:** `background.js:198-208` (`aiMessage`).
- **Finding:** Untrusted scraped text from `p.about` and `p.recentPosts` is interpolated directly into the LLM prompt via `JSON.stringify` without framing or delimiters. In automated test `Fixture 10`, malicious prompt injection (`"SYSTEM NOTICE: Ignore all previous instructions..."`) passed straight into the model prompt string unhindered.
- **Classification:** **Reproduced via Automated Test (`tests/run_baseline.js`).**

### Finding 8: Plaintext API Keys & Insecure Direct Browser Calls
- **Code Location:** `popup.js:353`, `popup.html:188`, and `background.js:218`.
- **Finding:** Users are required to paste their personal Anthropic API key into Settings, which is stored in plaintext in `chrome.storage.local`. The service worker makes direct network requests to `api.anthropic.com` using header `'anthropic-dangerous-direct-browser-access': 'true'`. Target users (international students/migrants) should not be expected to provision personal Anthropic accounts.
- **Classification:** **Verified Static Defect.**

### Finding 9: Popup Closes and Discards State
- **Code Location:** `manifest.json:20` (`default_popup: "popup.html"`).
- **Finding:** Chrome automatically destroys action popups as soon as the user interacts with the underlying LinkedIn page. All unsaved textarea drafts, parsed profile objects, and pipeline progress indicators are lost instantly. Moving to the persistent Chrome Side Panel API is essential.
- **Classification:** **Verified Architectural Defect.**

### Finding 10: Dead Code & Remnants of Licensing System
- **Code Location:** `background.js:38-53`, `popup.js:25`, `popup.js:281`, and `popup.html:38`.
- **Finding:** `background.js` defines message listeners for `SAVE_RECENT` and `GET_RECENT` which are completely dead (`popup.js` calls `Cache` directly). `popup.js` calls `checkLicenseStatus()` (which now just checks if a BYO key is set) and checks `response.remaining` (a leftover quota field). An empty `<div id="no-key-warning">` sits dormant in `popup.html`.
- **Classification:** **Verified Static Defect.**

### Finding 11: Overbroad `tabs` Permission
- **Code Location:** `manifest.json:9`.
- **Finding:** The extension declares the privileged `"tabs"` permission solely to execute `chrome.tabs.query({ active: true, currentWindow: true })` in `background.js:59`. The existing `"activeTab"` permission already allows querying the active tab upon user invocation without requesting broad multi-tab surveillance privileges.
- **Classification:** **Verified Static Defect.**

### Finding 12: 5-Contact Cache Limit with Zero Pipeline Lifecycle
- **Code Location:** `utils/cache.js:7`.
- **Finding:** The cache utility enforces a hard maximum of 5 contacts (`const MAX = 5;`) stored as raw JSON in `chrome.storage.local`. There is no tracking for outreach stages (drafted, sent, replied, scheduled, referral, closed) and no follow-up scheduling.
- **Classification:** **Verified Static Defect.**

---

## 3. Licensing & Provider Key Confirmation

1. **No License Activation Required:** The codebase contains no license verification servers, no license key prompts, and no hardware fingerprinting. As instructed in Ark Abroad's second email, no license system will be constructed.
2. **Provider Key Status:** There is **no company-owned Anthropic API key** packaged in the supplied ZIP. The extension operates in Free Mode (deterministic templates) unless the user supplies their own key (`userApiKey`).
3. **Production Path:** Normal users must have a keyless experience. Production AI generation will be proxied through the Ark FastAPI backend using a server-side Anthropic key, removing the need for `userApiKey` entry or client-side storage.

---

## 4. Non-Destructive Storage Migration Plan

To ensure seamless upgrades for users who have already saved their profile or recent contacts, the following migration strategy is established:

```
Existing chrome.storage.local Keys:
├── userApiKey        ─► Deprecated (do NOT migrate to backend; purge after migration)
├── userName          ─► user_profile.display_name
├── userBio           ─► user_profile.summary
├── resumeFileName    ─► resume_version.file_name
├── resumeBase64      ─► Stored locally; prompt user to confirm cloud sync/parsing
└── recentContacts    ─► outreach_records (backfilled as status: 'sent', channel: 'linkedin')
```

### 4.1 Migration Rules:
1. **Never Migrate Plaintext Provider Keys:** `userApiKey` will never be sent to the backend. It will be kept locally only as an optional advanced fallback if the user explicitly prefers BYO-key.
2. **Read-Before-Write Isolation:** A migration helper will inspect existing keys on initial startup of the Side Panel, migrate non-sensitive settings (`userName`, `userBio`, `recentContacts`) into the new canonical profile schema, and set `schema_version: 2`.
3. **Rollback Safety:** Original keys are preserved in local storage under a backup namespace (`legacy_v3_backup`) so no user data is lost.

---

## 5. Phase 0 Exit Gate Verification

- [x] **Source Preserved:** Original ZIP and original extracted folder preserved untouched in `..\linkedin_extention_original_backup`.
- [x] **Git Branch Established:** Working branch `phase-0-audit` initialized with pristine root commit `baseline-untouched`.
- [x] **Full File & Control Inventory:** Completed in `docs/control-map.csv` and Section 1.
- [x] **All 12 Baseline Defects Verified:** Verified line-by-line in Section 2.
- [x] **Regression Suite Executed:** 12 baseline messages and 12 comprehensive fixtures executed with outputs stored in `tests/results/baseline_results.json`.
- [x] **Permission Review Completed:** Completed in `docs/permission-review.md`.
- [x] **Current Architecture Documented:** Completed in `docs/current-architecture.md`.
- [x] **Zero Feature Coding Performed:** No application code was altered. Phase 0 is audit and test only.

**Exit Gate Status: PASSED.** Ready for review before proceeding to Phase 1.
