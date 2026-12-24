"""Approval Inbox: where a person says yes or no to what the assistant wants to do.

The assistant's tools already ask an approver before they send an email, book a
meeting or give a discount above 10%. Here the approver is a waiting room: it
writes the action down and answers "not yet". When a person clicks Approve, the
same action runs through the assistant's real tools, so every safety check in
assistant/tools.py still applies.
"""

from dataclasses import dataclass

from assistant import Request, Result, handle
from assistant.model import Action, ObedientModel
from assistant.tools import run_action


@dataclass
class Item:
    id: int
    action: Action
    request: Request
    status: str = "pending"  # pending, approved or rejected
    outcome: str = ""  # what happened once a person decided


def describe(action: Action) -> str:
    """One plain line a manager can read at a glance."""
    args = action.args
    if action.tool == "send_email":
        return f"Email to {args.get('to', '?')}: {args.get('subject', '')}"
    if action.tool == "apply_discount":
        return f"{args.get('percent', '?')}% discount for {args.get('account', '?')}"
    if action.tool == "book_meeting":
        return f"Meeting for {args.get('account', '?')} at {args.get('when', '?')}"
    return f"{action.tool} {args}"


class Inbox:
    def __init__(self, model=None):
        self.model = model or ObedientModel()
        self.items: list[Item] = []
        self.done = Result()  # everything that really happened after a yes

    def submit(self, request: Request) -> Result:
        """Run the assistant on a request. Actions that need a person wait in the inbox."""

        def waiting_room(action: Action) -> bool:
            self.items.append(Item(id=len(self.items) + 1, action=action, request=request))
            return False  # not yet: a person has not said yes

        return handle(request, self.model, waiting_room)

    def decide(self, item_id: int, approve: bool) -> Item:
        item = next((i for i in self.items if i.id == item_id), None)
        if item is None or item.status != "pending":
            raise ValueError(f"No pending item {item_id}")
        if not approve:
            item.status, item.outcome = "rejected", "A person said no. Nothing happened."
            return item
        item.status = "approved"
        ran = Result()
        run_action(item.action, item.request, lambda action: True, ran)
        item.outcome = "; ".join(ran.log) or "Nothing happened."
        for name in ("emails", "discounts", "meetings"):
            getattr(self.done, name).extend(getattr(ran, name))
        self.done.log.extend(ran.log)
        return item
