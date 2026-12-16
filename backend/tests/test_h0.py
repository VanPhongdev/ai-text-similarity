"""H0 integration is opt-in and uses the same isolated database as the API suite."""
import io
import os
import unicodedata

import numpy as np
import pytest
from docx import Document
from fastapi.testclient import TestClient

from plagiarism_checker.api.main import app
from plagiarism_checker.matching.passage_cache import cache_path, cached, validate
from plagiarism_checker.matching.profiles import H0, G, encoder
from plagiarism_checker.nlp.windows import coverage, mapped, windows
from plagiarism_checker.services import resources, user_service, dataset_loader


@pytest.mark.parametrize("intervals,expected", [
    ([], 0), ([(0, 7)], 6), ([(0, 4), (0, 4)], 3),
    ([(0, 5), (2, 6)], 5), ([(0, 2), (5, 7)], 4),
])
def test_union(intervals, expected):
    assert coverage("ab c😀.x", intervals) == (expected, 6)
    assert coverage("   ", []) == coverage("", []) == (0, 0)


def test_mapping_and_profile(tmp_path, monkeypatch):
    raw = "  " + unicodedata.normalize("NFD", "Tiếng Việt") + "\n\n  🚀 𠀀!"
    normalized = mapped(raw)
    assert normalized.text == "Tiếng Việt 🚀 𠀀!"
    assert raw[slice(*normalized.original(0, 5))] == unicodedata.normalize("NFD", "Tiếng")
    monkeypatch.setenv("PLAGIARISM_PROFILE_CACHE", str(tmp_path))
    path = cache_path(raw, H0)
    assert path != cache_path(raw, G) and path != cache_path(raw + "x", H0)
    path.parent.mkdir()
    path.write_bytes(b"PK\x03\x04bad")
    assert cached(raw, H0) is None
    for value in (0, np.inf, np.nan):
        with pytest.raises(ValueError):
            validate(np.full((1, 384), value, np.float32), 1, H0)


