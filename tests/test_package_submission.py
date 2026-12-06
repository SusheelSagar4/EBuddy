"""The submission packager: exact ZIP root layout, refusals (secrets/paths/institute/excluded), and AES-256 encryption."""
import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("package_submission", ROOT / "scripts" / "package_submission.py")
pkg = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = pkg
spec.loader.exec_module(pkg)

Entry = pkg.Entry


def _entries(files: dict[str, bytes]) -> list[Entry]:
    return [Entry(arc_path=k, content=v) for k, v in sorted(files.items())]


REQ_TREE = {
    **{r: b"%PDF-1.7\n\0binary" if r.endswith(".pdf") else b"ok\n" for r in pkg.REQUIRED_FILES},
    "data/knowledge_base/kb/course.csv": b"course_id\nEE2L001\n",
    "prototype/app/main.py": b"print('hi')\n",
}


def test_exact_layout_passes():
    entries = _entries(REQ_TREE)
    assert pkg.check(entries) == []
    assert pkg.check([*entries, Entry(arc_path=pkg.DEMO, content=b"\0video")], require_demo=True) == []


@pytest.mark.parametrize(
    "rel",
    [
        "prototype/.env",
        "prototype/env.env",
        "_plan/notes.md",
        "prototype/backups/db.sql",
        "prototype/.claude/launch.json",
        "prototype/.git/config",
        "prototype/app/__pycache__/x.pyc",
    ],
)
def test_excluded_paths_are_refused(rel):
    entries = _entries({**REQ_TREE, rel: b"x"})
    assert any("excluded path" in p for p in pkg.check(entries))


def test_institute_name_keys_and_personal_paths_are_refused():
    entries = _entries({
        **REQ_TREE,
        "prototype/docs/a.md": b"Made at IIT " + b"BBS",
        "prototype/docs/b.md": b"key sk-" + b"a" * 30,
        "prototype/docs/c.py": b'SRC = "C:/Users/' + b'alice/Downloads/file.xlsx"\n',
        "prototype/.env.example": b"LLM_API_KEY=your_api_key_here\n",
        "data/knowledge_base/kb/prof.csv": b"Prof. A. Kumar\n",
    })
    problems = pkg.check(entries)
    assert "names the institute: prototype/docs/a.md" in problems
    assert "looks like a real API key: prototype/docs/b.md" in problems
    assert "contains a personal user path: prototype/docs/c.py" in problems
    assert not any(".env.example" in p or "prof.csv" in p for p in problems)


def test_missing_required_layout_paths():
    entries = _entries({"prototype/app/main.py": b"x"})
    problems = pkg.check(entries, require_demo=True)
    assert sum("required file missing" in p for p in problems) == len(pkg.REQUIRED_FILES) + 1
    assert sum("required directory missing" in p for p in problems) == len(pkg.REQUIRED_DIRS)


def test_never_writes_without_encryption(tmp_path, monkeypatch):
    entries = _entries({"prototype/a.txt": b"x"})
    monkeypatch.setattr(pkg, "backend", lambda: None)
    with pytest.raises(SystemExit):
        pkg.build(entries, tmp_path / "out.zip", "password123", use=None)
    assert not (tmp_path / "out.zip").exists()


def test_repository_produces_exact_required_layout():
    if not (ROOT / "report" / "7114_endterm_report.pdf").is_file():
        pytest.skip("Submission PDFs excluded from runtime Docker image.")
    entries, _ = pkg.collect(ROOT)
    assert pkg.check(entries, require_demo=False) == []
    arc_names = {e.arc_path for e in entries}
    for req in pkg.REQUIRED_FILES:
        assert req in arc_names, f"Missing required path {req}"
    assert any(n.startswith("prototype/seed_data/") for n in arc_names)
    assert any(n.startswith("data/knowledge_base/") for n in arc_names)
    assert not any(n.startswith("prototype/data/seed/") for n in arc_names), "seed data should live only under prototype/seed_data/"
    assert not any(n == ".env" or n.endswith(("/.env", "/env.env")) or n.startswith(("_plan/", "backups/", ".claude/", ".git/")) for n in arc_names)
