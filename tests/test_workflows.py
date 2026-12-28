import json
from pathlib import Path

import pytest

WORKFLOWS = sorted((Path(__file__).parent.parent / "n8n" / "workflows").glob("*.json"))


def test_workflows_exist():
    assert WORKFLOWS


@pytest.mark.parametrize("path", WORKFLOWS, ids=lambda p: p.stem)
def test_connections_point_at_real_nodes(path):
    flow = json.loads(path.read_text())
    names = {node["name"] for node in flow["nodes"]}
    for source, outputs in flow["connections"].items():
        assert source in names
        for branch in outputs["main"]:
            assert all(edge["node"] in names for edge in branch)


@pytest.mark.parametrize("path", WORKFLOWS, ids=lambda p: p.stem)
def test_external_calls_retry(path):
    flow = json.loads(path.read_text())
    for node in flow["nodes"]:
        if node["type"].endswith("httpRequest"):
            assert node.get("retryOnFail"), node["name"]
