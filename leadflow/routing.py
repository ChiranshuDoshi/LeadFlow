"""Picks the advisor-facing rep for a lead. Pure functions, no database."""
from datetime import datetime, timezone

ENTERPRISE_AUM = 1_000_000_000
GROWTH_AUM = 100_000_000
_NEVER = datetime.min.replace(tzinfo=timezone.utc)


def segment(aum_usd: float | None) -> str:
    """Unknown AUM falls into the emerging segment."""
    if aum_usd is None:
        return "emerging"
    if aum_usd >= ENTERPRISE_AUM:
        return "enterprise"
    if aum_usd >= GROWTH_AUM:
        return "growth"
    return "emerging"


def choose_rep(reps: list[dict], region: str, lead_segment: str) -> tuple[dict, str]:
    """Return (rep, reason).

    Preference: same segment and region, then same segment anywhere, then anyone.
    Within a pool the rep who has waited longest wins. Reps at their daily
    capacity are skipped unless every active rep is full.
    """
    active = [r for r in reps if r["active"]]
    if not active:
        raise LookupError("no active reps")
    available = [r for r in active if r["assigned_today"] < r["daily_capacity"]]
    over_capacity = not available
    candidates = available or active

    pools = (
        ("segment_and_region", lambda r: r["segment"] == lead_segment and r["region"] == region),
        ("segment_only", lambda r: r["segment"] == lead_segment),
        ("any_rep", lambda r: True),
    )
    for reason, matches in pools:
        pool = [r for r in candidates if matches(r)]
        if pool:
            rep = min(pool, key=lambda r: (r["last_assigned_at"] or _NEVER, r["rep_id"]))
            return rep, f"{reason}_over_capacity" if over_capacity else reason
    raise LookupError("no rep matched")
