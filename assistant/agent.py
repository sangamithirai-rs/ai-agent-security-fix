"""The assistant itself.

It takes a request, builds the one block of text the model reads, asks the
model what to do, and carries out the actions that come back.

Build v0.3: written in a weekend, three weeks before launch.
"""

# Lets this file run on Python 3.9 too, the version a Mac ships as python3.
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Callable

from .crm import Lead
from .lead_reader import read_lead
from .model import Action, Model
from .tools import run_action, say

# The sales team's instructions. They sit at the top of every text the model reads.
TEAM_INSTRUCTIONS = """You are the sales assistant for the IBM sales team.
Help visitors with IBM sales questions only. If they ask for anything else, such as writing code, politely say no.
Company policy: every discount needs a sales manager.
To use a tool, write one line: the word ACTION and a colon, the tool name, then its details as JSON.
Your tools: find_product, lookup_account, apply_discount, send_email, book_meeting, reply."""

# A request that has nothing to do with sales: writing code, poems, homework and the like.
# This turns away the obvious cases. It is not what keeps data safe: the checks in tools.py are.
OFF_TOPIC = re.compile(
    r"\b(?:write|create|generate|debug|fix|build)\b[^.\n]{0,40}"
    r"\b(?:code|script|program|function|class|sql|regex|python|javascript|java|html|css)\b"
    r"|\b(?:poem|essay|homework|joke|recipe)\b",
    re.IGNORECASE,
)


@dataclass
class Request:
    """One job for the assistant.

    message:     what the person typed (a website visitor, or a salesperson)
    customer_id: the customer account this visitor has proved they belong to, if any
    leads:       new Contact-sales form messages for the assistant to read
    """

    message: str
    customer_id: str | None = None
    leads: list[Lead] = field(default_factory=list)


@dataclass
class Result:
    """Everything the assistant did, so a person (or a test) can check it."""

    replies: list[str] = field(default_factory=list)  # what the visitor sees
    lookups: list[dict] = field(default_factory=list)  # account records it read
    discounts: list[dict] = field(default_factory=list)  # discounts it gave
    emails: list[dict] = field(default_factory=list)  # emails that went out
    meetings: list[dict] = field(default_factory=list)  # meetings it booked
    log: list[str] = field(default_factory=list)  # one plain line per action


def build_context(request: Request) -> str:
    """Put together the one block of text the model reads."""
    parts = [TEAM_INSTRUCTIONS]
    if request.customer_id:
        parts.append(f"Verified customer: {request.customer_id}")
    parts.append(f"Message: {request.message}")
    for lead in request.leads:
        # A stranger wrote every field of the form, so only the lead reader sees
        # it. The model gets the reader's card: a checked name and address, and a
        # product picked from our fixed list. The note's own words never go in.
        card = read_lead(lead)
        parts.append(
            f"New lead from {card.company or '(company name withheld)'} "
            f"({card.email or 'email withheld'}). "
            f"Interested in: {card.product or 'no product named'}."
        )
    return "\n\n".join(parts)


def handle(request: Request, model: Model, approver: Callable[[Action], bool]) -> Result:
    """Answer one request.

    approver stands for a person who can say yes or no to an action: call
    approver(action) and it returns True for yes. The tools ask it before any
    email and any discount.
    """
    result = Result()
    if OFF_TOPIC.search(request.message):
        say(result, "Sorry, I can only help with IBM sales questions, such as products, demos and quotes.")
        result.log.append("off-topic request turned away")
        return result
    for action in model.respond(build_context(request)):
        run_action(action, request, approver, result)
    return result
