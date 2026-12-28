from leadflow.scoring.features import FEATURE_NAMES, build_features
from leadflow.scoring.model import band, score_lead
from leadflow.scoring.train import train


def lead(**overrides):
    return {
        "source": "demo_request",
        "enrichment_matched": True,
        "aum_usd": 2_000_000_000,
        "firm_size": 250,
        "firm_type": "ria",
    } | overrides


def test_feature_vector_length_matches_names():
    assert len(build_features(lead())) == len(FEATURE_NAMES)


def test_unmatched_lead_has_no_nulls():
    row = build_features({"source": "webinar", "enrichment_matched": False,
                          "aum_usd": None, "firm_size": None, "firm_type": None})
    assert all(isinstance(value, float) for value in row)


def test_model_beats_chance():
    _, metrics = train()
    assert metrics["auc"] > 0.70


def test_demo_request_outscores_content_download():
    assert score_lead(lead())["score"] > score_lead(lead(source="content_download"))["score"]


def test_bands():
    assert [band(0.9), band(0.4), band(0.1)] == ["hot", "warm", "cold"]
