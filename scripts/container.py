"""One-shot initialization and single worker entrypoint for Compose."""
import os
from pathlib import Path
import sys

from psycopg.conninfo import make_conninfo

KEYS = Path("/run/keys")


def configure():
    os.environ["PLAGIARISM_POSTGRES_DSN"] = make_conninfo(
        host="db", dbname="similarity", user="similarity",
        password=Path("/run/db-key/app").read_text(), connect_timeout=10,
    )
    os.environ["PLAGIARISM_SECRET_KEY"] = (KEYS / "signing").read_text()
    if os.getenv("PLAGIARISM_ENV") == "production":
        import re
        if not re.fullmatch(r"[a-z0-9][a-z0-9.-]+\.[a-z]+", os.environ["PUBLIC_HOST"]):
            raise SystemExit("Invalid PUBLIC_HOST")


def bootstrap():
    from import_references import check_index, corpus, exclusive, initialize, run_import, verify
    from download_model import prepare, target
    from plagiarism_checker.services.user_service import create_initial_admin_account

    from urllib.request import urlopen
    from plagiarism_checker.db.database import get_connection

    marker = Path("/state/initializing")
    if not marker.exists():
        # A second compose up can re-run one-shot services beside a healthy API.
        with get_connection() as probe:
            if not probe.execute("SELECT pg_try_advisory_xact_lock(381731025)").fetchone()[0]:
                from urllib.request import Request
                import json

                host = os.environ.get("PUBLIC_HOST", "127.0.0.1")
                request = Request("http://backend:8000/api/health", headers={"Host": host})
                with urlopen(request, timeout=10) as result:
                    if json.load(result) == {"status": "ok"}:
                        print("API already owns the ready index.")
                        return
                raise RuntimeError("Kho đang bận.")
    with exclusive() as db:
        empty = not db.execute("SELECT 1 FROM pg_class WHERE relnamespace='public'::regnamespace").fetchone()
        if empty:
            marker.write_text("operational-v1")
            initialize(db)
        verify(db)
        print("PostgreSQL verified. Preparing E5.")
        prepare(target(), offline=os.getenv("HF_HUB_OFFLINE") == "1")
        print("E5 verified.")
        if marker.exists():
            if not db.execute("SELECT 1 FROM nguoi_dung").fetchone():
                password = (KEYS / "admin").read_text()
                create_initial_admin_account("manager", "manager@example.invalid", "Quản trị", password, password)
            records = list(corpus())
            run_import(db, records)
            index = check_index()
            if not index or len(index.documents) != len(records) or len(index.passages) != sum(
                    int(row["chunks"]) for row, _ in records):
                raise RuntimeError("Kho khởi tạo chưa đầy đủ.")
            marker.unlink()
        else:
            check_index()


if __name__ == "__main__":
    configure()
    if sys.argv[1:] == ["init"]:
        bootstrap()
    elif sys.argv[1:] == ["serve"]:
        import uvicorn
        os.environ["HF_HUB_OFFLINE"] = "1"
        sys.path.insert(0, "/app/backend/src")
        uvicorn.run("plagiarism_checker.api.main:app", host="0.0.0.0", port=8000,
                    workers=1, proxy_headers=False, access_log=False)
    elif sys.argv[1:2] == ["import"]:
        import import_references
        del sys.argv[1]
        import_references.main()
    else:
        raise SystemExit("Expected init, serve or import.")
