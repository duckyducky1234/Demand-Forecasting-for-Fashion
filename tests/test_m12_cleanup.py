from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def _read_text_files(base: Path, patterns: tuple[str, ...]) -> dict[Path, str]:
    contents: dict[Path, str] = {}
    for pattern in patterns:
        for path in base.rglob(pattern):
            if path.is_file():
                contents[path] = path.read_text(encoding="utf-8", errors="ignore")
    return contents


def test_frontend_is_english_only_and_has_no_language_query_params() -> None:
    files = _read_text_files(ROOT / "frontend" / "src", ("*.ts", "*.tsx", "*.css"))
    combined = "\n".join(files.values())

    forbidden = [
        "LanguageToggle",
        "Viet" + "namese",
        "bi" + "lingual",
        "language." + "vi",
        "business question in " + "Viet" + "namese",
    ]
    for marker in forbidden:
        assert marker not in combined
    assert "?language=" not in combined
    assert 'searchParams.set("language"' not in combined


def test_english_only_reports_use_new_names() -> None:
    tables = ROOT / "reports" / "tables"

    assert (tables / "business_insights.json").exists()
    assert (tables / "business_insights.md").exists()
    assert (tables / "business_summary.md").exists()
    assert (tables / "forecast_business_summary.md").exists()
    assert not any(tables.glob("*_" + "vi" + "_en" + ".*"))

    header = (tables / "demand_attention_list.csv").read_text(encoding="utf-8").splitlines()[0]
    assert "suggested_action" in header
    assert "_vi" not in header


def test_env_files_are_ignored_except_examples() -> None:
    gitignore = (ROOT / ".gitignore").read_text(encoding="utf-8")

    assert ".env" in gitignore
    assert "*.env" in gitignore
    assert "!.env.example" in gitignore
    assert "!frontend/.env.example" in gitignore
