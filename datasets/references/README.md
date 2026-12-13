# Kho tham chiếu operational-v1

Mỗi document_id ánh xạ tới đúng một tên tệp TXT. manifest.json khóa SHA-256 của metadata.csv và nội dung đã xử lý. original_sha256 đối chiếu nguồn, normalized_sha256 đối chiếu **byte TXT**, db_normalized_sha256 đối chiếu sau chuẩn hóa đầu vào của ứng dụng. Giữ UTF-8 NFC, LF và trạng thái xuống dòng cuối tệp. Cột chunks là số cửa sổ E5 kỳ vọng của H0.

- included — 740 bài Wikipedia, 3.347 cửa sổ. Dùng tự động khi tạo kho Docker trống.
- optional — 10 bài tạp chí, 196 cửa sổ. Chỉ có metadata. Xem [điều kiện sử dụng](LICENSE.md) và hướng dẫn riêng trong [README](../../README.md). Nếu máy chủ trả tệp khác bản đã khóa, dừng và cung cấp PDF hợp lệ cùng SHA-256.
- Kho đầy đủ có 750 nguồn, 3.543 cửa sổ. Không kèm dữ liệu NC, dữ liệu tổng hợp, truy vấn hiệu chỉnh hay Final.

Tại gốc dự án, chạy `python scripts/import_references.py --verify-files`. Không chỉnh sửa TXT hoặc ghi đè phiên bản đang dùng để làm khớp kiểm tra. Thư mục này không phải thư mục static của web.
