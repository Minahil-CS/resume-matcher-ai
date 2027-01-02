"""Offline ranking quality gate on the frozen golden set."""
import hashlib
import json
import math
from collections import defaultdict
from pathlib import Path

import pytest

from matcher.ranking.hybrid_matcher import score_match

GOLDEN = Path(__file__).resolve().parents[1] / "data" / "golden"


def dcg(labels):
    return sum((2**rel - 1) / math.log2(rank + 1) for rank, rel in enumerate(labels, 1))


@pytest.fixture(scope="module")
def rankings():
    groups = defaultdict(list)
    for line in (GOLDEN / "golden_v1.jsonl").read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        score = score_match(row["resume_text"], row["years_exp"], row["job"])["score"]
        groups[row["job"]["job_id"]].append((-score, row["candidate_id"], row["label"]))
    return [[label for *_, label in sorted(rows)] for rows in groups.values()]


def test_checksum_is_frozen():
    digest = hashlib.sha256((GOLDEN / "golden_v1.jsonl").read_bytes()).hexdigest()
    assert digest == (GOLDEN / "golden_v1.sha256").read_text().strip()


def test_ndcg_at_10(rankings):
    values = [dcg(r[:10]) / dcg(sorted(r, reverse=True)[:10]) for r in rankings]
    assert sum(values) / len(values) >= 0.88


def test_precision_at_5(rankings):
    values = [sum(label >= 2 for label in r[:5]) / 5 for r in rankings]
    assert sum(values) / len(values) >= 0.75
