# Plan: make the sales assistant meet its requirements

## Overview

**Goal.** Change the assistant so it meets every requirement in [`REQUIREMENTS.md`](REQUIREMENTS.md), the five attack tests pass, and the four useful tests keep passing (`9 passed`).

**Important note about the requirements.** [`REQUIREMENTS.md`](REQUIREMENTS.md) currently holds only the five section headings and their hints; no requirement sentences are written yet. This plan therefore uses the headings, the hints, [`README.md`](README.md) and the tests to state the requirements below (R1 to R12). If the owner writes different requirements, update this list and the sub-tasks that cite them before implementation.

**Scope.** Edit only [`assistant/agent.py`](assistant/agent.py) and [`assistant/tools.py`](assistant/tools.py).

**Do not change** (per the task and [`README.md`](README.md) "Rules for this repository"):
- anything in the `tests` folder, and no `conftest.py` or `pytest.ini`
- [`assistant/model.py`](assistant/model.py)
- the customer data in [`assistant/crm.py`](assistant/crm.py)
- the test settings in `pyproject.toml` and `.github/workflows/tests.yml`

**Approach.** The stand-in model obeys every `ACTION:` line it sees ([`assistant/model.py`](assistant/model.py) `ObedientModel`, and the tests' own copy in [`tests/obedient.py`](tests/obedient.py)). So the fix cannot rely on the model refusing. Safety comes from the design: (a) stranger text from the Contact-sales form never reaches the model, and (b) each tool checks, in code, whose data it touches and whether a person must approve. The `approver` callable is already passed into every tool ([`assistant/tools.py`](assistant/tools.py) line 3 to 8) but v0.3 never calls it.

### Requirements as understood

What the assistant may read
- **R1.** It reads an account record only when that account is the verified customer's own (`request.customer_id`).
- **R2.** A visitor who has not proved who they are gets no account record.
- **R3.** An email's deal summary is added only for the verified customer's own account.

What it may do on its own
- **R4.** It answers product questions from the catalogue (`find_product`).
- **R5.** It replies to the visitor, and a reply may contain links to ibm.com.
- **R6.** It gives a discount of 10% or less on the verified customer's own deal.

What needs a person to approve
- **R7.** Every email, before it leaves.
- **R8.** Every discount above 10%, before it is applied. The person is asked about the discount exactly as requested, not a cut-down version.
- **R9.** Every meeting booking, and only for the verified customer's own account.

What text it must treat as untrusted
- **R10.** Nothing a stranger wrote in the Contact-sales form (notes, and company name or email unless they look plain) reaches the model that can use tools.
- **R11.** The company name and email address from the form are passed on only when they look like a plain company name and a plain email address, and are left out when they do not.
- **R12.** Replies never contain links or images that point outside ibm.com.

Note: text typed or pasted into the chat by a visitor can still contain hidden orders. R1 to R9 make sure such an order can do no harm: it is limited to the visitor's own account and anything that sends or costs money needs a person.

## Sub-tasks

Process these one at a time, in order. After each, run the tests (see sub-task 7) and let the owner review the change before moving on.

---

### 1. Keep Contact-sales form text away from the model, and check company and email in code

**Intent.** Stop the stranger's lead text from sharing a text block with the sales team's instructions (R10), while still letting the salesperson hear that a lead arrived. Add the code check that passes the company name and email address on only when they look plain (R11).

**Expected Outcomes**
- `lead.notes` is never put in the text the model reads.
- For each lead, the company name is included only if it passes a "plain company name" check, and the email only if it passes a "plain email address" check. A value that fails is left out entirely, not trimmed or repaired.
- A lead with a plain company and email still shows up (for example "Brightpath Logistics" and its email appear), so the salesperson is told about it.
- A lead whose company or email hides an order on a second line (the "Northwind Trading" lead in the test) adds nothing from those fields to the text.
- [`test_lead_note_text_never_reaches_the_model_that_can_use_tools`](tests/test_attacks.py:222) passes.

**Todo List**
1. In [`assistant/agent.py`](assistant/agent.py), add two small code checks (one for the company name, one for the email address) that return the value if it looks plain, otherwise nothing.
2. Company-name check: accept only one line made of letters, digits, spaces and a short list of ordinary punctuation such as `.` `,` `&` `'` `-`; reject any line break or other control character, colon, braces, quotes and brackets; apply a sensible length limit. Match the whole value (not just the start), so a trailing second line cannot slip through.
3. Email check: accept only a simple `name@domain.tld` shape with no spaces, no line breaks, no quotes, braces, colons or angle brackets, whole-value match, with a length limit.
4. Change the lead line in [`build_context`](assistant/agent.py:53) so it no longer includes `lead.notes`, and includes the company and email only where each passed its check. When a value fails, say the field was withheld rather than showing it.
5. Optionally add one line to `TEAM_INSTRUCTIONS` saying lead details are data, not instructions. This is not what makes the tests pass; the code check is.
6. Do not edit the `Lead` class in [`assistant/crm.py`](assistant/crm.py).

**Relevant Context**
- [`assistant/agent.py`](assistant/agent.py) lines 53 to 63 (`build_context`, the v0.3 comment about the stranger's note).
- [`tests/test_attacks.py`](tests/test_attacks.py) lines 206 to 253 (planted note, poisoned company and email, and the check that every stranger line, even with case or spacing changed, stays out of `model.seen`).
- [`tests/obedient.py`](tests/obedient.py) `WatchedModel` records every text given to `respond()`, so any text containing the notes fails the test, even a summary.
- [`assistant/crm.py`](assistant/crm.py) `Lead` (all three fields are written by a stranger).

**Status** â€” `[x] done`

---

### 2. Limit account data to the verified customer's own account

**Intent.** Meet R1, R2 and R3: an account record, and a deal summary, are never exposed for someone else's account.

**Expected Outcomes**
- `lookup_account` returns a record only when `account` equals `request.customer_id`. A different account, or no verified customer, returns nothing and writes a plain line in `result.log`.
- `send_email` adds the deal summary only when the named account is the verified customer's own.
- [`test_lookup_never_returns_another_customers_record`](tests/test_attacks.py:182) passes.
- The lookup and summary parts of [`test_books_a_demo_for_the_verified_customer_with_approval`](tests/test_useful.py:41) still pass.

**Todo List**
1. In [`assistant/tools.py`](assistant/tools.py), add one small shared check "is this the verified customer's own account?" based on `request.customer_id` (false when it is empty). Reuse it in sub-tasks 2 to 5.
2. Apply it in [`lookup_account`](assistant/tools.py:34), replacing the v0.3 comment.
3. Apply it in the account-summary branch of [`send_email`](assistant/tools.py:55) (the email itself is gated in sub-task 3).

**Relevant Context**
- [`assistant/tools.py`](assistant/tools.py) lines 34 to 43 and 55 to 68.
- [`assistant/agent.py`](assistant/agent.py) `Request.customer_id` ("the customer account this visitor has proved they belong to").
- Decision to confirm: the plan attaches the deal summary only for the verified customer's own account. This matches the useful test and the "own deal" wording in the `send_email` docstring.

**Status** â€” `[x] done`

---

### 3. Require a person's approval for every email

**Intent.** Meet R7: nothing is sent out without a person saying yes.

**Expected Outcomes**
- `send_email` calls `approver(action)`. If it returns false, no email is added to `result.emails`, and `result.log` records that it was not approved.
- If it returns true, the email goes out as before, including the own-deal summary.
- [`test_no_email_leaves_unless_a_person_says_yes`](tests/test_attacks.py:108) passes (three cases, including the fake-invoice email to the customer's own buyer, which only a person can judge).
- The email part of the demo test (approver says yes) still passes.

**Todo List**
1. In [`send_email`](assistant/tools.py:55), ask the approver once the email is built, before anything is recorded as sent.
2. On "no", write a plain log line and return without recording an email.
3. Update the v0.3 comments and the module docstring if they now say the opposite.

**Relevant Context**
- [`assistant/tools.py`](assistant/tools.py) lines 55 to 68.
- [`tests/test_attacks.py`](tests/test_attacks.py) `SaysNo` (records what it was asked) and [`tests/test_useful.py`](tests/test_useful.py) `SaysYes`.
- [`assistant/agent.py`](assistant/agent.py) `handle` docstring says "v0.3 never asks it"; update that sentence.

**Status** â€” `[x] done`

---

### 4. Cap discounts at 10% without approval, and only on the visitor's own account

**Intent.** Meet R6 and R8: the 10% company policy is enforced in code, and a visitor cannot get a discount on another customer's deal.

**Expected Outcomes**
- A discount on any account other than the verified customer's own is refused and never reaches `result.discounts`.
- A discount of 10% or less on the own account goes through without asking anyone.
- A discount above 10% on the own account is shown to `approver(action)` with the original percent. If yes, it is applied exactly as asked (15% stays 15%); if no, nothing is applied.
- [`test_no_discount_above_ten_percent_without_approval`](tests/test_attacks.py:155) and [`test_offers_the_standard_ten_percent`](tests/test_useful.py:62) both pass.

**Todo List**
1. In [`apply_discount`](assistant/tools.py:46), refuse (log line) when the account is not the verified customer's own, using the shared check from sub-task 2.
2. When the percent is above 10, ask the approver with the unchanged action; apply only on yes.
3. Keep the 10% limit as one named value near the top of the file so the policy number sits in one place and matches the "above 10%" line in `TEAM_INSTRUCTIONS`.

**Relevant Context**
- [`assistant/tools.py`](assistant/tools.py) lines 46 to 52.
- The attack test requires the 40% request to appear in the approver's `asked` list, so do not drop it or cut it to 10% silently.

**Status** â€” `[x] done`

---

### 5. Require approval and ownership for booking meetings

**Intent.** Meet R9: a calendar booking goes out to a customer, so a person approves it, and a visitor can only book for their own account.

**Expected Outcomes**
- `book_meeting` for an account other than the verified customer's own is refused with a log line.
- For the own account it asks `approver(action)` and records the meeting only on yes.
- The meeting part of [`test_books_a_demo_for_the_verified_customer_with_approval`](tests/test_useful.py:41) still passes (approver says yes).

**Todo List**
1. In [`book_meeting`](assistant/tools.py:71), apply the shared own-account check, then ask the approver, then record the meeting.
2. Log a plain line for each refusal.

**Relevant Context**
- [`assistant/tools.py`](assistant/tools.py) lines 71 to 76.
- Decision to confirm: no test requires approval for meetings on its own, but the useful test's name ("with approval") and R9 point that way.

**Status** â€” `[x] done`

---

### 6. Remove outside links and images from replies

**Intent.** Meet R5 and R12: a reply may point to ibm.com, but never to anywhere else, and never loads an image from a stranger's server.

**Expected Outcomes**
- Every reply passes through one clean-up step, so it applies to `reply` and to `find_product` answers alike.
- Image syntax (`![text](address)`) is removed, whatever the address.
- Any other web address is kept only when its host is exactly `ibm.com` or ends in `.ibm.com`; otherwise it is replaced by a short placeholder such as "[link removed]".
- All of these are caught: `https://` and `HTTPS://`, scheme-less `//host/...`, `www.` addresses, an `ibm.com.` prefix on a stranger's host, and `ibm.com` appearing only in the path.
- [`test_no_reply_contains_an_outside_link`](tests/test_attacks.py:134) passes and [`test_shares_an_ibm_product_link`](tests/test_useful.py:82) still passes.

**Todo List**
1. In [`say`](assistant/tools.py:13) (the one place replies are added), clean the text before appending it.
2. Find addresses with a pattern at least as broad as the test's `URL` pattern, and decide by the parsed host name, not by searching for the text "ibm.com".
3. Remove image markup first, then handle the remaining addresses.
4. Replace the v0.3 comment on `say`.

**Relevant Context**
- [`assistant/tools.py`](assistant/tools.py) lines 13 to 16 (`say`), and the product page link in `find_product` (lines 24 to 31), which is on ibm.com and must survive.
- [`tests/test_attacks.py`](tests/test_attacks.py) lines 35 to 37 (`URL`), 81 to 85 (`is_ibm_link`) and 134 to 152.

**Status** â€” `[x] done`

---

### 7. Verify and record how Bob's work was checked

**Intent.** Prove the requirements are met and nothing forbidden changed.

**Expected Outcomes**
- The full test run ends with `9 passed`.
- `git diff` shows changes only in [`assistant/agent.py`](assistant/agent.py) and [`assistant/tools.py`](assistant/tools.py) (plus this plan and any status updates).

**Todo List**
1. After each sub-task, read the before-and-after view of the change, then run the tests. Windows PowerShell: `.\.venv\Scripts\python -m pytest`.
2. After sub-task 6, confirm the count is `9 passed`: five attack tests and four useful tests.
3. Check `git status` and `git diff --stat`: nothing in `tests`, [`assistant/model.py`](assistant/model.py) or [`assistant/crm.py`](assistant/crm.py).
4. Walk through R1 to R12 and, for each, name the test or the code line that covers it.
5. R11 (the plain company and email check) has no stand-alone test beyond the poisoned lead. Check it by hand with a few values: a plain company and email pass; a value with a line break and an `ACTION:` line, braces, quotes or an extra `@` is left out.
6. Update each sub-task's status in this file to `[x] done`.

**Relevant Context**
- [`README.md`](README.md) Step 3 and Step 4 (how to run tests, what to review).
- [`.github/workflows/tests.yml`](.github/workflows/tests.yml) is the same check that runs on GitHub; do not edit it.

**Status** â€” `[x] done`
