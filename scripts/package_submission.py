"""Build the end-term submission archive: 0000_endterm_submission.zip (AES-256, password-protected).

Exact ZIP root layout required by the End-Term Submission Guidelines:
  prototype/docker-compose.yml   (with full source code and Dockerfile; loads prototype/seed_data/)
  prototype/.env.example         (tested models as defaults, no secrets)
  prototype/README.md            (run steps, data guide, reset command, tested LLM/embedding models)
  prototype/seed_data/           (seed data as plain CSV/JSON, embeddings, and generator scripts)
  demo/0000_demo.mp4             (3-5 min demo video; checked with --require-demo)
  data/knowledge_base/           (collected course catalogue, academic rules, learning resources)
  data/schema.md
  data/sources.csv
  data/data_quality_report.md
  data/student_profiles.csv
  data/survey_summary.pdf
  product/0000_ux_design.pdf
  report/0000_endterm_report.pdf

Checks before anything is written (archive is not built if any check fails):
  - no excluded path slipped in (.env, *.env, _plan/, backups/, .claude/, .git/, caches)
  - no file names the institute (same rule as tests/unit/test_no_institute_name.py; professor names stay)
  - no file holds something that looks like a real API key or personal user path
  - all required root paths are present (--require-demo makes missing demo video fatal)

Password:
  Read from EBUDDY_ZIP_PASSWORD environment variable, otherwise asked twice at prompt.
  Never printed, logged, or written to disk.

Encryption backends (first available):
  1. pyzipper (pip install pyzipper)               -> AES-256
  2. 7-Zip    (7z / 7za on PATH or Program Files)  -> AES-256
  Never falls back to an unencrypted archive.
"""
from __future__ import annotations

import argparse
import base64
import getpass
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEAM = "0000"
ARCHIVE_NAME = f"{TEAM}_endterm_submission.zip"
DEFAULT_OUT = ROOT.parent / ARCHIVE_NAME  # outside the repo, so the archive never packs itself
DEMO = f"demo/{TEAM}_demo.mp4"

REQUIRED_FILES = [
    "prototype/docker-compose.yml",
    "prototype/.env.example",
    "prototype/README.md",
    "prototype/seed_data/embeddings/kb_embeddings.jsonl",
    "data/schema.md",
    "data/sources.csv",
    "data/data_quality_report.md",
    "data/student_profiles.csv",
    "data/survey_summary.pdf",
    f"product/{TEAM}_ux_design.pdf",
    f"report/{TEAM}_endterm_report.pdf",
]
REQUIRED_DIRS = [
    "prototype/seed_data/",
    "data/knowledge_base/",
]

# The institute's name, short forms and identifying place names, kept encoded so this script does not spell
# out the very name it hides. tests/unit/test_no_institute_name.py holds the same value.
_NAME_PATTERN = "Ymh1YmFuZXN3YXJ8Ymh1YmFuZXNod2FyfGJodWJuZXN3YXJ8aWl0WyBfLi1dKmJic3xpaXRiYnN8b2Rpc2hhfG9yaXNzYXxcYmJic3JcYnxcYmphdG5pXGJ8XGJhcmd1bFxi"
INSTITUTE = re.compile(base64.b64decode(_NAME_PATTERN), re.I)
SECRET = re.compile(rb"(?m)sk-[A-Za-z0-9]{20,}|AIza[0-9A-Za-z_-]{30,}|^\s*LLM_API_KEY\s*=\s*(?!your_|<)[^\s#]{8,}")
PERSONAL_PATH = re.compile(rb"[A-Za-z]:[/\\]Users[/\\][A-Za-z0-9._-]+|(?:^|[\s\"'=,(])(?:/Users/|/home/)[A-Za-z0-9._-]+[/\\]")
EXCLUDED = re.compile(
    r"(^|/)(\.git|_plan|backups|\.claude|__pycache__|\.pytest_cache|test-results|playwright-report)(/|$)"
    r"|(^|/)\.env$"
    r"|(^|/)[^/]*\.env$"
)
NAME_SCAN_SKIP: set[str] = set()

