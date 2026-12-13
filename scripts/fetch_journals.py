"""Optional local reconstruction. Install pdfplumber==0.11.9 separately."""
import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
from urllib.request import urlopen

from journal_layout import process, read_lines, getpages

DATA = Path(__file__).resolve().parents[1] / "datasets/references"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--pdf-dir", type=Path)
    mode.add_argument("--download", action="store_true")
    args = parser.parse_args()
    manifest = json.loads((DATA / "manifest.json").read_bytes())
    metadata = (DATA / "metadata.csv").read_bytes()
    if sha(metadata) != manifest["metadata_sha256"]:
        raise SystemExit("Wrong metadata")
    args.output.mkdir(parents=True, exist_ok=True)
    failures = []
    for row in csv.DictReader(io.StringIO(metadata.decode())):
        if row["distribution"] != "optional":
            continue
        key = row["document_id"]
        i = int(key[3:])
        assert i in (*range(1, 9), 15, 16)
        path = args.output / (key + ".txt")
        if path.exists():
            if sha(path.read_bytes()) != manifest["files"][key]:
                raise SystemExit(f"{key}: refusing to overwrite")
            continue
        try:
            if args.download:
                if not row["pdf_url"].startswith("https://jos.hueuni.edu.vn/"):
                    raise ValueError("URL")
                with urlopen(row["pdf_url"], timeout=45) as stream:
                    data = stream.read(32 * 1024 * 1024)
            else:
                data = (args.pdf_dir / (key + ".pdf")).read_bytes()
            if sha(data) != row["original_sha256"]:
                raise ValueError("PDF")
            with io.BytesIO(data) as pdf:
                pages = read_lines(pdf) if i <= 8 else getpages(i, pdf)
                text = process(i, pages)[0].encode()
            if sha(text) != manifest["files"][key]:
                raise ValueError("TXT")
            with path.open("xb") as output:
                output.write(text)
            print(key, "OK")
        except Exception as error:
            print(key, type(error).__name__, str(error)[:40])
            failures.append(key)
    if failures:
        raise SystemExit("Check publisher or provide exact PDFs with --pdf-dir.")


if __name__ == "__main__":
    main()
