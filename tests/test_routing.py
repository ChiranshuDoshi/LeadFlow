from datetime import datetime, timezone

import pytest

from leadflow.routing import choose_rep, segment


def rep(rep_id, **overrides):
    return {"rep_id": rep_id, "segment": "growth", "region": "west", "active": True,
            "daily_capacity": 10, "assigned_today": 0, "last_assigned_at": None} | overrides


def at(hour):
    return datetime(2026, 1, 1, hour, tzinfo=timezone.utc)


@pytest.mark.parametrize("aum, expected", [
    (None, "emerging"), (5e7, "emerging"), (1e8, "growth"), (1e9, "enterprise"),
])
def test_segment(aum, expected):
    assert segment(aum) == expected


def test_prefers_segment_and_region():
    reps = [rep(1, region="central"), rep(2)]
    chosen, reason = choose_rep(reps, "west", "growth")
    assert (chosen["rep_id"], reason) == (2, "segment_and_region")


def test_round_robin_picks_longest_waiting():
    reps = [rep(1, last_assigned_at=at(10)), rep(2, last_assigned_at=at(9))]
    assert choose_rep(reps, "west", "growth")[0]["rep_id"] == 2


def test_skips_full_and_inactive_reps():
    reps = [rep(1, assigned_today=10), rep(2, active=False), rep(3, segment="emerging")]
    chosen, reason = choose_rep(reps, "west", "growth")
    assert (chosen["rep_id"], reason) == (3, "any_rep")


def test_still_assigns_when_everyone_is_full():
    chosen, reason = choose_rep([rep(1, assigned_today=10)], "west", "growth")
    assert chosen["rep_id"] == 1 and reason.endswith("over_capacity")


def test_no_active_reps_is_an_error():
    with pytest.raises(LookupError):
        choose_rep([rep(1, active=False)], "west", "growth")
