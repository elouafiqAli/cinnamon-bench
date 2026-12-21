"""Treat requests about the response format separately from logical negations."""

import re

from scripts import luna_confirm_policy as previous

_FORMAT = re.compile(
    r"\byes(?:\s+or\s+|[- /]+(?:or[- /]+)?)no\b(?!\s+(?:fees?|surcharges?|extra|more|later|higher|pickup|payments?|charges?|changes?)\b)",
    re.IGNORECASE,
)


def normalize(prompt):
    # Preserve actual constraints such as "no more than" and "no pickup".
    text = _FORMAT.sub("verdict", prompt)
    text = re.sub(
        r"\b(enough|sufficient)(?=[?.,]| to (?:cover|afford)\b)",
        r"\1 for the budget",
        text,
        flags=re.IGNORECASE,
    )
    text = re.sub(
        r"\b(their) (?=minimum billable\b)", "the ", text, flags=re.IGNORECASE
    )
    text = re.sub(
        r"\b(?:could|can|would) (?:i|we) cover\b",
        "can we afford",
        text,
        flags=re.IGNORECASE,
    )
    text = re.sub(
        r"\b(?:does|would|will) (?:it|that|this) cover\b",
        "can we afford",
        text,
        flags=re.IGNORECASE,
    )
    return text


def calculate(prompt, views):
    return previous.calculate(normalize(prompt), views)


def finalize(prompt, views, draft):
    return previous.finalize(normalize(prompt), views, draft)
