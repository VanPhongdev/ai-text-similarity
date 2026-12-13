"""One immutable reference snapshot; the TF-IDF fit unit is a version."""
from dataclasses import dataclass

import numpy as np
from sklearn.metrics.pairwise import cosine_similarity

from plagiarism_checker.matching.lexical_matching import TfidfLexicalMatcher, prepare_text_for_matching
from plagiarism_checker.matching.passage_cache import encode, materialize, validate
from plagiarism_checker.matching.profiles import H0, Profile, digest, encoder
from plagiarism_checker.nlp.windows import mapped, windows


@dataclass(frozen=True)
class Document:
    document_id: int
    version_id: int
    title: str
    text: str
    # (real paragraph ID, original start, original end)
    parents: tuple[tuple[int, int, int], ...]
    attribution: str = ""
    category: str = "N/A"


@dataclass(frozen=True)
class Passage:
    document: Document
    start: int
    end: int
    parents: tuple[int, ...]
    ordinal: int

    def evidence(self) -> dict:
        doc = self.document
        return dict(ma_tai_lieu=doc.document_id, parent_ids=list(self.parents),
                    parent_ranges=[[i, max(self.start, a), min(self.end, b)]
                                   for i, a, b in doc.parents if i in self.parents],
                    category=doc.category,
                    start=self.start, end=self.end, ordinal=self.ordinal,
                    excerpt_hash=digest(doc.text[self.start:self.end]),
                    attribution=doc.attribution)


def link(doc: Document, offsets, spans: list[dict]) -> list[Passage]:
    result = []
    for i, span in enumerate(spans):
        a, b = offsets.original(span["start"], span["end"])
        parents = []
        cursor = a
        for parent, left, right in doc.parents:
            if left >= b:
                break
            if right <= a:
                continue
            if doc.text[cursor:left].strip():
                raise ValueError("Thiếu đoạn cha trong phiên bản.")
            parents.append(parent)
            cursor = max(cursor, right)
        if not parents or doc.text[cursor:b].strip():
            raise ValueError("Không xác định được đoạn nguồn.")
        result.append(Passage(doc, a, b, tuple(parents), i))
    return result


class PassageIndex:
    def __init__(self, documents: list[Document], profile: Profile = H0):
        if not documents or len({d.version_id for d in documents}) != len(documents):
            raise ValueError("Kho rỗng hoặc lặp mã phiên bản.")
        self.profile = profile
        self.documents = tuple(documents)
        self.passages: list[Passage] = []
        words, chunks, embeddings, metadata = [], [], [], []
        self.starts = []
        for doc in self.documents:
            self.starts.append(len(chunks))
            source = mapped(doc.text)
            item, vectors = materialize(source.text, profile)
            words.append(item["words"])
            chunks.extend(item["passages"])
            embeddings.append(vectors)
            self.passages.extend(link(doc, source, item["windows"]))
            metadata.append((doc.document_id, doc.version_id, doc.title, digest(doc.text), doc.attribution, doc.category,
                             doc.parents, item["windows"]))
        self.vectorizer = TfidfLexicalMatcher().vectorizer
        self.vectorizer.fit(words)
        self.lexical = self.vectorizer.transform(chunks)
        self.semantic = np.vstack(embeddings)
        validate(self.semantic, len(self.passages), profile)
        if self.lexical.shape[0] != len(self.passages):
            raise ValueError("Hai nhánh không cùng số đoạn.")
        self.fingerprint = digest([profile.metadata(), metadata,
                                   self.vectorizer.get_feature_names_out().tolist(),
                                   self.vectorizer.idf_.tolist()])
        self.semantic.setflags(write=False)

    def scores(self, text: str):
        """Bound the temporary pair matrices even for a very long input."""
        spans = windows(text, encoder(self.profile).tokenizer, self.profile, query=True)
        if not spans:
            raise ValueError("Không có nội dung hợp lệ.")
        for offset in range(0, len(spans), 32):
            batch = spans[offset:offset + 32]
            parts = [text[w.start:w.end] for w in batch]
            x = self.vectorizer.transform([prepare_text_for_matching(part) for part in parts])
            lexical = cosine_similarity(x, self.lexical)
            vectors = encode(parts, self.profile, query=True)
            semantic = np.clip(vectors @ self.semantic.T, -1, 1).astype(float)
            yield batch, lexical, semantic

    def top(self, scores: np.ndarray, k: int) -> list[int]:
        """MaxP per version. For equal scores retain catalog order then passage order."""
        values = np.maximum.reduceat(scores, self.starts)
        versions = np.argsort(-values, kind="stable")[:k]
        hits = []
        for i in versions:
            start = self.starts[i]
            end = self.starts[i+1] if i+1 < len(self.starts) else len(scores)
            hits.append(start + int(scores[start:end].argmax()))
        return hits
