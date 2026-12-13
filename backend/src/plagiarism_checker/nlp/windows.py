"""Track normalized code points back to source strings without decoding token IDs."""
from dataclasses import dataclass
from bisect import bisect_right
import re
import unicodedata

from plagiarism_checker.matching.profiles import Profile
from plagiarism_checker.nlp.preprocessing import normalize_text, split_sentences


@dataclass(frozen=True)
class Window:
    start: int
    end: int
    tokens: int
    sentence: int = 0


@dataclass
class TextMap:
    raw: str
    text: str
    offsets: list[tuple[int, int]]

    def original(self, start: int, end: int) -> tuple[int, int]:
        return self.offsets[start][0], self.offsets[end - 1][1]


def mapped(raw: str) -> TextMap:
    chars, offsets = [], []
    for match in re.finditer(r"\s+|[^\s][\u0300-\u036f]*", raw):
        if match[0].isspace():
            if not chars or match.end() == len(raw):
                continue
            value = " "
        else:
            value = unicodedata.normalize("NFC", match[0])
        chars.append(value)
        offsets.extend([match.span()] * len(value))
    text = "".join(chars)
    if text != normalize_text(raw):
        raise ValueError("Không thể ánh xạ chính xác ký tự sau chuẩn hóa.")
    return TextMap(raw, text, offsets)


def sentence_ranges(text: str) -> list[tuple[int, int]]:
    spans = []
    cursor = 0
    for sent in split_sentences(text):
        while cursor < len(text) and text[cursor].isspace():
            cursor += 1
        if not text.startswith(sent, cursor):
            # A segmenter can rewrite punctuation. Preserve the unconsumed tail.
            break
        spans.append((cursor, cursor + len(sent)))
        cursor += len(sent)
    if text[cursor:].strip():
        spans.append((cursor, len(text)))
    return spans


def windows(text: str, tokenizer, profile: Profile, *, query: bool) -> list[Window]:
    prefix = profile.query if query else profile.passage
    ranges = sentence_ranges(text) if query else [(0, len(text))]
    result = []
    for number, (left, right) in enumerate(ranges):
        line = text[left:right]
        offsets = tokenizer(line, add_special_tokens=False, return_offsets_mapping=True,
                            truncation=False, verbose=False)["offset_mapping"]
        ends = [b for _, b in offsets]
        a = 0
        while a < len(line):
            while a < len(line) and line[a].isspace():
                a += 1
            if a == len(line):
                break
            boundary = bisect_right(ends, a) + profile.budget
            b = len(line) if boundary >= len(ends) else ends[boundary - 1]
            if b < len(line):
                cut = max(line.rfind(p, a, b) for p in (". ", "? ", "! ", "; "))
                if cut >= a + int(.75 * (b - a)):
                    b = cut + 1
            while b > a:
                part = line[a:b].rstrip()
                count = len(tokenizer(part, add_special_tokens=False, verbose=False)["input_ids"])
                total = len(tokenizer(prefix + part, truncation=False, verbose=False)["input_ids"])
                if count <= profile.budget and total <= profile.limit and part:
                    break
                b -= 1
            if b <= a:
                raise ValueError("Không thể phân đoạn trong ngân sách token.")
            result.append(Window(left + a, left + a + len(part), count, number))
            a = b
    cursor = 0
    for window in result:
        if window.start < cursor or text[cursor:window.start].strip():
            raise ValueError("Sai biên đoạn văn bản.")
        cursor = window.end
    if text[cursor:].strip():
        raise ValueError("Còn nội dung chưa được xử lý.")
    return result


def coverage(text: str, intervals: list[tuple[int, int]]) -> tuple[int, int]:
    cursor = marked = 0
    for a, b in sorted(intervals):
        if not 0 <= a < b <= len(text):
            raise ValueError("Vị trí đánh dấu không hợp lệ.")
        marked += sum(not c.isspace() for c in text[max(cursor, a):b])
        cursor = max(cursor, b)
    return marked, sum(not c.isspace() for c in text)
