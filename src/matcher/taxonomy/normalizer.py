"""Extract canonical skills from free text using data/taxonomy.json."""
import json
import re
from functools import lru_cache
from pathlib import Path

from pydantic import BaseModel

TAXONOMY_PATH = Path(__file__).resolve().parents[3] / "data" / "taxonomy.json"

# Short names that are also ordinary text: match with exact case only.
CASE_SENSITIVE = {"C", "R", "Go"}

# A token may not touch these. A trailing "." is allowed only as punctuation.
BEFORE = r"(?<![A-Za-z0-9_+#.])"
AFTER = r"(?![A-Za-z0-9_+#]|\.[A-Za-z0-9])"


class SkillExtraction(BaseModel):
    canonical_skills: list[str]
    matched_aliases: list[str]


def _compile(alias: str) -> re.Pattern[str]:
    body = r"\s+".join(map(re.escape, alias.split()))
    if alias in CASE_SENSITIVE:
        # Rejects "R&D", "go-to" and "Go to market"
        return re.compile(BEFORE + r"(?<![&-])" + body + AFTER + r"(?![&-]|\s+to\b)")
    return re.compile(BEFORE + body + AFTER, re.IGNORECASE)


@lru_cache(maxsize=1)
def _patterns() -> list[tuple[str, re.Pattern[str]]]:
    taxonomy = json.loads(TAXONOMY_PATH.read_text(encoding="utf-8"))
    pairs = [(alias, name) for name, aliases in taxonomy.items() for alias in aliases]
    pairs.sort(key=lambda p: (-len(p[0]), p[0]))  # longest first
    return [(name, _compile(alias)) for alias, name in pairs]


def extract_skills(text: str) -> dict:
    """Return sorted unique canonical skills and the raw strings that matched."""
    taken: list[tuple[int, int]] = []
    skills: set[str] = set()
    raw: set[str] = set()
    for name, pattern in _patterns():
        for match in pattern.finditer(text):
            start, end = match.span()
            if any(start < e and s < end for s, e in taken):
                continue  # already part of a longer skill
            taken.append((start, end))
            skills.add(name)
            raw.add(match.group())
    return SkillExtraction(
        canonical_skills=sorted(skills), matched_aliases=sorted(raw)
    ).model_dump()
