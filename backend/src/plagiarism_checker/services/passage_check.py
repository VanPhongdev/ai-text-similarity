"""Hybrid checks with sentence-level navigation and precise marked subranges."""
from datetime import datetime
from time import perf_counter

import numpy as np

from plagiarism_checker.matching.hybrid_matching import classify_sentence_severity
from plagiarism_checker.matching.passage_index import PassageIndex
from plagiarism_checker.nlp.preprocessing import preprocess_text
from plagiarism_checker.nlp.windows import coverage, mapped, sentence_ranges


def _hit(index: PassageIndex, j: int, lexical, semantic, score, query_window) -> dict:
    passage = index.passages[j]
    doc = passage.document
    name = doc.title.removeprefix("manual:").removeprefix("dataset:")
    return dict(reference_index=j, ma_doan=passage.parents[0],
                ma_phien_ban_tai_lieu=doc.version_id, reference_key=doc.title, pair_id=name,
                category=doc.category,
                reference_text=doc.text[passage.start:passage.end],
                evidence={**passage.evidence(), "query": [query_window.start, query_window.end]},
                lexical_score=float(lexical), raw_semantic_score=float(semantic),
                semantic_score=max(0., float(semantic)), similarity_score=float(score),
                similarity_percentage=round(float(score)*100, 2),
                dang_chu_y=int(score >= index.profile.threshold))


def _ranked(hit: dict, rank: int, count: int) -> dict:
    return {**{k: hit[k] for k in ("ma_phien_ban_tai_lieu", "reference_key", "pair_id",
                                   "category", "reference_text", "evidence", "similarity_percentage")},
            "diem_tu_vung_cao_nhat": hit["lexical_score"],
            "diem_ngu_nghia_cao_nhat": hit["semantic_score"],
            "diem_tong_hop_cao_nhat": hit["similarity_score"],
            "so_doan_dang_chu_y": count, "thu_hang": rank}


def check_passages(raw: str, index: PassageIndex, source: str, filename: str | None, k: int) -> dict:
    started = perf_counter()
    profile = index.profile
    mapping = mapped(raw)
    text = mapping.text
    processed = preprocess_text(raw)
    boundaries = sentence_ranges(text)
    hits = [{} for _ in boundaries]
    marked = [[] for _ in boundaries]
    for spans, lexical, semantic in index.scores(text):
        hybrid = profile.alpha * lexical + (1-profile.alpha) * np.maximum(semantic, 0)
        for w, left, right, scores in zip(spans, lexical, semantic, hybrid, strict=True):
            winners = index.top(scores, k)
            if scores[winners[0]] >= profile.threshold:
                marked[w.sentence].append((w.start, w.end))
            best = hits[w.sentence]
            for j in winners:
                version = index.passages[j].document.version_id
                previous = best.get(version)
                if previous is None or scores[j] > previous["similarity_score"]:
                    best[version] = _hit(index, j, left[j], right[j], scores[j], w)
    segments, counts, overall = [], {}, {}
    order = {doc.version_id: i for i, doc in enumerate(index.documents)}
    def priority(hit: dict) -> tuple:
        return -hit["similarity_score"], order[hit["ma_phien_ban_tai_lieu"]]
    for i, (a, b) in enumerate(boundaries):
        matches = sorted(hits[i].values(), key=priority)[:k]
        for hit in matches:
            v = hit["ma_phien_ban_tai_lieu"]
            counts[v] = counts.get(v, 0) + hit["dang_chu_y"]
            if v not in overall or priority(hit) < priority(overall[v]):
                overall[v] = hit
        first = matches[0]
        score = first["similarity_score"]
        length = sum(not c.isspace() for c in text[a:b])
        segments.append(dict(
            thu_tu_doan=i, noi_dung_goc=text[a:b], noi_dung_chuan_hoa=text[a:b],
            vi_tri_bat_dau=a, vi_tri_ket_thuc=b, do_dai_tinh_overall=length,
            diem_tu_vung_tot_nhat=first["lexical_score"],
            diem_ngu_nghia_cosine_tot_nhat=first["raw_semantic_score"],
            diem_ngu_nghia_sau_cat_tot_nhat=first["semantic_score"],
            diem_tong_hop_tot_nhat=score, similarity_percentage=first["similarity_percentage"],
            ma_doan_tham_chieu_tot_nhat=first["ma_doan"], dang_chu_y=int(bool(marked[i])),
            severity=classify_sentence_severity(score, profile.threshold), matches=matches,
            marked_ranges=[list(v) for v in marked[i]], original_range=list(mapping.original(a, b))))
    top = [_ranked(hit, rank, counts[hit["ma_phien_ban_tai_lieu"]])
           for rank, hit in enumerate(sorted(overall.values(), key=priority)[:k], start=1)]
    flagged, total = coverage(text, [v for group in marked for v in group])
    if not total:
        raise ValueError("Văn bản trống.")
    average = sum(s["do_dai_tinh_overall"]*s["diem_tong_hop_tot_nhat"] for s in segments)/total
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    summary = dict(ma_lan_kiem_tra=None, ngay_tao=now, ngay_hoan_thanh=now,
                   thoi_gian_xu_ly_ms=max(1, int((perf_counter()-started)*1000)),
                   trang_thai="success", thong_bao_loi=None, loai_nguon_dau_vao=source,
                   ten_tap_tin_dau_vao=filename, van_ban_goc_dau_vao=raw,
                   van_ban_chuan_hoa_dau_vao=text, so_cau_dau_vao=len(segments),
                   so_cau_dang_chu_y=sum(bool(group) for group in marked),
                   tong_do_dai_dau_vao=total, tong_do_dai_danh_dau=flagged,
                   diem_tong_the=round(100*flagged/total, 2), diem_trung_binh_ket_hop=round(100*average, 2),
                   diem_ket_hop_cao_nhat=top[0]["similarity_percentage"],
                   hash_kho_tham_chieu=index.fingerprint, so_phien_ban_kho=len(index.documents))
    config = dict(alpha=profile.alpha, lexical_weight=profile.alpha, nguong_danh_dau=profile.threshold,
                  top_k=k, phuong_phap_tu_vung="tfidf", phien_ban_phuong_phap_tu_vung="version-fit-v1",
                  ten_mo_hinh_ngu_nghia=profile.model, phien_ban_mo_hinh_ngu_nghia=profile.revision,
                  phien_ban_tien_xu_ly=profile.preprocessing, phien_ban_phan_doan=profile.strategy,
                  phien_ban_cong_thuc_diem=profile.version, don_vi_do_dai_overall="nonwhite_nfc",
                  phuong_phap_tong_hop_diem="M2", cau_hinh_nguong={"flag_threshold": profile.threshold},
                  tham_so_thuat_toan=profile.metadata())
    return dict(ma_lan_kiem_tra=None, summary=summary, config=config, preprocessing=processed,
                input_segments=segments, top_references=top)
