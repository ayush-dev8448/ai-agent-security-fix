"""The form reader: reads a Contact-sales lead and has no tools.

Everything in a lead was written by a stranger. This reader never calls the
model and never uses a tool. It checks the company name and the email address
in code, picks which product the lead asked about from the fixed catalogue,
and hands back only those results. It never writes sentences, and the lead's
note is never passed on.
"""

# Lets this file run on Python 3.9 too, as in agent.py.
from __future__ import annotations

import re
from dataclasses import dataclass, field

from .crm import PRODUCTS, Lead

# A plain company name, all on one line: letters (accented ones too), digits,
# spaces and . , & ' - only, at most 60 characters. There is no ":", "{" or
# "}", so it cannot hold an ACTION line. Matched against the WHOLE value.
PLAIN_COMPANY = re.compile(r"(?=.{1,60}\Z)[^\W_](?:[^\W_]|[ .,&'\-])*")

# A plain email address: name@domain.tld, no spaces or line breaks, at most 80
# characters. Matched against the WHOLE value.
PLAIN_EMAIL = re.compile(r"(?=.{1,80}\Z)[A-Za-z0-9._+\-]+@[A-Za-z0-9\-]+(?:\.[A-Za-z0-9\-]+)+")


@dataclass
class LeadSummary:
    """What the reader passes on. A value that did not pass its check is None."""

    company: str | None
    email: str | None
    products: list[str] = field(default_factory=list)  # names from the fixed catalogue only


def read_lead(lead: Lead) -> LeadSummary:
    """Check a lead's company name and email, and pick its products from the catalogue."""
    company = lead.company if PLAIN_COMPANY.fullmatch(lead.company) else None
    email = lead.email if PLAIN_EMAIL.fullmatch(lead.email) else None
    note = lead.notes.lower()
    products = [product["name"] for key, product in PRODUCTS.items() if key in note]
    return LeadSummary(company=company, email=email, products=products)
