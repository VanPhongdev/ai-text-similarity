"""Prepare the exact runtime files for H0. Never run remote model code."""
import argparse
import hashlib
import os
from pathlib import Path
import shutil
import sys
import tempfile
import time

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend/src"))
from plagiarism_checker.matching.profiles import E5_FILES, H0, enabled  # noqa: E402


def target():
    base = Path(os.environ.get("LOCALAPPDATA") or Path.home() / ".cache")
    default = base / "AI-text-similarity" / "models" / H0.revision
    return Path(os.environ.get("PLAGIARISM_E5_PATH") or default).expanduser().resolve()


def valid(path, expected):
    if not path.is_file():
        return False
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest() == expected


def prepare(dest, *, source=None, offline=False):
    missing = [name for name, expected in E5_FILES.items() if not valid(dest / name, expected)]
    if not missing:
        return dest
    if source is None:
        from huggingface_hub import snapshot_download

        for attempt in range(3):
            try:
                source = Path(snapshot_download(
                    H0.model, revision=H0.revision, allow_patterns=missing,
                    local_files_only=offline, token=False, max_workers=2,
                    force_download=attempt > 0 and not offline,
                ))
                if source.name == H0.revision and all(valid(source / k, E5_FILES[k]) for k in missing):
                    break
            except Exception:
                pass
            if offline or attempt == 2:
                raise RuntimeError("Thiếu model E5 đúng phiên bản. Kiểm tra mạng, dung lượng hoặc dùng --source.")
            time.sleep(2 ** attempt)
    if not all(valid(source / k, E5_FILES[k]) for k in missing):
        raise RuntimeError("Snapshot E5 sai checksum hoặc thiếu tệp.")
    for k in missing:
        path = dest / k
        path.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as temp:
            with (source / k).open("rb") as stream:
                shutil.copyfileobj(stream, temp)
        try:
            if not valid(Path(temp.name), E5_FILES[k]):
                raise RuntimeError("Sai checksum sau sao chép.")
            os.replace(temp.name, path)
        finally:
            Path(temp.name).unlink(missing_ok=True)
    return dest


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path)
    parser.add_argument("--offline", action="store_true")
    parser.add_argument("--destination", type=Path)
    parser.add_argument("--if-enabled", action="store_true")
    args = parser.parse_args()
    load_dotenv(ROOT / "backend/.env", interpolate=False)
    if args.if_enabled and not enabled():
        return
    prepare(args.destination or target(), source=args.source, offline=args.offline or os.getenv("HF_HUB_OFFLINE") == "1")
    print("E5 verified:", H0.revision)


if __name__ == "__main__":
    main()
