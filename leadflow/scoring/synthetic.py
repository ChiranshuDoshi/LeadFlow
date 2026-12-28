"""Synthetic training data. There is no real customer data in this project.

The conversion probability below is an assumption chosen to look plausible for
wealth-technology sales: referrals and demo requests convert better, as do
larger books of business.
"""
import math
import random

from .features import FIRM_TYPES, SOURCES

SOURCE_EFFECT = {
    "demo_request": 1.3,
    "referral": 1.1,
    "webinar": 0.2,
    "content_download": -0.6,
    "paid_search": -0.3,
}
FIRM_TYPE_EFFECT = {
    "ria": 0.4,
    "family_office": 0.3,
    "broker_dealer": 0.0,
    "bank_trust": -0.2,
    "other": -0.7,
}


def true_probability(lead: dict) -> float:
    z = -1.6 + SOURCE_EFFECT[lead["source"]]
    if lead["enrichment_matched"]:
        z += 0.55 * (math.log10(lead["aum_usd"] + 1) - 8.0)
        z += 0.25 * (math.log10(lead["firm_size"] + 1) - 1.5)
        z += FIRM_TYPE_EFFECT[lead["firm_type"]]
    else:
        z -= 0.8
    return 1 / (1 + math.exp(-z))


def generate(n: int, seed: int = 7) -> tuple[list[dict], list[int]]:
    rng = random.Random(seed)
    leads, labels = [], []
    for _ in range(n):
        matched = rng.random() < 0.82
        lead = {
            "source": rng.choice(SOURCES),
            "enrichment_matched": matched,
            "aum_usd": 10 ** rng.uniform(6.5, 10.5) if matched else None,
            "firm_size": int(10 ** rng.uniform(0, 3.5)) + 1 if matched else None,
            "firm_type": rng.choice(FIRM_TYPES) if matched else None,
        }
        leads.append(lead)
        labels.append(1 if rng.random() < true_probability(lead) else 0)
    return leads, labels
