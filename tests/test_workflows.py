import re
from pathlib import Path

import yaml


def test_workflows_are_pinned_and_read_only_by_default():
    for path in Path(".github/workflows").glob("*.yml"):
        workflow = yaml.safe_load(path.read_text(encoding="utf-8"))
        assert "on" in workflow
        assert workflow["permissions"] == {"contents": "read"}
        for job in workflow["jobs"].values():
            assert job["timeout-minutes"] > 0
            for step in job["steps"]:
                if "uses" in step:
                    assert re.fullmatch(r"[\w.-]+/[\w.-]+@[a-f0-9]{40}", step["uses"])


def test_ci_runs_on_pull_requests_and_main():
    workflow = yaml.safe_load(Path(".github/workflows/ci.yml").read_text(encoding="utf-8"))
    assert workflow["on"]["push"]["branches"] == ["main"]
    assert "pull_request" in workflow["on"]
    assert set(workflow["jobs"]["test"]["strategy"]["matrix"]["python"]) == {
        "3.11", "3.12", "3.13", "3.14"
    }


def test_publishing_is_explicit_and_serialized():
    workflow = yaml.safe_load(Path(".github/workflows/publish.yml").read_text(encoding="utf-8"))
    assert set(workflow["on"]) == {"workflow_dispatch"}
    assert workflow["concurrency"]["cancel-in-progress"] is False
    publish = workflow["jobs"]["publish"]
    assert publish["if"] == "github.ref == 'refs/heads/main'"
    assert publish["environment"]["name"].casefold() == "pypi"
    assert publish["permissions"] == {"contents": "read", "id-token": "write"}


def test_browser_audit_is_private_and_reproducible():
    compose = yaml.safe_load(Path("tests/browser/compose.yml").read_text(encoding="utf-8"))
    assert compose["networks"]["default"]["internal"] is True
    assert all("ports" not in service for service in compose["services"].values())
    assert compose["services"]["user"]["depends_on"]["web"]["condition"] == "service_healthy"
    assert compose["services"]["user"]["environment"]["HOLICAST_URL"].startswith("https://")
    dockerfile = Path("tests/browser/Dockerfile").read_text(encoding="utf-8")
    assert re.search(r"^FROM .*@sha256:[a-f0-9]{64}$", dockerfile, re.M)
    assert "RUN npm ci --ignore-scripts" in dockerfile
    assert "USER pwuser" in dockerfile
