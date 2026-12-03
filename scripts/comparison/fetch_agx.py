"""Download the two public AgX OpenColorIO configs into data/third_party/agx/.

The files are third-party material and stay outside the committed tree (data/ is git-ignored).
Nothing of them is read here except for the copy; references/agx_baseline.py runs them through
OpenColorIO as a black box.

    python scripts/comparison/fetch_agx.py            # both configs
    python scripts/comparison/fetch_agx.py --only sobotka
    python scripts/comparison/fetch_agx.py --force    # download again

Requires git (and git-lfs when the Blender tag keeps its LUT files in LFS).
"""

from __future__ import annotations

import argparse
import datetime
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
DEST = REPO_ROOT / "data" / "third_party" / "agx"

SOBOTKA_URL = "https://github.com/sobotka/AgX"
SOBOTKA_REV = "a66ad4b1e74952531d95634d60fe25de0025462e"

BLENDER_URL = "https://projects.blender.org/blender/blender.git"
BLENDER_REV = "v4.5.0"
BLENDER_CONFIG_DIR = "release/datafiles/colormanagement"
BLENDER_LICENSE_DIR = "release/license"


def _git(*args: str, cwd: Path) -> str:
    done = subprocess.run(["git", *args], cwd=cwd, check=True, text=True,
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    return done.stdout.strip()


def _checkout(url: str, rev: str, work: Path, sparse_dirs: list[str] | None) -> str:
    """Shallow checkout of one revision. With sparse_dirs only those folders get their files."""
    work.mkdir(parents=True)
    _git("init", "-q", cwd=work)
    _git("remote", "add", "origin", url, cwd=work)
    fetch = ["fetch", "-q", "--depth", "1"]
    if sparse_dirs:
        _git("sparse-checkout", "init", "--cone", cwd=work)
        _git("sparse-checkout", "set", *sparse_dirs, cwd=work)
        fetch += ["--filter=blob:none"]
    _git(*fetch, "origin", rev, cwd=work)
    _git("checkout", "-q", "FETCH_HEAD", cwd=work)
    return _git("rev-parse", "HEAD", cwd=work)


def _assert_no_lfs_pointers(folder: Path) -> None:
    for path in folder.rglob("*"):
        if path.is_file() and path.stat().st_size < 400:
            if path.read_bytes().startswith(b"version https://git-lfs"):
                raise RuntimeError(
                    f"{path.name} is a git-lfs pointer, not the file. Install git-lfs "
                    "(git lfs install) and run this script again with --force.")


def _files(folder: Path) -> list[str]:
    return sorted(p.relative_to(folder).as_posix() for p in folder.rglob("*") if p.is_file())


def fetch_sobotka(tmp: Path) -> dict:
    work = tmp / "sobotka"
    commit = _checkout(SOBOTKA_URL, SOBOTKA_REV, work, None)
    out = DEST / "sobotka"
    shutil.rmtree(out, ignore_errors=True)
    shutil.copytree(work, out, ignore=shutil.ignore_patterns(".git"))
    _assert_no_lfs_pointers(out)
    return {"url": SOBOTKA_URL, "revision": SOBOTKA_REV, "commit": commit,
            "config": "sobotka/config.ocio", "files": _files(out)}


def fetch_blender(tmp: Path) -> dict:
    work = tmp / "blender"
    commit = _checkout(BLENDER_URL, BLENDER_REV, work, [BLENDER_CONFIG_DIR, BLENDER_LICENSE_DIR])
    out = DEST / "blender"
    shutil.rmtree(out, ignore_errors=True)
    shutil.copytree(work / BLENDER_CONFIG_DIR, out)
    license_dir = work / BLENDER_LICENSE_DIR
    if license_dir.is_dir():
        shutil.copytree(license_dir, out / "_license")
    for name in ("COPYING", "LICENSE", "AUTHORS"):
        if (work / name).is_file():
            (out / "_license").mkdir(exist_ok=True)
            shutil.copy2(work / name, out / "_license" / name)
    _assert_no_lfs_pointers(out)
    return {"url": BLENDER_URL, "revision": BLENDER_REV, "commit": commit,
            "source_path": BLENDER_CONFIG_DIR, "config": "blender/config.ocio",
            "files": _files(out)}


FETCHERS = {"sobotka": fetch_sobotka, "blender": fetch_blender}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--only", choices=sorted(FETCHERS), help="fetch one config only")
    parser.add_argument("--force", action="store_true", help="download even if already present")
    args = parser.parse_args()

    DEST.mkdir(parents=True, exist_ok=True)
    sources_path = DEST / "SOURCES.json"
    sources = json.loads(sources_path.read_text(encoding="utf-8")) if sources_path.is_file() else {}

    names = [args.only] if args.only else sorted(FETCHERS)
    with tempfile.TemporaryDirectory(prefix="fetch_agx_", ignore_cleanup_errors=True) as tmp:
        for name in names:
            if (DEST / name / "config.ocio").is_file() and not args.force:
                print(f"{name}: present, skipped (use --force to download again)")
                continue
            print(f"{name}: downloading ...", flush=True)
            try:
                info = FETCHERS[name](Path(tmp))
            except subprocess.CalledProcessError as err:
                print(f"{name}: git failed\n{err.stdout}", file=sys.stderr)
                return 1
            info["fetched"] = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
            sources[name] = info
            print(f"{name}: {len(info['files'])} files at commit {info['commit']}")

    sources_path.write_text(json.dumps(sources, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(f"written to {DEST}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