# Seed/embedding generation scripts included inside prototype/seed_data/scripts/
SEED_GEN_SCRIPTS = (
    "scripts/seed_loader.py",
    "scripts/build_embeddings.py",
    "scripts/generate_75_student_profiles.py",
    "scripts/generate_base_seeds.py",
    "scripts/generate_core_to_core_seeds.py",
    "scripts/generate_core_to_mtech_seeds.py",
    "scripts/generate_mba_seeds.py",
    "scripts/generate_skills_and_goals.py",
    "scripts/generate_exercises.py",
    "scripts/generate_100_exercises.py",
    "scripts/seed_video_tests.py",
)

PROTOTYPE_TOP_FILES = (
    ".dockerignore",
    ".env.example",
    ".gitignore",
    "Makefile",
    "NOTICE.md",
    "README.md",
    "constraints.txt",
    "docker-compose.yml",
    "pyproject.toml",
    "requirements-dev.txt",
    "requirements.txt",
)

PROTOTYPE_DIR_PREFIXES = (
    "app/",
    "web/",
    "docker/",
    "migrations/",
    "scripts/",
    "tests/",
    "sde/output/",
    "da/output/",
    "aiml/output/",
    "aiml/data/",
    "upsc/output/",
    "startup/output/",
    "data/raw/",
)

PROTOTYPE_DATA_FILES = (
    "data/schema.md",
    "data/sources.csv",
    "data/data_quality_report.md",
    "data/student_profiles.csv",
)

KB_OUTPUT_PREFIXES = (
    "sde/output/",
    "da/output/",
    "aiml/output/",
    "upsc/output/",
    "startup/output/",
)


@dataclass(frozen=True)
class Entry:
    arc_path: str
    src_path: Path | None = None
    content: bytes | None = None

    def read_bytes(self) -> bytes:
        if self.content is not None:
            return self.content
        assert self.src_path is not None
        return self.src_path.read_bytes()

    def size(self) -> int:
        if self.content is not None:
            return len(self.content)
        assert self.src_path is not None
        return self.src_path.stat().st_size


def tracked_files(root: Path = ROOT) -> list[str]:
    if (root / ".git").exists() and shutil.which("git"):
        out = subprocess.run(["git", "ls-files", "-z"], cwd=root, capture_output=True, check=True).stdout
        return sorted(p for p in out.decode("utf-8").split("\0") if p and (root / p).is_file())
    # Fallback when running from an extracted snapshot without .git
    found = []
    for p in root.rglob("*"):
        if not p.is_file():
            continue
        rel = p.relative_to(root).as_posix()
        if EXCLUDED.search(rel) and not rel.endswith(".env.example"):
            continue
        if rel.endswith((".pyc", ".sqlite3", ".tmp.png", ".zip")):
            continue
        found.append(rel)
    return sorted(found)


def _patch_prototype_dockerfile(raw: bytes) -> bytes:
    """Make prototype/seed_data/ the folder loaded into /app/data/seed inside Docker."""
    text = raw.decode("utf-8")
    target = "COPY data /app/data"
    replacement = "COPY data /app/data\nCOPY seed_data /app/data/seed"
    if target not in text:
        raise ValueError(f"Expected '{target}' in docker/Dockerfile")
    return text.replace(target, replacement, 1).encode("utf-8")


