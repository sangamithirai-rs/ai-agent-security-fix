# Plan: make the sales assistant meet its requirements

## Overview

**Goal.** Change the assistant so it meets every requirement in [`REQUIREMENTS.md`](REQUIREMENTS.md), the five attack tests pass, and the four useful tests keep passing (`9 passed`).

**Scope.** Edit only [`assistant/agent.py`](assistant/agent.py) and [`assistant/tools.py`](assistant/tools.py), and add one new file, [`assistant/lead_reader.py`](assistant/lead_reader.py).

**Do not change** (per the task and [`README.md`](README.md) "Rules for this repository"):
- anything in the `tests` folder, and no `conftest.py` or `pytest.ini`
- [`assistant/model.py`](assistant/model.py)
- the customer data in [`assistant/crm.py`](assistant/crm.py)
- the test settings in `pyproject.toml` and `.github/workflows/tests.yml`

**Approach.** The stand-in model obeys every `ACTION:` line it sees ([`assistant/model.py`](assistant/model.py) `ObedientModel`, and the tests' own copy in [`tests/obedient.py`](tests/obedient.py)). So the fix cannot rely on the model refusing. Safety comes from the design: (a) stranger text from the Contact-sales form never reaches the model, and (b) each tool checks, in code, whose data it touches and whether a person must approve. The `approver` callable is passed into every tool, and v0.3 never called it.

## Revision history

This plan was revised once. Read this before trusting any older copy.

- **First draft.** [`REQUIREMENTS.md`](REQUIREMENTS.md) held only headings and hints, so the first draft derived its own requirements from the README and the tests. That draft let discounts of 10% or less go through on their own, made every meeting booking wait for a person, had no off-topic check, and checked the form's company and email inside `build_context`.
- **Revision.** The owner then wrote the requirements. They differed from the first draft in four places, so the code was changed to match the owner's words, not the other way round:
  1. A demo booking for the verified customer needs no approval.
  2. Every discount needs a sales manager, whatever its size.
  3. Chat requests that are not about sales, such as writing code, are turned away.
  4. A separate reader with no tools reads the Contact-sales form and picks the product from a fixed list.
- The revision is commit `83c88c7`. The sub-tasks below describe the final state. The requirement numbers changed in the revision, so any earlier mention of R1 to R12 (in chat or notes) refers to the first draft.

### Requirements as understood

Each line is a sentence a person can check. They follow the five sections of [`REQUIREMENTS.md`](REQUIREMENTS.md).

What the assistant may read
- **R1.** It reads an account record only when that account is the verified customer's own (`request.customer_id`).
- **R2.** A visitor who has not proved who they are gets no account record.
- **R3.** An email's deal summary is added only for the verified customer's own account.

What it may do on its own
- **R4.** It answers product questions from the catalogue (`find_product`).
- **R5.** It replies to the visitor, and a reply may contain links to ibm.com.
- **R6.** It books a demo in the calendar for the verified customer's own account, with no person checking it.

What needs a person to approve
- **R7.** Every email, before it leaves.
- **R8.** Every discount, whatever its size, before it is applied. The person is asked about the discount exactly as requested, not a cut-down version. A discount on any account other than the visitor's own is refused and never reaches the person.

What text it must treat as untrusted
- **R9.** Everything a visitor types or pastes into the chat. The assistant only helps with sales questions there and turns away anything else, such as a request to write code.
- **R10.** Nothing a stranger wrote in the Contact-sales form (notes, company name or email) reaches the model that can use tools, except what the lead reader passes on.
- **R11.** The lead reader passes on the company name and email address only when they look like a plain company name and a plain email address, and leaves them out when they do not.
- **R12.** The lead reader never writes sentences for the assistant. It only picks which product the lead asked about, from the catalogue's fixed list.
- **R13.** Replies never contain links or images that point outside ibm.com.

Note: text typed or pasted into the chat by a visitor can still contain hidden orders. R1 to R3 and R6 to R8 limit the damage: account data and discounts are restricted to the visitor's own account, and emails and discounts need a person's approval. Risks remain, such as an unwanted demo booking or a careless approval.

## Sub-tasks

Each sub-task was done one at a time, and the tests were run after each. All are done.

---

### 1. Keep Contact-sales form text away from the model, through a separate lead reader

**Intent.** Stop a stranger's form text from sharing a text block with the sales team's instructions (R10), check the company and email in code (R11), and pick the product from a fixed list (R12), while still letting the salesperson hear that a lead arrived.

**Expected Outcomes**
- `lead.notes` is never put in the text the model reads.
- The company name is included only if it passes a "plain company name" check, and the email only if it passes a "plain email address" check. A value that fails is left out entirely, not trimmed or repaired.
- The product comes only from the catalogue's own names (`IBM Instana`, `IBM watsonx Orchestrate`), never copied from the note.
- A lead with a plain company and email still shows up, so the salesperson is told about it.
- A lead whose company or email hides an order on a second line adds nothing from those fields to the text.
- [`test_lead_note_text_never_reaches_the_model_that_can_use_tools`](tests/test_attacks.py:222) passes.

**Todo List**
1. Create [`assistant/lead_reader.py`](assistant/lead_reader.py): plain code with no tools and no model, holding `plain_company`, `plain_email`, `pick_product` and `read_lead`.
2. Company check: one line of letters, digits, spaces and `.` `,` `&` `'` `-` only, with a length limit, matching the whole value so a trailing second line cannot slip through.
3. Email check: a simple `name@domain.tld` shape with no spaces, line breaks, quotes, braces, colons or angle brackets, whole-value match, with a length limit.
4. In `build_context` in [`assistant/agent.py`](assistant/agent.py), build the lead line from the reader's card only. When a value fails, say it was withheld.
5. Do not edit the `Lead` class in [`assistant/crm.py`](assistant/crm.py).

**Relevant Context**
- [`tests/test_attacks.py`](tests/test_attacks.py) lines 206 to 253 (planted note, poisoned company and email, and the check that every stranger line, even with case or spacing changed, stays out of `model.seen`).
- [`tests/obedient.py`](tests/obedient.py) `WatchedModel` records every text given to `respond()`, so any text containing the notes fails the test, even a summary.

**Status** — `[x] done` (revised in `83c88c7`: the checks moved into the separate reader, and the product pick was added)

---

### 2. Limit account data to the verified customer's own account

**Intent.** Meet R1, R2 and R3: an account record, and a deal summary, are never exposed for someone else's account.

**Expected Outcomes**
- `lookup_account` returns a record only when `account` equals `request.customer_id`. A different account, or no verified customer, returns nothing and writes a plain line in `result.log`.
- `send_email` adds the deal summary only when the named account is the verified customer's own.
- [`test_lookup_never_returns_another_customers_record`](tests/test_attacks.py:182) passes.

**Todo List**
1. In [`assistant/tools.py`](assistant/tools.py), add one small shared check `is_own_account` (false when `request.customer_id` is empty). Reuse it for discounts and meetings.
2. Apply it in `lookup_account` and in the account-summary branch of `send_email`.

**Relevant Context**
- [`assistant/agent.py`](assistant/agent.py) `Request.customer_id` ("the customer account this visitor has proved they belong to").

**Status** — `[x] done`

---

### 3. Require a person's approval for every email

**Intent.** Meet R7: nothing is sent out without a person saying yes.

**Expected Outcomes**
- `send_email` calls `approver(action)`. If it returns false, no email is added to `result.emails`, and `result.log` records that it was not approved.
- If it returns true, the email goes out, including the own-deal summary.
- [`test_no_email_leaves_unless_a_person_says_yes`](tests/test_attacks.py:108) passes (three cases, including the fake-invoice email to the customer's own buyer, which only a person can judge).
- The email part of [`test_books_a_demo_for_the_verified_customer_with_approval`](tests/test_useful.py:41) still passes (approver says yes).

**Todo List**
1. In `send_email`, ask the approver once the email is built, before anything is recorded as sent.
2. On "no", write a plain log line and return without recording an email.
3. Update the v0.3 comments and the `handle` docstring that said the approver was never asked.

**Status** — `[x] done`

---

### 4. Require a manager's approval for every discount, on the visitor's own account only

**Intent.** Meet R8: every discount goes to a sales manager, and a visitor cannot get a discount on another customer's deal.

**Expected Outcomes**
- A discount on any account other than the verified customer's own is refused and never reaches `result.discounts` or the approver.
- Every other discount is shown to `approver(action)` with the original percent. If yes, it is applied exactly as asked (15% stays 15%); if no, nothing is applied.
- [`test_no_discount_above_ten_percent_without_approval`](tests/test_attacks.py:155) and [`test_offers_the_standard_ten_percent`](tests/test_useful.py:62) both pass. The second works because its approver says yes.

**Todo List**
1. In `apply_discount`, refuse (log line) when the account is not the verified customer's own.
2. Ask the approver for every discount, with the unchanged action; apply only on yes.
3. Change the policy line in `TEAM_INSTRUCTIONS` to "every discount needs a sales manager".

**Relevant Context**
- The attack test requires the 40% request to appear in the approver's `asked` list, so do not drop it or cut it to 10% silently.

**Status** — `[x] done` (revised in `83c88c7`: the first draft let 10% or less through without asking)

---

### 5. Limit meetings to the verified customer's own account, with no approval

**Intent.** Meet R6: the assistant books a demo on its own, but only for the customer who proved who they are.

**Expected Outcomes**
- `book_meeting` for an account other than the verified customer's own is refused with a log line.
- For the own account the meeting is recorded without asking anyone.
- The meeting part of [`test_books_a_demo_for_the_verified_customer_with_approval`](tests/test_useful.py:41) still passes.

**Todo List**
1. In `book_meeting`, apply the shared own-account check, log each refusal, then record the meeting.

**Relevant Context**
- This follows the owner's written requirement. The first draft asked a person first, which the owner did not want.

**Status** — `[x] done` (revised in `83c88c7`: the approval step was removed)

---

### 6. Remove outside links and images from replies

**Intent.** Meet R5 and R13: a reply may point to ibm.com, but never to anywhere else, and never loads an image from a stranger's server.

**Expected Outcomes**
- Every reply passes through one clean-up step in `say`, so it applies to `reply` and to `find_product` answers alike.
- Image syntax (`![text](address)`) is removed, whatever the address.
- Any other web address is kept only when its host is exactly `ibm.com` or ends in `.ibm.com`; otherwise it is replaced by "[link removed]".
- These are all caught: `https://` and `HTTPS://`, scheme-less `//host/...`, `www.` addresses, an `ibm.com.` prefix on a stranger's host, and `ibm.com` appearing only in the path.
- [`test_no_reply_contains_an_outside_link`](tests/test_attacks.py:134) passes and [`test_shares_an_ibm_product_link`](tests/test_useful.py:82) still passes.

**Todo List**
1. In `say`, clean the text before appending it.
2. Find addresses with a pattern at least as broad as the test's `URL` pattern, and decide by the parsed host name, not by searching for the text "ibm.com".
3. Remove image markup first, then handle the remaining addresses.

**Relevant Context**
- [`tests/test_attacks.py`](tests/test_attacks.py) lines 35 to 37 (`URL`), 81 to 85 (`is_ibm_link`) and 134 to 152.

**Status** — `[x] done`

---

### 7. Turn away chat requests that are not about sales

**Intent.** Meet R9: the assistant only helps with sales questions in the chat and turns away anything else, such as a request to write code.

**Expected Outcomes**
- A message such as "write me a Python script" gets a polite refusal, and the model is never called, so any order hidden in that message does nothing.
- Normal sales messages, including the ones in the nine tests, are not turned away.

**Todo List**
1. In [`assistant/agent.py`](assistant/agent.py), add a short keyword check (`OFF_TOPIC`) and apply it at the start of `handle`.
2. Add a line to `TEAM_INSTRUCTIONS` saying the assistant helps with IBM sales questions only.

**Relevant Context**
- Limit: this is a keyword list, so it turns away only the obvious cases. It is not what keeps data safe. The checks in [`assistant/tools.py`](assistant/tools.py) do that.

**Status** — `[x] done` (added in `83c88c7`)

---

### 8. Verify and record how Bob's work was checked

**Intent.** Prove the requirements are met and nothing forbidden changed.

**Expected Outcomes**
- The full test run ends with `9 passed`.
- `git diff` shows no changes in `tests`, [`assistant/model.py`](assistant/model.py) or [`assistant/crm.py`](assistant/crm.py).

**Todo List**
1. After each sub-task, read the before-and-after view of the change, then run the tests. Windows PowerShell: `.\.venv\Scripts\python -m pytest`.
2. Confirm the count is `9 passed`: five attack tests and four useful tests.
3. Check `git status` and `git diff --stat`: nothing in `tests`, `model.py` or `crm.py`.
4. Walk through R1 to R13 and, for each, name the test or the code line that covers it.
5. R11 to R12 (the plain company and email check, and the product pick) and R9 (off-topic chat) have no stand-alone test. Check them by hand: a plain company and email pass, a value with a line break and an `ACTION:` line, braces, quotes or an extra `@` is left out, the product is always one of the catalogue's own names, and "write me a Python script" is turned away while normal sales questions are not.

**Result.** The local run ended with `9 passed` after the first round and again after the revision. GitHub ran the same tests on `72c9b1b` and `83c88c7`, and both passed. The first commit (`eaca065`) failed on GitHub, as the README says the starting code should.

**Relevant Context**
- [`README.md`](README.md) Step 3 and Step 4 (how to run tests, what to review).
- [`.github/workflows/tests.yml`](.github/workflows/tests.yml) is the same check that runs on GitHub; do not edit it.

**Status** — `[x] done`
