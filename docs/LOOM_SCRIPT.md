# Ark Abroad Career Intelligence - Loom Walkthrough Script

**Video Duration**: 5–7 Minutes  
**Audience**: Senior Engineering Reviewers, Product Leadership, Compliance & QA  
**Tone**: Honest, Technical, Evidence-Grounded, Direct

---

## Part 1: The Original Flaw & Candidate Pain (0:00 - 1:00)

**Visual**:
- Show legacy Chrome popup with brittle scraping buttons and plaintext API key inputs.

**Spoken Script**:
> "Earlier iterations of LinkedIn companion extensions suffered from three fundamental flaws:
> 1. They relied on brittle DOM scraping and auto-scroll scripts that trigger account restrictions and violate platform boundaries.
> 2. They used unverified AI prompts that hallucinated candidate experience and made pushy referral demands to complete strangers on first contact.
> 3. They blurred the line between general advice and Australian migration law, dangerously telling international students they were 'eligible' for visas without official source grounding.
>
> Today, I'm going to demonstrate Ark Abroad v4.0.0 — rebuilt from the ground up on Manifest V3 Side Panel, an evidence-grounded candidate architecture, deterministic Australian work-rights tracking, and a strict human-in-the-loop workflow."

---

## Part 2: Manifest V3 Side Panel & Verified Candidate Grounding (1:00 - 2:15)

**Visual**:
- Open Google Chrome and activate the **Ark Abroad Side Panel**.
- Navigate to the **Profile** view.

**Spoken Script**:
> "Notice first that we operate inside Chrome's persistent Side Panel. The extension stays open alongside your browser tabs without closing unexpectedly when you click away.
>
> Here in the Candidate Profile, we have one canonical candidate record. Notice the **Evidence Status** boundary:
> Every project claim — like our `LedgerMesh` consensus engine — has a problem, solution, quantified outcome, and public proof link.
> Crucially, candidate claims start as `unconfirmed`. Our backend enforces a hard gate: **unconfirmed claims are strictly blocked from AI outreach citations**. Only after the candidate explicitly confirms the proof links does it become eligible for message drafting."

---

## Part 3: Australian Job Matching & Cautious Work-Rights (2:15 - 3:30)

**Visual**:
- Navigate to the **Jobs** tab.
- Click **Use This Tab** on an Australian engineering opening (e.g. Atlassian or Canva).
- Show the requirement breakdown and then open the **Work Rights** tab.

**Spoken Script**:
> "When evaluating target jobs, observe our platform boundary in action:
> Clicking 'Use This Tab' reads only the URL and page title via the `activeTab` permission. We do **not** harvest or scrape the page DOM. The candidate pastes the job description text for review.
>
> When we click **Analyse Opportunity**, the engine parses mandatory versus preferred qualifications and compares them against our confirmed project evidence cards.
>
> Now, look at how we handle Australian work rights:
> We distinguish between **job advertisement wording** and **authoritative individual status**. We explicitly state that job ads are not personalised migration assessments.
> In our Work Rights tab, for international students under Condition 8105, we provide a multi-employer shift calculator that aggregates hours across a Monday-starting fortnight. But we never store passport credentials or guarantee visa eligibility. VEVO remains the sole authoritative record."

---

## Part 4: Ark Outreach Copilot & Deterministic Quality Gate (3:30 - 4:45)

**Visual**:
- Navigate to the **Network** tab.
- Select a contact and click **Draft Outreach**.
- Select **Informational Chat**.
- Point out the 7 green quality check chips.

**Spoken Script**:
> "Now let's examine the outreach copilot, aligned with Ark Abroad's proven networking methodology.
> We select **Informational Chat**. Notice the generated draft:
> - It is strictly under 100 words.
> - It asks exactly **ONE** genuine, low-pressure question about architecture.
> - It contains **zero premature asks**: no job requests, no referral demands, and no unsolicited resume links to strangers.
>
> Notice these 7 quality gate chips: Word Count, Question Count, Early Ask Check, Evidence Grounding. If any check fails, the backend triggers one bounded repair cycle.
> And observe our **Zero Auto-Send** policy: The extension never broadcasts messages. The user reviews the draft, clicks 'Copy Draft', manually sends it on LinkedIn, and explicitly clicks 'Mark as Sent'."

---

## Part 5: Reply Copilot, Reminders & Next Best Action (4:45 - 5:45)

**Visual**:
- Click **Paste Reply**.
- Paste a positive inbound reply.
- Click **Analyse Inbound Reply**.
- Show the scheduled reminder and then open the **Today** view.

**Spoken Script**:
> "When a contact replies, we paste their response into the Reply Copilot.
> Our classifier deterministically categorizes the message into one of 11 canonical intents — in this case, `positive interest`. It extracts commitments, advances the relationship stage, and lets us schedule a durable follow-up reminder.
>
> Now, when we return to the **Today** screen:
> Our Next Best Action engine immediately updates. It presents concrete, prioritized next steps based on real records — without fake countdown timers or false urgency."

---

## Part 6: Empirical Benchmarks & Reviewer Handoff (5:45 - 6:30)

**Visual**:
- Show the test terminal with `Ran 118 tests ... OK` and audit scripts passing.

**Spoken Script**:
> "Finally, let's verify system integrity:
> All 118 Python backend tests and all 10 Chrome client test suites pass with 100% success.
> Our secret scanner reports zero exposed keys or direct browser AI calls.
> All 153 HTML controls are wired with zero null-dereference errors.
>
> Ark Abroad v4.0.0 is measurable, secure, compliant, and ready for reviewer inspection. Thank you."
