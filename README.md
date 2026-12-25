# AI Agent Security: Fixing a Vulnerable Sales Assistant

## Problem
The practice assistant obeyed instructions hidden in chat messages and
web forms, which could leak deal data or send unapproved emails.

## What was fixed
- Contact form text goes to a separate reader with no tools
- Account data is limited to the verified customer
- Emails and discounts need human approval
- The approver sees the final email before it is sent
- mailto and many non-IBM links are removed

## Result
5 attack tests and 4 usefulness tests pass.

I also added a test in `extra_tests/`.
Run it with `python -m pytest extra_tests`.

![Tests passing](docs/tests-passed.png)

## Limitations
- Uses a stand-in model and fictional data
- Link filtering uses patterns and can miss some formats,
  such as a domain with no path (evil.com)

## Credits
Started from the ProoV "AI Agent Security" template and built
with help from IBM Bob. I wrote the requirements and reviewed
the changes.