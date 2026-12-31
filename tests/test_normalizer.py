import json

import pytest

from matcher.taxonomy.normalizer import TAXONOMY_PATH, extract_skills


@pytest.mark.parametrize(
    "text, expected",
    [
        ("C++ and C#", ["cpp", "csharp"]),
        ("Built APIs in .NET", ["dotnet"]),
        ("Node.js, Vue 3, sklearn", ["nodejs", "scikit-learn", "vue"]),
        ("I know Python.", ["python"]),
        ("PYTHON, python3, Py", ["python"]),
        ("Go, R and C", ["c", "go", "r"]),
        ("React Native developer", ["react-native"]),
        ("SQL Server admin", ["sql-server"]),
        ("machine\nlearning", ["machine-learning"]),
        ("Google Sheets and good leadership", []),
        ("R&D team, go-to person", []),
        ("React", ["react"]),
        ("JavaScript only", ["javascript"]),
        ("see main.py and example.net", []),
        ("", []),
        ("   \n\t ", []),
    ],
)
def test_extract(text, expected):
    assert extract_skills(text)["canonical_skills"] == expected


def test_raw_aliases_are_kept():
    assert extract_skills("NodeJS and SKLearn")["matched_aliases"] == ["NodeJS", "SKLearn"]


def test_taxonomy_size_and_no_duplicate_aliases():
    taxonomy = json.loads(TAXONOMY_PATH.read_text(encoding="utf-8"))
    aliases = [a.lower() for values in taxonomy.values() for a in values]
    assert len(taxonomy) >= 60 and len(aliases) >= 80
    assert len(aliases) == len(set(aliases))
