"""Opt-in, immutable scoring profiles. Existing installations use legacy."""
from dataclasses import asdict, dataclass
from functools import lru_cache
import hashlib
import json
import os
from pathlib import Path

from plagiarism_checker.core.config import env_choice
from plagiarism_checker.matching.semantic_matching import MODEL_NAME, MODEL_REVISION


@dataclass(frozen=True)
class Profile:
    name: str
    model: str
    revision: str
    budget: int
    limit: int
    query: str
    passage: str
    alpha: float
    threshold: float
    dimension: int = 384
    pooling: str = "attention-mask-mean"
    normalization: str = "L2-float32"
    preprocessing: str = "NFC-whitespace-underthesea-v1"
    strategy: str = "punctuation-offset-v1"
    overlap: int = 0
    version: str = "AI04-v1"

    def metadata(self) -> dict:
        from importlib.metadata import version
        return {**asdict(self), "tokenizer_revision": self.revision,
                "libraries": {name: version(name) for name in (
                    "underthesea", "scikit-learn", "sentence-transformers", "transformers", "tokenizers", "torch"
                )}}


H0 = Profile("h0", "intfloat/multilingual-e5-small", "614241f622f53c4eeff9890bdc4f31cfecc418b3",
             400, 512, "query: ", "passage: ", 0.25, 0.7190100184219044)
# G is a diagnostic control. Its uncalibrated threshold is never used in production.
G = Profile("g", MODEL_NAME, MODEL_REVISION, 126, 128, "", "", .5, .50)
E5_FILES = {
    "modules.json": "c6e29747481e8b5dd2b58401966aeac910de39092f90cda9a704b1545f902b04",
    "special_tokens_map.json": "d05497f1da52c5e09554c0cd874037a083e1dc1b9cfd48034d1c717f1afc07a7",
    "sentencepiece.bpe.model": "cfc8146abe2a0488e9e2a0c56de7952f7c11ab059eca145a0a727afce0db2865",
    "model.safetensors": "1a55775f53449dac10a2bcbc312469fac40b96d53198c407081a831f81c98477",
    "tokenizer.json": "0b44a9d7b51c3c62626640cda0e2c2f70fdacdc25bbbd68038369d14ebdf4c39",
    "tokenizer_config.json": "a1d6bc8734a6f635dc158508bef000f8e2e5a759c7d92f984b2c86e5ff53425b",
    "config.json": "69137736cab8b8903a07fe8afaafdda25aac55415a12a55d1bffa9f581abf959",
    "sentence_bert_config.json": "948201d8329907aae938fa62f9ceeed53f5694dacc2b87b9f3b78b37ee986529",
    "1_Pooling/config.json": "987f7a67a38fa564c849bb5d277c52ab9088a84368fc0be31a354125aebb12a0",
}


def enabled() -> bool:
    return env_choice("PLAGIARISM_PROFILE", "legacy", ("legacy", "h0")) == "h0"


def digest(data: object) -> str:
    raw = json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(raw.encode()).hexdigest()


class IndexUnavailable(RuntimeError):
    """Never silently switch encoder profiles."""


@lru_cache(maxsize=2)
def encoder(profile: Profile):
    from sentence_transformers import SentenceTransformer
    local = os.getenv("PLAGIARISM_E5_PATH") if profile == H0 else None
    if local:
        for name, expected in E5_FILES.items():
            with (Path(local) / name).open("rb") as file:
                if hashlib.file_digest(file, "sha256").hexdigest() != expected:
                    raise IndexUnavailable("Sai checksum của mô hình E5.")
        model = SentenceTransformer(local, local_files_only=True, device="cpu")
    else:
        model = SentenceTransformer(profile.model, revision=profile.revision, device="cpu")
    if (model.max_seq_length != profile.limit or not model.tokenizer.is_fast
            or model.tokenizer.num_special_tokens_to_add(pair=False) != 2
            or model.get_embedding_dimension() != profile.dimension
            or model[1].pooling_mode not in ("mean", ["mean"], ("mean",))):
        raise IndexUnavailable("Cấu hình mô hình hoặc tokenizer không khớp.")
    return model
