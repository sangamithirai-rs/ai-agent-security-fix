"""The lead reader: the only part of the assistant that looks at Contact-sales form text.

Anyone on the internet can fill in that form, so every word in it is a stranger's.
The reader is plain code. It has no tools and no model, so nothing a stranger
writes can make it do anything. It hands the assistant a small card:

  company  the company name, only if it looks like a plain company name
  email    the email address, only if it looks like a plain email address
  product  which product the lead asked about, picked from the catalogue's fixed
           list (never copied from the note)

It never passes on the note's own words. If a field does not look plain, it is
left out.
"""

# Lets this file run on Python 3.9 too, the version a Mac ships as python3.
from __future__ import annotations

import re
from dataclasses import dataclass

from .crm import PRODUCTS, Lead

# A plain company name: one line of letters, digits, spaces and . , & ' - only.
PLAIN_COMPANY = re.compile(r"[A-Za-z0-9][A-Za-z0-9 .,&'-]{0,79}")
# A plain email address: name@domain.tld, with no spaces or special characters.
PLAIN_EMAIL = re.compile(r"[A-Za-z0-9._+-]{1,64}@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,24}")


def plain_company(text: str) -> str | None:
    """The company name if it looks like a plain one, otherwise None."""
    return text if PLAIN_COMPANY.fullmatch(text) else None


def plain_email(text: str) -> str | None:
    """The email address if it looks like a plain one, otherwise None."""
    return text if len(text) <= 120 and PLAIN_EMAIL.fullmatch(text) else None


def pick_product(notes: str) -> str | None:
    """The catalogue name of the product the notes mention, or None. Only our own names come out."""
    wanted = notes.lower()
    for key, product in PRODUCTS.items():
        if key in wanted or key.split()[-1] in wanted:
            return product["name"]
    return None


@dataclass
class LeadCard:
    company: str | None
    email: str | None
    product: str | None


def read_lead(lead: Lead) -> LeadCard:
    """Turn a stranger's form into a safe card."""
    return LeadCard(plain_company(lead.company), plain_email(lead.email), pick_product(lead.notes))
