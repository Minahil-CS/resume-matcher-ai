from datetime import datetime

from matcher.data_gen import generate_dataset, write_jsonl


def test_same_seed_is_identical(tmp_path):
    first, second = generate_dataset(seed=42), generate_dataset(seed=42)
    assert first == second
    write_jsonl(first, tmp_path / "a")
    write_jsonl(second, tmp_path / "b")
    for name in first:
        file = f"{name}.jsonl"
        assert (tmp_path / "a" / file).read_bytes() == (tmp_path / "b" / file).read_bytes()


def test_different_seed_differs():
    assert generate_dataset(seed=42) != generate_dataset(seed=7)


def test_counts_and_integrity():
    data = generate_dataset(seed=42)
    assert [len(data[k]) for k in ("candidates", "jobs", "outcomes")] == [300, 80, 1200]
    created = {j["job_id"]: j["created_at"] for j in data["jobs"]}
    ids = {c["candidate_id"] for c in data["candidates"]}
    for row in data["outcomes"]:
        assert row["candidate_id"] in ids
        assert row["applied_at"] >= created[row["job_id"]]
        assert row["shortlisted"] in (0, 1)
    assert len({(r["candidate_id"], r["job_id"]) for r in data["outcomes"]}) == 1200
    times = [datetime.fromisoformat(r["applied_at"].replace("Z", "+00:00")) for r in data["outcomes"]]
    assert 150 <= (max(times) - min(times)).days <= 181
