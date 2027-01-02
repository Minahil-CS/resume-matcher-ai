"""Four-fifths adverse impact check."""


def evaluate_fairness(records: list[dict], threshold: float) -> dict:
    totals: dict[str, int] = {}
    passed: dict[str, int] = {}
    for record in records:
        group = record["group"]
        totals[group] = totals.get(group, 0) + 1
        passed[group] = passed.get(group, 0) + (record["score"] >= threshold)
    rates = {g: round(passed[g] / n, 3) for g, n in totals.items()}
    top = max(rates.values(), default=0)
    ratio = round(min(rates.values()) / top, 3) if top > 0 else 1.0
    return {"selection_rates": rates, "impact_ratio": ratio, "passes_four_fifths": ratio >= 0.8}