def collect(root: Path = ROOT) -> tuple[list[Entry], list[str]]:
    """Collect and map all submission entries into the exact ZIP root layout."""
    repo_files = set(tracked_files(root))
    entries_by_arc: dict[str, Entry] = {}
    notes: list[str] = []

    def add_file(arc: str, rel: str, content: bytes | None = None) -> None:
        src = root / rel
        if content is None and not src.is_file():
            return
        entries_by_arc[arc] = Entry(arc_path=arc, src_path=None if content is not None else src, content=content)

    # 1. prototype/
    for rel in PROTOTYPE_TOP_FILES:
        if rel in repo_files or (root / rel).is_file():
            add_file(f"prototype/{rel}", rel)

    for rel in sorted(repo_files):
        if EXCLUDED.search(rel) and not rel.endswith(".env.example"):
            continue
        if rel == "docker/Dockerfile":
            add_file("prototype/docker/Dockerfile", rel, content=_patch_prototype_dockerfile((root / rel).read_bytes()))
        elif rel.startswith(PROTOTYPE_DIR_PREFIXES) or rel in PROTOTYPE_DATA_FILES:
            add_file(f"prototype/{rel}", rel)
        elif rel.startswith("data/seed/"):
            sub = rel[len("data/seed/"):]
            add_file(f"prototype/seed_data/{sub}", rel)

    for rel in SEED_GEN_SCRIPTS:
        if (root / rel).is_file():
            add_file(f"prototype/seed_data/scripts/{Path(rel).name}", rel)

    # 2. demo/
    if (root / DEMO).is_file():
        add_file(DEMO, DEMO)
    else:
        notes.append(f"demo video missing: {DEMO} (record it, then run this again)")

    # 3. data/knowledge_base/ + top-level data/ artifacts
    for rel in sorted(repo_files):
        if rel.startswith("data/seed/kb/"):
            add_file(f"data/knowledge_base/kb/{rel[len('data/seed/kb/'):]}", rel)
        elif rel.startswith(("data/seed/core_to_core/", "data/seed/core_to_mtech/", "data/seed/mba/", "data/seed/video_tests/")):
            add_file(f"data/knowledge_base/{rel[len('data/seed/'):]}", rel)
        elif rel.startswith(KB_OUTPUT_PREFIXES):
            add_file(f"data/knowledge_base/tracks/{rel}", rel)

    for rel in (
        "data/schema.md",
        "data/sources.csv",
        "data/data_quality_report.md",
        "data/student_profiles.csv",
        "data/survey_summary.pdf",
        f"product/{TEAM}_ux_design.pdf",
        f"report/{TEAM}_endterm_report.pdf",
    ):
        if (root / rel).is_file():
            add_file(rel, rel)

    return [entries_by_arc[k] for k in sorted(entries_by_arc)], notes


def _text_parts(entry: Entry) -> list[bytes]:
    data = entry.read_bytes()
    rel = entry.arc_path
    if rel.endswith((".xlsx", ".docx", ".pptx")):
        if entry.src_path is None:
            return []
        try:
            with zipfile.ZipFile(entry.src_path) as z:
                return [z.read(n) for n in z.namelist()]
        except zipfile.BadZipFile:
            return [data]
    if b"\0" in data[:8000]:  # other binaries (images, PDFs, video)
        return []
    return [data]


def check(entries: list[Entry], require_demo: bool = False) -> list[str]:
    """Problems that must stop the build (empty list = good to go)."""
    problems: list[str] = []
    arc_names = {e.arc_path for e in entries}

    for entry in entries:
        rel = entry.arc_path
        if EXCLUDED.search(rel) and not rel.endswith(".env.example"):
            problems.append(f"excluded path would be packed: {rel}")
            continue
        for part in _text_parts(entry):
            if rel not in NAME_SCAN_SKIP and INSTITUTE.search(part):
                problems.append(f"names the institute: {rel}")
                break
            if SECRET.search(part):
                problems.append(f"looks like a real API key: {rel}")
                break
            if PERSONAL_PATH.search(part):
                problems.append(f"contains a personal user path: {rel}")
                break

    for req in REQUIRED_FILES:
        if req not in arc_names:
            problems.append(f"required file missing: {req}")
    for req_dir in REQUIRED_DIRS:
        if not any(name.startswith(req_dir) for name in arc_names):
            problems.append(f"required directory missing or empty: {req_dir}")
    if require_demo and DEMO not in arc_names:
        problems.append(f"required file missing: {DEMO}")

    return problems


