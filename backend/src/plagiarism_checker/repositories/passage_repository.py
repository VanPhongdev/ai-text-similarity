"""Build active versions from real rows independently of legacy MiniLM vectors."""
from plagiarism_checker.db.database import managed_connection
from plagiarism_checker.matching.passage_index import Document
from plagiarism_checker.matching.profiles import IndexUnavailable, digest

_ACTIVE = """
FROM tai_lieu_tham_chieu d
LEFT JOIN LATERAL (
    SELECT * FROM phien_ban_tai_lieu
    WHERE ma_tai_lieu=d.ma_tai_lieu
    ORDER BY so_phien_ban DESC LIMIT 1
) v ON true
LEFT JOIN doan_tham_chieu s USING (ma_phien_ban_tai_lieu)
WHERE d.dang_hoat_dong=1
ORDER BY d.ma_tai_lieu, s.vi_tri_bat_dau, s.thu_tu_doan, s.ma_doan
"""


def snapshot_key() -> str:
    # xmin changes when a row is edited, even if the document key is unchanged.
    with managed_connection() as db:
        rows = db.execute("""
            SELECT d.ma_tai_lieu,d.xmin::text,v.ma_phien_ban_tai_lieu,v.row_version,
                   v.hash_noi_dung,s.ma_doan,s.xmin::text,s.vi_tri_bat_dau,s.vi_tri_ket_thuc
        """ + _ACTIVE.replace("SELECT *", "SELECT *, xmin::text AS row_version")).fetchall()
    return digest(rows)


def active_documents() -> list[Document]:
    with managed_connection() as db:
        rows = db.execute("""
            SELECT d.ma_tai_lieu, v.ma_phien_ban_tai_lieu, d.tieu_de, d.mo_ta,
                   s.ma_doan, s.vi_tri_bat_dau, s.vi_tri_ket_thuc, s.noi_dung_goc
        """ + _ACTIVE).fetchall()
        if any(row[1] is None or row[4] is None for row in rows):
            raise IndexUnavailable("Tài liệu đang bật thiếu phiên bản hoặc đoạn nguồn.")
        versions = list(dict.fromkeys(r[1] for r in rows))
        texts = dict(db.execute("""
            SELECT ma_phien_ban_tai_lieu, van_ban_goc
            FROM phien_ban_tai_lieu WHERE ma_phien_ban_tai_lieu=ANY(%s)
        """, (versions,)).fetchall()) if versions else {}
    parents = {vid: [] for vid in versions}
    for _, vid, _, _, segment, start, end, raw in rows:
        text = texts.get(vid)
        if not text or not 0 <= start < end <= len(text) or text[start:end] != raw:
            raise IndexUnavailable("Đoạn nguồn không khớp với biên của phiên bản.")
        parents[vid].append((segment, start, end))
    docs = {}
    for doc, vid, title, description, *_ in rows:
        if vid not in docs:
            credit = description if description and description.startswith("Nguồn mở · ") else ""
            docs[vid] = Document(doc, vid, title, texts[vid], tuple(parents[vid]), credit)
    return list(docs.values())