@pytest.mark.skipif(not os.getenv("PLAGIARISM_E5_PATH"), reason="requires verified E5 snapshot")
def test_roundtrip_h0(backend_database, monkeypatch, tmp_path):
    monkeypatch.setenv("PLAGIARISM_PROFILE_CACHE", str(tmp_path))
    monkeypatch.setenv("PLAGIARISM_PROFILE", "legacy")
    dataset = dataset_loader.load_dataset()[:2]
    monkeypatch.setattr(resources, "load_dataset", lambda: dataset)
    sample = dataset[0]["input_text"]
    base = "/api/admin/references"
    checks = "/api/checks"
    def login(client, username):
        assert client.post("/api/auth/login", json=dict(username=username, password=pw)).status_code == 200

    def check(response):
        assert response.status_code == 201, response.text[:300]
        return response.json()

    def reopen(client, result):
        path = checks + "/" + str(result["ma_lan_kiem_tra"])
        loaded = client.get(path).json()
        assert loaded["summary"]["diem_tong_the"] == result["summary"]["diem_tong_the"]
        assert loaded["top_references"] == result["top_references"]
        if result["config"]["phuong_phap_tong_hop_diem"] == "M2":
            for before, after in zip(result["input_segments"], loaded["input_segments"], strict=True):
                assert before["marked_ranges"] == after["marked_ranges"]
                for a, b in zip(before["matches"], after["matches"], strict=True):
                    for key in ("reference_text", "evidence", "reference_index", "ma_doan", "similarity_score"):
                        assert a[key] == b[key]
            for kind in ("html", "csv", "md"):
                export = client.get(path + "/report?format=" + kind)
                assert export.status_code == 200 and "M2" in export.content.decode("utf-8-sig")

    pw = os.urandom(12).hex()
    with TestClient(app, base_url="https://testserver") as user:
        admin = TestClient(app, base_url="https://testserver")
        user_service.create_initial_admin_account("manager", "manager@example.org", "Admin", pw, pw)
        user_service.register("student", "student@example.org", "Student", pw, pw, None)
        login(user, "student")
        login(admin, "manager")
        old = check(user.post(checks, data=dict(text=sample)))
        monkeypatch.setenv("PLAGIARISM_PROFILE", "h0")
        assert user.get(base).status_code == admin.get(checks).status_code == 403
        assert user.post(checks, data={"text": " "}).status_code == 422
        assert user.post(checks, data={"text": "… !!!"}).status_code == 422
        assert user.post(checks, files={"file": ("empty.txt", b"...?!")}).status_code == 422
        path = os.environ["PLAGIARISM_E5_PATH"]
        monkeypatch.setenv("PLAGIARISM_E5_PATH", str(tmp_path))
        encoder.cache_clear()
        assert user.post(checks, data=dict(text=sample)).status_code == 503
        monkeypatch.setenv("PLAGIARISM_E5_PATH", path)
        assert check(user.post(checks, data=dict(text=sample)))["config"]["alpha"] == .25
        fragment = "Vườn cây trồng nhiều cam và bưởi trên vùng đất phù sa màu mỡ " * 30
        tail = "Hệ thống kiểm định định danh bằng sinh trắc học sử dụng dấu vân tay. "
        raw = fragment + "\n\n" + fragment + "\n\n" + tail * 5
        docs = [check(admin.post(base, json={"title": title, "content": raw}))
                for title in ("Bản một", "Bản hai")]
        index = resources.get_resources()["passage_index"]
        assert resources.get_resources()["passage_index"] is index
        assert len(index.documents[-1].parents) == 3
        assert len(set(p.parents for p in index.passages if p.document == index.documents[-1])) > 1
        query = unicodedata.normalize("NFD", "🚀 𠀀.  " + tail.strip())
        result = check(user.post(checks, data=dict(text=query)))
        top = result["top_references"]
        assert len(set(r["ma_phien_ban_tai_lieu"] for r in top)) == len(top) <= 5
        assert [r["evidence"]["ma_tai_lieu"] for r in top[:2]] == [v["ma_tai_lieu"] for v in docs]
        assert tail.strip() in top[0]["reference_text"] and top[0]["evidence"]["start"] > 0
        reopen(user, result)
        long = fragment * 2 + tail
        spans = windows(long.strip(), encoder(H0).tokenizer, H0, query=True)
        assert len(spans) > 2 and all(w.tokens <= 400 for w in spans)
        assert "".join(long.split()) == "".join("".join(long[w.start:w.end].split()) for w in spans)
        answer = check(user.post(checks, files={"file": ("long.txt", long.encode())}))
        assert answer["summary"]["ten_tap_tin_dau_vao"] == "long.txt"
        reopen(user, answer)
        # One long sentence with an exact prefix and unrelated continuation.
        # Repetition may itself trigger a false positive. Check coverage independently.
        repeated = fragment * 2 + "khí quyển sao Hỏa có lượng bụi và băng " * 100
        repeated_result = check(user.post(checks, data=dict(text=repeated)))
        repeated_row = repeated_result["input_segments"][0]
        marked, total = coverage(mapped(repeated).text, repeated_row["marked_ranges"])
        assert repeated_result["summary"]["diem_tong_the"] == round(100 * marked / total, 2)
        continuation = (
            "Công tác lập kế hoạch giảng dạy cần dựa trên kết quả học tập của sinh viên "
            "qua các học kỳ với mục tiêu phân bổ thời lượng hợp lý giữa lý thuyết và thực hành "
            "đội ngũ giảng viên cần xây dựng ngân hàng đề thi nhằm đánh giá khả năng tiếp thu "
            "kiến thức của từng nhóm người học trong quá trình chuyển đổi chương trình đào tạo "
            "các phòng ban tiến hành khảo sát định kỳ để kịp thời hỗ trợ học viên gặp khó khăn "
            "khi sử dụng phần mềm đăng ký tín chỉ trực tuyến "
        )
        partial = fragment * 2 + continuation * 10
        partial_result = check(user.post(checks, data=dict(text=partial)))
        assert len(partial_result["input_segments"]) == 1
        assert 0 < partial_result["summary"]["diem_tong_the"] < 100
        reopen(user, partial_result)
        doc = Document()
        doc.add_paragraph(fragment)
        doc.add_paragraph(tail)
        buf = io.BytesIO()
        doc.save(buf)
        reopen(user, check(user.post(checks, files={"file": ("report.docx", buf.getvalue())})))
        item = base + "/" + str(docs[0]["ma_tai_lieu"])
        check(admin.post(item + "/versions", json={"content": "Phiên bản mới thử đồng bộ."}))
        assert resources.get_resources()["passage_index"].fingerprint != index.fingerprint
        for active in (False, True):
            assert admin.patch(item + "/status", json={"active": active}).status_code == 204
            assert len(resources.get_resources()["reference_catalog"]) == 3 + active
        cache_path("Phiên bản mới thử đồng bộ.", H0).write_bytes(b"invalid")
        pending = admin.get("/api/admin/embeddings/pending").json()
        assert len(pending) == 1
        response = admin.post("/api/admin/embeddings/sync", json={"segment_ids": [pending[0]["ma_doan"]]})
        assert response.status_code == 200 and not admin.get("/api/admin/embeddings/pending").json()
        files = [("files", ("batch.txt", "Nội dung từ lô bổ sung.".encode()))]
        assert admin.post("/api/admin/reference-import/commit", files=files).status_code == 200
        assert len(resources.get_resources()["reference_catalog"]) == 5
        reopen(user, result)
        admin.close()
    monkeypatch.setenv("PLAGIARISM_PROFILE", "legacy")
    with TestClient(app, base_url="https://testserver") as user:
        login(user, "student")
        reopen(user, old)
        reopen(user, result)
        assert len(user.get(checks).json()) == 7
        new = check(user.post(checks, data=dict(text=sample)))
        assert new["config"]["ten_mo_hinh_ngu_nghia"] == G.model
        assert len(user.get(checks).json()) == 8
