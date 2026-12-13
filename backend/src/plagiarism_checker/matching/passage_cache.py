"""Validated per-text derivatives. No database objects, pickle or cross-profile reuse."""
import hashlib
import json
import os
import tempfile
import zipfile
from dataclasses import asdict
from functools import lru_cache
from pathlib import Path

import numpy as np

from plagiarism_checker.matching.lexical_matching import prepare_text_for_matching
from plagiarism_checker.matching.profiles import Profile, digest, encoder
from plagiarism_checker.nlp.windows import windows


@lru_cache(maxsize=4)
def signature(profile: Profile) -> str:
    return digest(profile.metadata())


def directory() -> Path:
    return Path(os.getenv("PLAGIARISM_PROFILE_CACHE") or Path.home() / ".cache" / "plagiarism_checker")


def cache_path(text: str, profile: Profile) -> Path:
    return directory() / signature(profile) / (digest(text) + ".npz")


def validate(vectors: np.ndarray, count: int, profile: Profile) -> None:
    if (vectors.shape != (count, profile.dimension) or vectors.dtype != np.float32
            or not np.isfinite(vectors).all()
            or not np.allclose(np.linalg.norm(vectors, axis=1), 1, atol=1e-4)):
        raise ValueError("Vector không hợp lệ.")


def encode(parts: list[str], profile: Profile, *, query: bool) -> np.ndarray:
    model = encoder(profile)
    prefix = profile.query if query else profile.passage
    inputs = [prefix + s for s in parts]
    ids = model.tokenizer(inputs, truncation=False, padding=False, verbose=False)["input_ids"]
    if any(len(row) > profile.limit for row in ids):
        raise ValueError("Đầu vào vượt giới hạn tokenizer.")
    result = model.encode(inputs, normalize_embeddings=True, convert_to_numpy=True,
                          batch_size=8, show_progress_bar=False)
    validate(result, len(parts), profile)
    return result


def _checksum(raw: str, vectors: np.ndarray) -> str:
    return hashlib.sha256(raw.encode() + vectors.tobytes()).hexdigest()


def cached(text: str, profile: Profile) -> tuple[dict, np.ndarray] | None:
    path = cache_path(text, profile)
    if not path.exists():
        return None
    try:
        with np.load(path, allow_pickle=False) as item:
            raw, vectors = str(item["meta"]), item["vectors"]
            if str(item["checksum"]) != _checksum(raw, vectors):
                return None
        meta = json.loads(raw)
        if meta["profile"] != signature(profile) or meta["hash"] != digest(text):
            return None
        validate(vectors, len(meta["windows"]), profile)
        return meta, vectors
    except (OSError, ValueError, KeyError, EOFError, zipfile.BadZipFile):
        return None


def materialize(text: str, profile: Profile) -> tuple[dict, np.ndarray]:
    found = cached(text, profile)
    if found is not None:
        return found
    spans = windows(text, encoder(profile).tokenizer, profile, query=False)
    parts = [text[w.start:w.end] for w in spans]
    vectors = encode(parts, profile, query=False)
    meta = dict(profile=signature(profile), hash=digest(text),
                windows=[asdict(w) for w in spans],
                words=prepare_text_for_matching(text),
                passages=[prepare_text_for_matching(part) for part in parts])
    raw = json.dumps(meta, ensure_ascii=False, separators=(",", ":"))
    path = cache_path(text, profile)
    path.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        np.savez(tmp, meta=raw, vectors=vectors, checksum=_checksum(raw, vectors))
    try:
        os.replace(tmp.name, path)
    finally:
        Path(tmp.name).unlink(missing_ok=True)
    return meta, vectors
