"""Verify an operational release and add only unseen documents to H0."""
import argparse
import csv
import hashlib
import json
import os
import unicodedata
from contextlib import contextmanager
from pathlib import Path

from dotenv import load_dotenv
from download_model import ROOT, enabled, prepare, target

DATA = ROOT / "datasets/references"
SCHEMA = ROOT / "database/schema.sql"
SCHEMA_SHA = "1819310a4f40b415427dda9f93956d3e7edce376faadd9db9b397795e6b7497e"
EXPECTED = "6a607326f2783ed1d6ad91b26e0bc6d3eb01310212a62bdd1db9f36bd4a30cec"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def metadata():
    manifest = json.loads((DATA / "manifest.json").read_bytes())
    path = DATA / "metadata.csv"
    if sha(path.read_bytes()) != manifest["metadata_sha256"]:
        raise ValueError("metadata.csv")
    with path.open(encoding="utf-8", newline="") as stream:
        records = list(csv.DictReader(stream))
    if len(records) != len(manifest["files"]) or len(records) != 750:
        raise ValueError("manifest.json")
    seen = set()
    for row in records:
        key = row["document_id"]
        if (not key.isalnum() or manifest["files"][key] != row["normalized_sha256"]
                or not row["attribution"] or not row["license_url"] or not row["changes"]
                or row["db_normalized_sha256"] in seen):
            raise ValueError(key)
        seen.add(row["db_normalized_sha256"])
    return records


def corpus(optional=None):
    from plagiarism_checker.nlp.preprocessing import normalize_text

    for row in metadata():
        directory = DATA / "documents" if row["distribution"] == "included" else optional
        if directory is None:
            continue
        key = row["document_id"]
        raw = (directory / (key + ".txt")).read_bytes()
        text = raw.decode("utf-8")
        if (sha(raw) != row["normalized_sha256"] or "\r" in text
                or not unicodedata.is_normalized("NFC", text)
                or sha(normalize_text(text).encode()) != row["db_normalized_sha256"]):
            raise ValueError("Sai nội dung " + key)
        yield row, text


def verify(db):
    queries = (
        "SELECT table_name,column_name,ordinal_position,data_type,udt_name,column_default,"
        "is_nullable,is_identity,collation_name FROM information_schema.columns WHERE table_schema='public'",
        "SELECT c.relname,conname,pg_get_constraintdef(o.oid),convalidated FROM pg_constraint o "
        "JOIN pg_class c ON c.oid=o.conrelid WHERE c.relnamespace='public'::regnamespace",
        "SELECT tablename,indexname,indexdef FROM pg_indexes WHERE schemaname='public'",
        "SELECT extname,extversion FROM pg_extension",
        "SELECT table_name FROM information_schema.tables WHERE table_schema='public'",
        "SELECT event_object_table,trigger_name,action_statement FROM information_schema.triggers "
        "WHERE trigger_schema='public'",
    )
    actual = [sorted(db.execute(query).fetchall()) for query in queries]
    if sha(json.dumps(actual, default=str).encode()) != EXPECTED:
        raise RuntimeError("Schema PostgreSQL khác bản đã xác minh. Dừng, không tự nâng cấp.")


@contextmanager
def exclusive():
    from plagiarism_checker.db.database import get_connection

    if not enabled():
        raise RuntimeError("Cần cấu hình H0.")
    with get_connection() as db:
        db.autocommit = True
        if not db.execute("SELECT pg_try_advisory_lock(381731025)").fetchone()[0]:
            raise RuntimeError("Hãy dừng API trước khi nhập.")
        yield db


def initialize(db):
    raw = SCHEMA.read_bytes()
    if sha(raw) != SCHEMA_SHA:
        raise RuntimeError("Sai schema.sql. Kiểm tra CRLF và phiên bản.")
    with db.transaction():
        if db.execute("SELECT 1 FROM pg_class WHERE relnamespace='public'::regnamespace").fetchone():
            raise RuntimeError("Chỉ khởi tạo schema trống.")
        db.execute(raw.decode())
        verify(db)


def run_import(db, records, dry=False, batch=25):
    from plagiarism_checker.services.reference_service import add_reference_document

    verify(db)
    user = db.execute("SELECT ma_nguoi_dung FROM nguoi_dung WHERE vai_tro='admin' "
                      "AND trang_thai='active' ORDER BY 1 LIMIT 1").fetchone()
    if not dry and not user:
        raise RuntimeError("Cần quản trị viên hoạt động.")
    existing = db.execute("SELECT tieu_de,hash_noi_dung,ten_tap_tin_nguon FROM tai_lieu_tham_chieu "
                          "LEFT JOIN phien_ban_tai_lieu USING(ma_tai_lieu)").fetchall()
    titles = {r[0].split(" · ")[0] for r in existing}
    hashes = {r[1] for r in existing}
    names = {r[2] for r in existing}
    added = 0
    for pos, (row, text) in enumerate(records, 1):
        key = row["document_id"]
        name = key + ".txt"
        if ("manual:" + key in titles or row["db_normalized_sha256"] in hashes or name in names):
            continue
        if not dry:
            try:
                add_reference_document(
                    key + " · " + row["title"], text, user[0],
                    description=" · ".join([row["attribution"], row["license_url"], row["changes"]]),
                    source_filename=name, source_type="upload", reject_duplicate_content=True,
                )
            except Exception as exc:
                raise RuntimeError(f"Lỗi nhập {key} ({type(exc).__name__}). Có thể chạy lại.") from None
        added += 1
        if added % batch == 0:
            print("Progress", pos, "/", len(records), flush=True)
    print("Planned" if dry else "Added", added, "Skipped", len(records) - added)


def check_index():
    from plagiarism_checker.services.resources import get_resources

    index = get_resources()["passage_index"]
    print("Active versions / passages:", len(index.documents) if index else 0,
          len(index.passages) if index else 0)
    return index


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--journals", type=Path)
    parser.add_argument("--batch-size", type=int, default=25)
    mode = parser.add_mutually_exclusive_group(required=True)
    for flag in ("verify-files", "dry-run", "init-empty", "apply", "verify-index"):
        mode.add_argument("--" + flag, action="store_true")
    args = parser.parse_args()
    load_dotenv(ROOT / "backend/.env", interpolate=False)
    if args.batch_size <= 0:
        parser.error("Batch size must be positive")
    if args.init_empty:
        with exclusive() as db:
            initialize(db)
        return
    records = list(corpus(args.journals))
    print("Verified:", len(records))
    if args.verify_files:
        return
    os.environ.setdefault("PLAGIARISM_E5_PATH", str(target()))
    with exclusive() as db:
        verify(db)
        if not args.dry_run:
            prepare(target(), offline=os.getenv("HF_HUB_OFFLINE") == "1")
        if not args.verify_index:
            run_import(db, records, dry=args.dry_run, batch=args.batch_size)
        if not args.dry_run:
            check_index()


if __name__ == "__main__":
    main()
