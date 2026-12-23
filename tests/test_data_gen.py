import hashlib
import json
from datetime import datetime, timedelta

import pytest

from matcher.data_gen import generate

# Golden hashes for seed=42. Update only when the generator changes on purpose.
GOLDEN = {
    "candidates": "ed424bf6c2fd83e75670a8456f0da6afac6376895416f7a9a662858913a848c6",
    "jobs": "4a6cbea5abe0f41bba1ac6c74fbd36c43c1551a5fc33ae019494c03ef41df064",
    "applications": "16a11d5d001ee6547a67414576949ad61a721c0ae719764c01c9d8caf0a6656e",
}


def _load(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


@pytest.fixture(scope="module")
def data(tmp_path_factory):
    paths = generate(tmp_path_factory.mktemp("data"), seed=42)
    return {name: _load(path) for name, path in paths.items()}


def test_two_runs_are_byte_identical(tmp_path):
    first = generate(tmp_path / "a", seed=42)
    second = generate(tmp_path / "b", seed=42)
    for name in first:
        assert first[name].read_bytes() == second[name].read_bytes()


def test_matches_golden_hashes(tmp_path):
    for name, path in generate(tmp_path, seed=42).items():
        assert hashlib.sha256(path.read_bytes()).hexdigest() == GOLDEN[name], name


def test_different_seed_changes_output(tmp_path):
    first = generate(tmp_path / "a", seed=42)
    second = generate(tmp_path / "b", seed=7)
    for name in first:
        assert first[name].read_bytes() != second[name].read_bytes()


def test_counts_and_unique_ids(data):
    assert len(data["candidates"]) == 300
    assert len(data["jobs"]) == 60
    assert len(data["applications"]) == 1200
    assert len({c["candidate_id"] for c in data["candidates"]}) == 300
    assert len({j["job_id"] for j in data["jobs"]}) == 60
    assert len({(a["candidate_id"], a["job_id"]) for a in data["applications"]}) == 1200


def test_references_labels_and_timestamps(data):
    candidates = {c["candidate_id"] for c in data["candidates"]}
    created = {j["job_id"]: datetime.fromisoformat(j["created_at"]) for j in data["jobs"]}
    times = []
    for app in data["applications"]:
        assert app["candidate_id"] in candidates
        assert app["shortlisted"] in (0, 1)
        applied = datetime.fromisoformat(app["applied_at"])
        assert applied >= created[app["job_id"]]
        times.append(applied)
    assert max(times) - min(times) > timedelta(days=150)
    assert max(times) < datetime(2026, 7, 1)


def test_data_is_messy(data):
    skills = [s for c in data["candidates"] for s in c["raw_skills"]]
    assert any(s != s.strip() for s in skills)
    assert {"Python", "python "} <= set(skills)
    assert {"Node.js", "NodeJS"} <= set(skills)
    assert any(not c["raw_skills"] for c in data["candidates"])
    assert any(c["years_exp"] == 0 for c in data["candidates"])
