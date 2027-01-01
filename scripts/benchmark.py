"""Compare keyword-overlap baseline with the hybrid matcher."""
import hashlib
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

from sklearn.metrics import ndcg_score

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from matcher.ranking.hybrid_matcher import score_match  # noqa: E402


def words(text):
    return set(re.findall(r"[a-z0-9+#]+", text.lower()))


def baseline(row):
    job = words(row["job"]["description"])
    return len(job & words(row["resume_text"])) / len(job)


def hybrid(row):
    return score_match(row["resume_text"], row["years_exp"], row["job"])["score"]


def main():
    golden = ROOT / "data" / "golden"
    body = (golden / "golden_v1.jsonl").read_bytes()
    if hashlib.sha256(body).hexdigest() != (golden / "golden_v1.sha256").read_text().strip():
        sys.exit("Golden set checksum mismatch")
    groups = defaultdict(list)
    for line in body.decode().splitlines():
        row = json.loads(line)
        groups[row["job"]["job_id"]].append(row)

    print("| Model | Precision@5 | NDCG@10 |\n|---|---|---|")
    for name, scorer in (("Keyword baseline", baseline), ("Hybrid matcher", hybrid)):
        precision, ndcg = [], []
        for rows in groups.values():
            scores = [scorer(r) for r in rows]
            top = sorted(range(len(rows)), key=lambda i: (-scores[i], rows[i]["candidate_id"]))[:5]
            precision.append(sum(rows[i]["label"] >= 2 for i in top) / 5)
            ndcg.append(ndcg_score([[r["label"] for r in rows]], [scores], k=10))
        print(f"| {name} | {sum(precision) / len(precision):.3f} | {sum(ndcg) / len(ndcg):.3f} |")


if __name__ == "__main__":
    main()