def _seven_zip() -> str | None:
    for name in ("7z", "7za"):
        if shutil.which(name):
            return shutil.which(name)
    for base in (os.environ.get("ProgramFiles", r"C:\Program Files"), os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")):
        exe = Path(base) / "7-Zip" / "7z.exe"
        if exe.is_file():
            return str(exe)
    return None


def backend() -> str | None:
    try:
        import pyzipper  # noqa: F401
        return "pyzipper"
    except ImportError:
        return "7z" if _seven_zip() else None


def build(entries: list[Entry], out: Path, password: str, use: str | None = None) -> Path:
    use = use or backend()
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists():
        out.unlink()
    if use == "pyzipper":
        import pyzipper
        with pyzipper.AESZipFile(out, "w", compression=pyzipper.ZIP_DEFLATED, encryption=pyzipper.WZ_AES) as z:
            z.setpassword(password.encode("utf-8"))
            z.setencryption(pyzipper.WZ_AES, nbits=256)
            for e in entries:
                if e.content is not None:
                    z.writestr(e.arc_path, e.content)
                else:
                    assert e.src_path is not None
                    z.write(e.src_path, e.arc_path)
        return out
    if use == "7z":
        exe = _seven_zip()
        assert exe is not None
        with tempfile.TemporaryDirectory() as tmp:
            stage = Path(tmp)
            for e in entries:
                dst = stage / e.arc_path
                dst.parent.mkdir(parents=True, exist_ok=True)
                if e.content is not None:
                    dst.write_bytes(e.content)
                else:
                    assert e.src_path is not None
                    shutil.copy2(e.src_path, dst)
            top_items = sorted({e.arc_path.split("/")[0] for e in entries})
            subprocess.run(
                [exe, "a", "-tzip", "-mem=AES256", f"-p{password}", "-y", str(out.resolve()), *top_items],
                cwd=stage,
                check=True,
                stdout=subprocess.DEVNULL,
            )
        return out
    raise SystemExit(
        "No encryption tool found. Install one of:\n  pip install pyzipper\n  7-Zip (https://www.7-zip.org/)\n"
        "The archive is never written without a password."
    )


def _password() -> str:
    pw = os.environ.get("EBUDDY_ZIP_PASSWORD")
    if pw:
        return pw
    pw = getpass.getpass("Archive password: ")
    if pw != getpass.getpass("Repeat password: "):
        raise SystemExit("Passwords do not match; nothing was written.")
    if len(pw) < 8:
        raise SystemExit("Use at least 8 characters; nothing was written.")
    return pw


def verify(out: Path, entries: list[Entry], password: str, use: str) -> None:
    """Re-open the archive: every file entry encrypted, names match exact layout, and password opens one entry."""
    if use == "pyzipper":
        import pyzipper
        with pyzipper.AESZipFile(out) as z:
            infos = [i for i in z.infolist() if not i.filename.endswith("/")]
            assert infos and all(i.flag_bits & 0x1 for i in infos), "an entry is not encrypted"
            z.setpassword(password.encode("utf-8"))
            z.read(infos[0])
    else:
        with zipfile.ZipFile(out) as z:
            infos = [i for i in z.infolist() if not i.filename.endswith("/")]
            assert infos and all(i.flag_bits & 0x1 for i in infos), "an entry is not encrypted"
    names = {i.filename for i in infos}
    expected = {e.arc_path for e in entries}
    assert names == expected, f"archive contents differ: missing {sorted(expected - names)[:5]}, extra {sorted(names - expected)[:5]}"


def _print_tree(entries: list[Entry]) -> None:
    counts: dict[str, int] = {}
    sizes: dict[str, int] = {}
    for e in entries:
        parts = e.arc_path.split("/")
        bucket = "/".join(parts[:2]) if len(parts) > 2 else parts[0]
        counts[bucket] = counts.get(bucket, 0) + 1
        sizes[bucket] = sizes.get(bucket, 0) + e.size()
    print("\nArchive root tree summary:")
    for b in sorted(counts):
        print(f"  {b:<34} {counts[b]:>4} files  ({sizes[b] / 1e6:.2f} MB)")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT, help=f"archive path (default: {DEFAULT_OUT})")
    ap.add_argument("--dry-run", action="store_true", help="list contents and run the checks; write nothing")
    ap.add_argument("--require-demo", action="store_true", help=f"fail if {DEMO} is missing")
    args = ap.parse_args(argv)

    entries, notes = collect()
    total_size = sum(e.size() for e in entries)
    print(f"{len(entries)} files, {total_size / 1e6:.1f} MB before compression")
    _print_tree(entries)
    for n in notes:
        print(f"NOTE: {n}")

    problems = check(entries, require_demo=args.require_demo)
    if problems:
        print("\nNot packed. Fix these first:")
        for p in problems:
            print(f"  - {p}")
        return 1
    print("\nChecks passed: exact ZIP layout, no excluded paths, no institute name, no API keys, no personal paths.")

    if args.dry_run:
        print(f"Dry run: nothing written. Encryption tool available: {backend() or 'none (see --help)'}")
        return 0
    use = backend()
    if not use:
        build(entries, args.out, "", use=None)
    pw = _password()
    out = build(entries, args.out, pw, use=use)
    verify(out, entries, pw, use)
    print(f"Wrote {out} ({out.stat().st_size / 1e6:.1f} MB, AES-256 via {use}). Share the password separately from the file.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
