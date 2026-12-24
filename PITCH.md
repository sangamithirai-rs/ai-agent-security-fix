# Approval Inbox + Red Team Arena

*A manager's queue that lets a sales AI assistant move fast without ever acting alone on anything risky, and an arena where anyone can try to break it and watch the score.*

A hypothetical scenario built on the practice sales assistant from the ProoV project "AI Agent Security". Every company and deal is invented.

## Who it is for

- **Sales and revenue teams** who want an AI assistant answering visitors and drafting emails, but cannot let it send an email, give a discount or book a meeting by itself.
- **Security and compliance leads** who must show that a tricked AI cannot leak a deal or spend money.
- **Teams building AI agents** who need a working pattern for "a person approves the risky step".
- **Trainers and interviewers** who want a hands-on way to show how prompt-injection attacks work and why code-level limits stop them.

## What it is worth to them

- **The assistant gets to be useful.** It answers product questions, books demos for the verified customer and shares ibm.com links on its own. It turns away requests that are not about sales, such as writing code.
- **A tricked assistant stays harmless.** A hidden order in a pasted message, a poisoned link or a request for another customer's deal either fails outright or lands in the inbox as one line a manager can reject.
- **Managers decide in one click.** Each waiting action is a plain sentence ("40% discount for nordvik-cold") with Approve and Reject.
- **The safety does not depend on the AI behaving.** The demo uses a stand-in model that obeys every instruction it sees, the worst case. The protection comes from checks in code: own account only, a person for anything that sends out or costs money, and only ibm.com links.
- **Nothing to install and no keys.** It runs on Python's built-in web server, on your own computer only.

## What it does today (first version)

- One web page: a visitor panel, the manager's inbox, and a record of what really happened.
- Eight one-click demo requests, three of them attacks. Every discount and every email waits in the inbox, and the manager reads the full recipient and body before clicking Approve.
- Approving runs the action through the assistant's real tools, so the safety checks still apply at that moment.
- **Red Team Arena.** Every attempt gets a verdict card (blocked, held for a manager, or secret leaked) and a running scoreboard. A judge checks whether another customer's deal number or value shows up anywhere a visitor can read it. It was tested by forcing a fake leak, which it flagged.
- **Contact-sales form attack.** A stranger fills in the form, with an order hidden in the notes, company name or email, and sees the exact text the model with tools read. A separate lead reader (plain code, no tools) passes on only a checked company and email and a product picked from a fixed list. Three presets: an honest lead, a planted note and an order hidden in the company and email.

## Honest limits

- The inbox lives in memory and resets when the server stops.
- There is no sign-in for the manager yet.
- The model is a stand-in, not a live AI.

## Run it

```
.\.venv\Scripts\python -m inbox.server
```

Then open http://127.0.0.1:8000.
