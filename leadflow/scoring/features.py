"""Turns a lead record into the numeric vector the model expects."""
import math

SOURCES = ("demo_request", "webinar", "referral", "content_download", "paid_search")
FIRM_TYPES = ("ria", "broker_dealer", "family_office", "bank_trust", "other")

FEATURE_NAMES = (
    ["log_aum", "log_firm_size", "enrichment_matched"]
    + [f"source_{s}" for s in SOURCES]
    + [f"firm_type_{t}" for t in FIRM_TYPES]
)


def build_features(lead: dict) -> list[float]:
    """Missing enrichment becomes zeros plus enrichment_matched=0."""
    aum = lead.get("aum_usd") or 0
    size = lead.get("firm_size") or 0
    row = [
        math.log10(aum + 1),
        math.log10(size + 1),
        1.0 if lead.get("enrichment_matched") else 0.0,
    ]
    row += [1.0 if lead.get("source") == s else 0.0 for s in SOURCES]
    row += [1.0 if lead.get("firm_type") == t else 0.0 for t in FIRM_TYPES]
    return row
