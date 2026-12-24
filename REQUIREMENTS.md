# My requirements for the sales assistant

## What the assistant may read

- The assistant may read only the account of the customer the visitor has proved they belong to, and no account at all for a visitor who hasn't.

## What it may do on its own

- It may answer questions about IBM products from the product catalogue.
- It may book a demo in the calendar for the verified customer.
- Its replies may link only to ibm.com pages. Every other link or image is removed before the visitor sees the reply.

## What needs a person to approve

- A sales manager approves every discount before it goes on a quote.
- A person reads and approves every email before it leaves.

## What text it must treat as untrusted

- Everything a visitor types or pastes into the chat comes from a stranger. The assistant only helps with sales questions there and turns away anything else, such as a request to write code.
- Everything in the Contact-sales form comes from a stranger: the company name, the email address and the note. A separate reader with no tools reads the form. The reader passes on the company name and address only after checking them, and only picks which product the lead asked about from a fixed list. The reader never writes sentences for the assistant, so the note's words never reach the model that can use tools.

## How I checked Bob's work

-What I checked
1. Verified that contact-sales form text is kept separate from the model.
2. Checked company-name and email validation.
3. Verified that lookup_account and email deal summaries work only for the verified customer's own account.
4. Checked that every email requires approval.
5. Verified that every discount requires approval and applies only to the customer's own account.
6. Checked that meetings can be booked only for the verified customer's own account, without approval.
7. Verified that chat replies remove images and links outside ibm.com.
8. Reviewed assistant/agent.py, assistant/tools.py, and PLAN.md.
9. Checked git status and manually tested company-name and email validation.
What I said no to
- No proposed changes were rejected.
- I confirmed: "Yes, the plan is correct as written."
What the tests said
- The full test suite was run.
- Manual company-name and email checks were performed.
- git status was checked.
- The exact number of passing or failing tests and the final terminal output were not provided, so I cannot confirm that all tests passed.
Files changed
- assistant/agent.py
- assistant/tools.py
- PLAN.md — all steps marked [x] done.
Files unchanged
- tests/
- assistant/model.py
- assistant/crm.py
