<h1 align="center">AI Text Similarity</h1>

<p align="center"><strong>Đối chiếu văn bản tiếng Việt theo từ vựng và ngữ nghĩa</strong></p>

<p align="center">
  <img alt="React 19" src="https://img.shields.io/badge/React-19-202e40?logo=react">
  <img alt="FastAPI" src="https://img.shields.io/badge/FastAPI-00796B?logo=fastapi&amp;logoColor=white">
  <img alt="PostgreSQL 18" src="https://img.shields.io/badge/PostgreSQL-18-336791?logo=postgresql&amp;logoColor=white">
  <img alt="Multilingual E5 Small" src="https://img.shields.io/badge/E5-Multilingual_Small-805415">
  <img alt="Docker Compose" src="https://img.shields.io/badge/Docker-Compose-1769aa?logo=docker&amp;logoColor=white">
</p>

<p align="center">
  <a href="#start">Chạy nhanh</a> ·
  <a href="#tour">Giao diện</a> ·
  <a href="#scoring">Cách tính điểm</a> ·
  <a href="#evaluation">Thực nghiệm</a> ·
  <a href="#architecture">Kiến trúc</a> ·
  <a href="#setup">Cài đặt</a> ·
  <a href="#qa">Kiểm thử</a> ·
  <a href="#fix">Xử lý lỗi</a>
</p>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/reader-dark.png">
    <img src="docs/images/reader-light.png" alt="Trình đọc đối chiếu câu về địa chỉ IP với nguồn và hiển thị điểm TF-IDF, E5 và điểm kết hợp" width="100%">
  </picture>
</p>

**Chọn một câu được đánh dấu để xem nguồn.** Trình đọc đặt câu đó cạnh đoạn tham chiếu và hiển thị điểm theo từng phương pháp. Bạn có thể chuyển giữa bản gốc và bản chuẩn hóa, so sánh các nguồn rồi tải báo cáo.

Ứng dụng chỉ tìm trong kho tài liệu nội bộ. Phần được đánh dấu giúp người đọc kiểm tra ngữ cảnh và trích dẫn. Hệ thống không tìm kiếm trên toàn Internet hoặc tự kết luận hành vi đạo văn.

<a name="start"></a>

## Chạy nhanh với Docker

Cần Git, Docker Compose v2 và kết nối mạng trong lần chạy đầu. Trên Windows, chọn Linux containers trong Docker Desktop. Nếu đã có mã nguồn, mở thư mục chứa `compose.yaml` và bỏ qua hai dòng đầu. Dùng nhánh hoặc bản phát hành đã có các tệp cài đặt tương ứng.

```sh
git clone https://github.com/VanPhongdev/datn-ai-text-similarity.git AI-text-similarity
cd AI-text-similarity
docker compose config --quiet
docker compose up -d --build
docker compose logs -f init
docker compose ps -a
```

Lần đầu, dịch vụ `init` tải E5-Small và lập chỉ mục cho **740 tài liệu**. Quá trình này có thể mất hàng chục phút trên CPU. Khi `init` kết thúc với mã 0, nhấn Ctrl+C nếu vẫn đang theo dõi log. Đợi `backend` và `frontend` chuyển sang trạng thái `healthy` trong kết quả `docker compose ps -a`.

1. Mở [ứng dụng trên máy cục bộ](http://127.0.0.1:8080) và đăng ký tài khoản người dùng.
2. Chọn **Kiểm tra mới**, dán văn bản hoặc tải tệp TXT/DOCX tối đa 10 MiB.
   Nên dùng TXT UTF-8. Với DOCX, kiểm tra bản xem trước vì các bảng được đọc sau phần văn bản, số thứ tự tự động và bố cục có thể mất. Đầu trang, chân trang, chú thích cuối trang hoặc cuối tài liệu, hộp chữ, công thức và chữ trong ảnh không được trích xuất. Nội dung kiểm tra cần có chữ cái hoặc chữ số.
3. Chọn **Kiểm tra văn bản** rồi mở một câu được đánh dấu để đọc nguồn.

**Windows đã cài đặt sẵn.** Chạy `.\dev.ps1` trong PowerShell, chờ dòng `Frontend` rồi mở [giao diện phát triển](http://127.0.0.1:5173). Xem [cài đặt chi tiết](#setup) để tạo tài khoản quản trị, chạy ngoại tuyến hoặc thiết lập máy mới.

<a name="tour"></a>

## Từ văn bản đến báo cáo

| Nhập tài liệu | Phân tích kết quả |
|:---:|:---:|
| [![Xem trước nội dung tệp DOCX](docs/images/upload.png)](docs/images/upload.png) | [![Phân bố điểm, số câu và ma trận so khớp](docs/images/analysis.png)](docs/images/analysis.png) |
| Xem trước nội dung đã trích xuất trước khi gửi. | Đọc phân bố điểm và so sánh từng câu với các nguồn. |

**Người dùng** có thể lọc lịch sử, mở lại bằng chứng theo phiên bản nguồn đã lưu, xuất báo cáo HTML hoặc Markdown và tải dữ liệu CSV.

<details>
<summary><strong>Quản trị viên · Xem giao diện quản lý kho tài liệu</strong></summary>

![Kho tài liệu với 740 nguồn và trạng thái đồng bộ chỉ mục](docs/images/warehouse.png)

Quản trị viên quản lý tài khoản, thêm tài liệu riêng lẻ hoặc theo lô, tạo phiên bản, bật hoặc tắt nguồn, theo dõi đồng bộ chỉ mục và xem kết quả thực nghiệm. Ảnh minh họa dùng kho mặc định gồm 740 nguồn.

</details>

**Nguồn văn bản trong ảnh.** Mẫu minh họa ghép các đoạn đã rút gọn và chuẩn hóa từ [RAM](https://vi.wikipedia.org/wiki/RAM) và [Địa chỉ IP](https://vi.wikipedia.org/wiki/%C4%90%E1%BB%8Ba%20ch%E1%BB%89%20IP) của cộng tác viên Wikipedia tiếng Việt. Bản trích dùng [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Xem [ghi công và các thay đổi](datasets/references/metadata.csv) tại hai mã `VI15460` và `VI94178`.

<a name="scoring"></a>

## Đọc kết quả đúng cách

Trong ảnh đầu trang, cả 3 câu đều vượt ngưỡng đánh dấu nên độ phủ M2 đạt **100%**. Cặp đoạn có điểm kết hợp cao nhất đạt **85,06%**. Cả hai chỉ số đều không biểu thị xác suất đạo văn.

| Chỉ số | Câu hỏi |
|---|---|
| Điểm kết hợp H | Cửa sổ đầu vào giống một cửa sổ nguồn đến mức nào? |
| Độ phủ M2 | Bao nhiêu phần trăm ký tự hợp lệ nằm trong vùng được đánh dấu? |
| F1 | Trên tập có nhãn, hệ thống cân bằng giữa phát hiện đúng và hạn chế báo nhầm ra sao? |

<details>
<summary><strong>Chi tiết thuật toán H0 và cách chọn nguồn</strong></summary>

1. Chuẩn hóa Unicode NFC, giữ ánh xạ về văn bản gốc. Chia cửa sổ tối đa 400 token nội dung, không chồng lấn. Kiểm tra giới hạn 512 token sau khi thêm tiền tố và token đặc biệt.
2. **Từ vựng L** dùng Underthesea và TF-IDF. Từ điển và IDF được xây dựng theo phiên bản tài liệu đang hoạt động. Tính độ tương đồng cosin giữa cửa sổ đầu vào và cửa sổ nguồn.
3. **Ngữ nghĩa S** là độ tương đồng cosin giữa hai véc-tơ do [multilingual-e5-small](https://huggingface.co/intfloat/multilingual-e5-small/tree/614241f622f53c4eeff9890bdc4f31cfecc418b3) tạo ra với tiền tố `query: ` cho truy vấn và `passage: ` cho nguồn. Mỗi véc-tơ có 384 chiều sau khi lấy trung bình có xét mặt nạ chú ý và chuẩn hóa L2.
4. Tính điểm trên **cùng cặp cửa sổ** theo công thức `H = 0.25 × L + 0.75 × max(0, S)`. Với mỗi cửa sổ đầu vào, giữ đoạn có điểm cao nhất của từng phiên bản (MaxP), rồi lấy tối đa 5 phiên bản nguồn.
5. Đánh dấu cửa sổ khi điểm tốt nhất đạt ít nhất `0.7190100184219044`. M2 tính phần trăm vị trí ký tự NFC ngoài khoảng trắng thuộc hợp các vùng được đánh dấu. Một vị trí chỉ được đếm một lần.

</details>

## Dữ liệu tham chiếu

| Số nguồn | Phạm vi | Thành phần |
|---:|---|---|
| **740** | Cài đặt mặc định | Bản trích Wikipedia tiếng Việt |
| **750** | Kho vận hành gốc | 740 bản trích và 10 bài tạp chí được chuẩn bị riêng |
| **764** | Kho đánh giá A+ | 740 bản trích và 24 nguồn nghiên cứu |

Các bản trích Wikipedia trong kho mặc định được chia sẻ theo CC BY-SA 4.0. Thay đổi kho có thể làm thay đổi IDF, thứ hạng nguồn và độ phủ. Xem [mô tả dữ liệu](datasets/references/README.md) và [nguồn, giấy phép và điều kiện sử dụng](datasets/references/LICENSE.md) trước khi bổ sung tài liệu.

<a name="evaluation"></a>

## Kết quả thực nghiệm

Trên **72 truy vấn đánh giá cuối** của AI-05, hệ thống nhận ra 38/42 văn bản có sử dụng lại nội dung và phân loại đúng 26/30 văn bản độc lập. Cấu hình H0 được cố định trước khi đánh giá trên kho A+ gồm 764 nguồn. Xem [số liệu tổng hợp AI-05](frontend/src/pages/ai05.json).

| Nhiệm vụ | Chỉ số | Kết quả |
|---|---|---:|
| Phát hiện văn bản | F1 lớp dương | **90,48%** |
| Phân loại chung | Accuracy | 88,89% |
| Cảnh báo nhầm | FPR | 13,33% |
| Tìm nguồn đã biết | Hit@1 · Hit@5 | 85,71% · 100% |
| Định vị vùng sử dụng lại | F1 ký tự | 81,52% |
| Ước lượng độ phủ | Sai số tuyệt đối trung bình | 11,25 điểm phần trăm |

Hit@1 và Hit@5 được tính trên 42 truy vấn có nguồn đã biết. Một nguồn vẫn có thể xuất hiện trong năm hạng đầu dù điểm chưa đạt ngưỡng cảnh báo.

**Giới hạn.** Có 4 cảnh báo nhầm trên 30 văn bản độc lập, vượt mục tiêu FPR 10%. Nhãn tạm thời do tác giả duyệt, chưa qua kiểm duyệt độc lập. Kết quả này chỉ mô tả tập đánh giá trên và không bảo đảm độ chính xác trên văn bản mới.

<a name="architecture"></a>

## Kiến trúc hệ thống

```mermaid
flowchart TD
    UI["React 19 · Vite"] -->|"/api"| API["FastAPI · Xác thực và nghiệp vụ"]
    API --> NLP["Chuẩn hóa và chia cửa sổ"]
    NLP --> L["TF-IDF · Underthesea"]
    NLP --> S["Multilingual E5-Small"]
    L --> H["Kết hợp điểm · MaxP · M2"]
    S --> H
    S <--> Cache["Bộ nhớ đệm E5 · NPZ"]
    H --> DB[("PostgreSQL 18")]
    API <-->|Kho nguồn và lịch sử| DB
```

Chạy **một tiến trình phục vụ API cho mỗi cơ sở dữ liệu** vì phiên đăng nhập và chỉ mục đang dùng nằm trong bộ nhớ tiến trình. PostgreSQL lưu tài khoản, tài liệu, phiên bản, đoạn văn, lịch sử kiểm tra, bằng chứng đối chiếu và các véc-tơ MiniLM cũ. Bộ nhớ đệm E5 có thể dựng lại từ nội dung và phiên bản mô hình.

<details>
<summary><strong>Cấu trúc mã nguồn</strong></summary>

| Thành phần | Vai trò |
|---|---|
| backend/src/plagiarism_checker | API, dịch vụ, kho dữ liệu, NLP và đối chiếu |
| backend/tests, frontend/tests | Kiểm thử tự động và trình duyệt |
| frontend/src | Giao diện hai vai trò |
| database/schema.sql | DDL PostgreSQL 18, phải giữ CRLF |
| `scripts/`, `backend/scripts/` | Chuẩn bị E5, kiểm tra dữ liệu và tạo quản trị viên đầu tiên |
| datasets/references | [Metadata và quyền sử dụng](datasets/references/LICENSE.md) |
| datasets/text_pairs.csv, experiments/results | Tương thích thử nghiệm và lịch sử cũ, không tự kích hoạt trong H0 |
| `deploy/nginx/`, `compose.yaml`, `compose.prod.yaml` | Reverse proxy và dịch vụ Docker |

</details>

<a name="setup"></a>

## Cài đặt và vận hành

Chọn một cách chạy cho mỗi môi trường. Windows dùng PostgreSQL do bạn cấu hình, còn Docker khởi tạo cơ sở dữ liệu và tài khoản riêng trong các volume. Hai cách chạy không tự chia sẻ tài khoản, kho tài liệu hay lịch sử.

<details>
<summary><strong>Windows · Python, Node.js và PostgreSQL</strong></summary>

**Máy đã cấu hình.** Giữ nguyên `backend/.env` và cơ sở dữ liệu. Khởi động PostgreSQL, mở PowerShell ở thư mục dự án và chạy `.\dev.ps1`. Cách chạy này không cần Docker Desktop.

**Máy mới.** Cài Git, Python 3.13 x64 kèm launcher, Node.js 22 kèm npm và PostgreSQL 18. Thêm Node.js vào PATH. Dùng pgAdmin hoặc psql tạo cơ sở dữ liệu UTF-8 với tài khoản ứng dụng làm chủ sở hữu. Mở PowerShell ở thư mục dự án.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r backend/requirements.txt
npm ci --prefix frontend
if (!(Test-Path backend/.env)) { Copy-Item backend/.env.example backend/.env }
```

Mở `backend/.env` và đối chiếu với [mẫu cấu hình backend](backend/.env.example).

| Biến | Giá trị cần chuẩn bị |
|---|---|
| `PLAGIARISM_POSTGRES_DSN`, `PGPASSWORD` | Đặt máy chủ, cổng, tên cơ sở dữ liệu và tài khoản ứng dụng trong DSN. Đặt mật khẩu riêng ở `PGPASSWORD`. |
| `PLAGIARISM_SECRET_KEY` | Khóa ngẫu nhiên riêng, tối thiểu 32 byte. Có thể tạo bằng trình quản lý mật khẩu. |
| `PLAGIARISM_PROFILE` | Giữ `h0` để dùng E5. |
| `PLAGIARISM_COOKIE_SECURE`, `PLAGIARISM_CORS_ORIGINS` | Chỉ dùng `false` cho cookie Secure khi chạy HTTP cục bộ. Mẫu CORS cho phép `localhost` và `127.0.0.1` ở cổng 5173. |
| `PLAGIARISM_E5_PATH`, `PLAGIARISM_PROFILE_CACHE` | Tùy chọn thư mục model và cache. Tài khoản chạy ứng dụng cần quyền đọc model và ghi cache. |

Không chia sẻ tệp `.env`. Frontend dùng proxy mặc định nên có thể bỏ qua `frontend/.env`. Nếu tùy chỉnh, xem [mẫu cấu hình frontend](frontend/.env.example). Chỉ đặt thông tin công khai trong các biến `VITE_*`.

**Chuẩn bị model và dữ liệu.** Mặc định, script lưu E5 theo revision trong `%LOCALAPPDATA%\AI-text-similarity\models`. Đối chiếu các thư viện với [bản đã kiểm tra trên Linux](backend/requirements-linux.txt). Không cài wheel Linux trên Windows.

```powershell
python scripts/download_model.py
python scripts/import_references.py --verify-files
```

Nếu đã có snapshot, thay lệnh tải bằng `python scripts/download_model.py --source ".\snapshot-e5" --offline` với đường dẫn thực tế. Khi đã xác minh đủ tệp, có thể đặt `$env:HF_HUB_OFFLINE = '1'`. Nếu tệp hỏng, khôi phục đúng E5 theo revision đã khóa, không chuyển sang MiniLM.

**Khởi tạo lần đầu trên cơ sở dữ liệu trống.** Kiểm tra lại DB đích trước khi chạy.

```powershell
python scripts/import_references.py --init-empty
python backend/scripts/bootstrap_admin.py
python scripts/import_references.py --dry-run
```

Xác nhận số nguồn dự kiến trong kết quả chạy thử. Với kho mặc định trên DB mới, sau khi nhập sẽ có **740 phiên bản hoạt động**.

```powershell
python scripts/import_references.py --apply
.\dev.ps1
```

**Mở ứng dụng.** Script chờ [API sẵn sàng](http://127.0.0.1:8000/api/health) trước khi mở Vite, sau đó kiểm tra trang chủ và proxy trên cổng 5173. Chờ dòng `Frontend: http://127.0.0.1:5173` rồi mở [giao diện](http://127.0.0.1:5173) hoặc [tài liệu API](http://127.0.0.1:8000/docs). Ctrl+C dừng cả hai dịch vụ. Nếu API khởi động lại, bạn có thể cần đăng nhập lại.

Nếu PowerShell hạn chế chạy script, chỉ sau khi đọc và tin cậy nội dung, dùng `powershell -NoProfile -ExecutionPolicy Bypass -File .\dev.ps1` cho lần chạy đó. Không đổi chính sách toàn máy. Khi cần xác minh lại chỉ mục, dừng API và chạy `python scripts/import_references.py --verify-index`.

</details>

<details>
<summary><strong>Docker · Tài khoản quản trị, volume và chế độ ngoại tuyến</strong></summary>

Cần Git và Docker Desktop ở chế độ Linux containers hoặc Docker Engine với Compose v2. Bản được kiểm tra dùng Linux amd64, Compose 2.39.2 và bộ nhớ Docker khoảng 8 GiB. Chuẩn bị mạng cho lần đầu và dư dung lượng cho image, cache build, model, dữ liệu. Dành ít nhất 15 GiB dung lượng trống cho thử nghiệm nhỏ.

Nếu cổng 8080 đang bận, đặt `$env:APP_PORT = '8180'` trong PowerShell trước khi chạy Compose và mở đúng cổng đã chọn.

Tài khoản ban đầu là `manager`. Mật khẩu riêng của từng cài đặt nằm trong volume runtime_secrets. Người sở hữu máy chỉ đọc trên terminal riêng bằng `docker compose exec backend cat /run/keys/admin`, đăng nhập rồi đổi trong hồ sơ và cập nhật email. Đây là giá trị ban đầu, không dùng để khôi phục mật khẩu đã đổi. Không dán đầu ra vào log, chat hoặc Git. Dùng chức năng đăng ký để tạo người dùng kiểm tra văn bản.

| Thao tác | Lệnh tại thư mục dự án |
|---|---|
| Dừng dịch vụ | `docker compose stop` |
| Khởi động lại | `docker compose up -d` |
| Đọc 50 dòng log gần nhất | `docker compose logs --tail 50 backend` |
| Gỡ container và mạng, giữ volume có tên | `docker compose down` |
| Khởi động khi đã có đủ image và cache | `docker compose up -d --no-build --pull never` |

Giữ nguyên tên project và các volume. Không thêm cờ xóa volume. Để chạy ngoại tuyến, đặt `HF_HUB_OFFLINE=1` trong môi trường trước khi chạy lệnh cuối. Nếu bị ngắt trong lúc nhập, chạy lại `docker compose up -d` với cùng volume trạng thái. Khi nhập thủ công, chờ `init` kết thúc và dừng frontend cùng backend. Chỉ chạy một tác vụ nhập tại một thời điểm.

</details>

<details>
<summary><strong>Tùy chọn · Bổ sung 10 bài tạp chí</strong></summary>

Đọc [điều kiện sử dụng](datasets/references/LICENSE.md). Nếu có quyền, dùng môi trường Python riêng có pdfplumber==0.11.9 và chạy `python scripts/fetch_journals.py --download --output .runtime/journals`. Có thể dùng `--pdf-dir <thu-muc>` thay cho --download với PDF đúng ID và hash. Khi chạy trực tiếp trên Windows, thêm `--journals .runtime/journals` vào cả hai lệnh `--dry-run` và `--apply` trước khi mở API.

Trên Linux với Docker, chạy các lệnh sau từ thư mục gốc của dự án. Bước lấy bài báo cần mạng và chỉ thực hiện khi được phép. Các tệp đầu ra nằm ngoài image.

```sh
mkdir -p .runtime/journals
docker run --rm -v "$PWD/scripts:/repo/scripts:ro" -v "$PWD/datasets/references:/repo/datasets/references:ro" -v "$PWD/.runtime/journals:/out" python:3.13-slim-bookworm sh -c 'pip install --no-cache-dir pdfplumber==0.11.9 && python -B /repo/scripts/fetch_journals.py --download --output /out'
docker compose stop frontend backend
docker compose run --rm --no-deps -v "$PWD/.runtime/journals:/journals:ro" init python scripts/container.py import --dry-run --journals /journals
docker compose run --rm --no-deps -v "$PWD/.runtime/journals:/journals:ro" init python scripts/container.py import --apply --journals /journals
docker compose up -d
```

Với đủ 10 bài tạp chí trên kho gốc, kiểm tra có 750 nguồn và 3.543 véc-tơ E5. Không tự thêm lại tài liệu đang tắt hoặc ghi đè bản của người dùng. Nếu chỉ cần kiểm tra cache, dùng `--verify-index` thay cho `--apply`. Giữ ứng dụng ngừng ghi cho tới khi thao tác kết thúc.

</details>

<details>
<summary><strong>Máy chủ Linux · Cấu hình tham khảo, sao lưu và phục hồi</strong></summary>

Chưa kiểm chứng trên VPS công khai. Mốc thử nghiệm là Docker Linux amd64 với khoảng 8 GiB RAM được cấp, init chạy mã hóa CPU. Đề xuất bắt đầu với 4 vCPU, RAM tối thiểu 8 GiB và SSD 30 GiB cho một worker, sau đó đo lại RAM đỉnh, độ trễ và tải đồng thời trên máy đích. Dự trù thêm không gian backup ngoài máy. Không dùng nhiều worker hoặc nhiều replica API cùng kho.

1. Cài Git, Docker Engine, Compose v2 và reverse proxy biên. Cấu hình DNS, TLS và firewall riêng. Chỉ cho phép truy cập web công khai qua proxy biên. Compose chỉ bind frontend trên loopback. Không công khai PostgreSQL, FastAPI hay thư mục dữ liệu.
2. Sao chép [mẫu cấu hình production](.env.production.example) ra ngoài Git. Đặt `PUBLIC_HOST` là một tên miền chữ thường không có giao thức, đường dẫn hay cổng, `SECRET_DIR` là đường dẫn tuyệt đối tới thư mục khóa riêng của quản trị viên, `APP_PORT` là cổng loopback trống. Không dùng lại tên project hoặc volume local.
3. Tạo ba tệp độc lập `app`, `signing`, `admin`, mỗi tệp một chuỗi ngẫu nhiên hex 64 ký tự. Ví dụ dưới đây chỉ dùng khi cấp mới. Khóa superuser PostgreSQL sinh riêng trong volume. Không ghi giá trị trực tiếp vào Compose. Sao lưu các khóa bằng kho bí mật mã hóa. Không tự tạo lại nếu đã có DB.

```sh
umask 077
mkdir -m 700 /etc/text-similarity-keys
for name in app signing admin; do
  (set -C; openssl rand -hex 32 > "/etc/text-similarity-keys/$name") || exit 1
done
```

Đặt `SECRET_DIR` trùng thư mục trên. Ví dụ dưới đây dùng tệp môi trường `/etc/text-similarity.env`. Dùng cùng bộ tệp, tên project và biến trong mọi lệnh quản trị của một môi trường. Khi thử phục hồi, chỉ định tệp môi trường riêng qua `SIMILARITY_ENV_FILE`.

```sh
prod() {
  docker compose -p "${SIMILARITY_PROJECT:-text-similarity-production}" \
    --env-file "${SIMILARITY_ENV_FILE:-/etc/text-similarity.env}" \
    -f compose.yaml -f compose.prod.yaml "$@"
}
prod config -q
prod up -d --build
prod ps -a
prod logs --tail 50 init backend frontend
```

**Proxy TLS.** Tại proxy ngoài Compose, chuyển tiếp tới http://127.0.0.1:8080 hoặc APP_PORT đã chọn, giữ Host gốc, ghi đè các header forwarded từ client, đặt thời gian chờ ít nhất 600 giây và giới hạn request 26 MiB. Buộc HTTPS trên tên miền đã khai báo. Cookie Secure, HttpOnly và SameSite=Lax. Không lưu cache cho `/api/`. Không công khai dịch vụ khi chưa thử HTTPS và một lượt đăng nhập bằng trình duyệt sạch. Thay mật khẩu admin ngay lần đầu và xác minh phân quyền.

**Kiểm tra sau khi cấu hình.** Kiểm tra `/api/health` qua HTTPS, đăng ký, đăng nhập, tải TXT và DOCX, nguồn, lịch sử, báo cáo và log. Xác nhận origin lạ bị từ chối, restart host và kiểm tra volume. Xác minh riêng backup và restore tại môi trường staging trước dữ liệu thật.

### Sao lưu, phục hồi và quay lại bản cũ

- Ngừng ghi bằng `prod stop frontend backend`, bảo đảm init không còn nhập. Tạo bản sao lưu bằng `prod exec -T db pg_dump -U postgres -Fc similarity > "$BACKUP_FILE"` sau khi chọn đường dẫn mới an toàn ngoài Git và đặt quyền 0600. Kiểm tra bằng `prod exec -T db pg_restore -l < "$BACKUP_FILE"`. Lưu mã phát hành, cấu hình, volume khóa, model, cache và trạng thái cùng thời điểm. Dùng snapshot nhất quán sau khi dừng PostgreSQL nếu sao lưu vật lý. Không đóng gói dữ liệu cá nhân cùng mã nguồn.
- Phục hồi thử trong một project khác, volume trống, thay APP_PORT và giữ bí mật phù hợp. Trong một shell riêng, đặt `export SIMILARITY_PROJECT=text-similarity-restore` và `export SIMILARITY_ENV_FILE=/etc/text-similarity-restore.env`. Khai báo lại hàm `prod` ở trên và kiểm tra đường dẫn khóa, tên project, cổng và cấu hình bằng `prod config -q` trước khi chạy `prod up -d db` để khởi động `keys` và `db`. Chờ DB healthy và xác nhận đúng đích rỗng. Chạy `prod exec -T db pg_restore -U postgres -d similarity --no-owner --role=similarity --exit-on-error --single-transaction < "$BACKUP_FILE"`. Không dùng cờ xóa đối tượng. Khởi động phần còn lại, so schema, số hàng, hash nội dung, tài khoản, phiên bản, lịch sử và thử xuất báo cáo trên bản sao. Không dùng bản restore chưa kiểm tra thay cho DB thật.
- Cập nhật bằng checkout mới của bản phát hành đã duyệt. Sao lưu trước, giữ tên project và volume, dừng ứng dụng, chạy config -q, build và up -d. Nếu không sẵn sàng, ngừng bản mới và khởi động lại checkout hoặc image cũ đã giữ. Nếu dữ liệu đã thay đổi, phục hồi sang project khác và chuyển proxy sau đối soát. Không xóa DB hoặc volume cũ.
- Khi reboot, DB và web có chính sách restart. Kiểm tra backend sau khi DB sẵn sàng. Nếu init trước đó chưa xong, chạy lại up với cùng bộ cấu hình. Phiên trình duyệt lưu trong RAM sẽ hết hiệu lực.

</details>

<a name="fix"></a>

## Xử lý lỗi thường gặp

| Hiện tượng | Kiểm tra và cách xử lý |
|---|---|
| Vite báo `ECONNREFUSED` tại `/api/me` | Kiểm tra `http://127.0.0.1:8000/api/health` và log API. Nếu API đang nạp lại, chờ trạng thái `ok` rồi tải lại trang. Kiểm tra `API_PROXY_TARGET` nếu lỗi còn tiếp diễn. |
| Cổng bận | Đặt APP_PORT khác cho Docker. Với native, giải phóng 5173 và 8000 sau khi xác định đúng tiến trình. |
| Tải E5 thất bại | Kiểm tra kết nối Hugging Face, chứng chỉ, dung lượng và quyền volume. Bỏ chế độ offline khi cần tải. Chạy lại init với cùng volume, không hạ revision. |
| Không kết nối DB | Kiểm tra service PostgreSQL, role, tên DB và port. Với Docker xem health và volume khóa. Không in cấu hình bí mật. |
| Schema sai | Dừng và đối chiếu đúng bản schema.sql, CRLF, PostgreSQL 18, extension và quyền đọc metadata. Không tự sửa DDL hay khởi tạo lại DB đã sử dụng. |
| Cache hỏng, thiếu vector | Kiểm tra model và quyền ghi. Dừng API, chạy --verify-index, hoặc dùng tab Đồng bộ embedding khi API sẵn sàng. Cache khác signature được dựng lại, giữ bản cũ để đối chiếu. |
| Permission denied | Kiểm tra Docker Desktop có quyền đọc checkout, Linux đọc được role.sh và container UID 10001 có quyền ghi model, embedding và state. Không cấp quyền ghi toàn hệ thống. |
| Lặp đăng nhập | Dùng nhất quán một hostname, HTTPS khi production, origin đúng Host. Sau restart hãy đăng nhập lại. |
| Mất Internet | Nếu máy đã chuẩn bị đầy đủ, dùng --no-build --pull never và HF_HUB_OFFLINE=1. Nếu thiếu model thì cần snapshot đã kiểm hash hoặc khôi phục kết nối. |

<a name="qa"></a>

## Kiểm thử trên PostgreSQL riêng

Mở cửa sổ PowerShell riêng tại thư mục gốc, kích hoạt `.venv` và chạy `npm ci --prefix frontend` nếu chưa cài thư viện frontend. Đặt `PLAGIARISM_TEST_POSTGRES_DSN` trong **môi trường của tiến trình** trỏ tới DB bảo trì trên cụm thử nghiệm, với role có quyền `CREATEDB`. E2E đọc biến này trực tiếp. Dùng khóa ký, mật khẩu PostgreSQL và thư mục cache riêng cho QA. Không trỏ biến kết nối của QA vào DB vận hành.

Chuẩn bị snapshot E5 bằng bước cài đặt ở trên. Nếu lưu nơi khác, sửa đường dẫn trong ví dụ. Bộ đối chứng tải MiniLM theo revision trong [semantic_matching.py](backend/src/plagiarism_checker/matching/semantic_matching.py) khi chưa có cache và được phép truy cập mạng. Khi chạy offline, cần có sẵn cả hai model. Bộ E2E đặt chế độ ngoại tuyến cho backend, vì vậy hãy chuẩn bị MiniLM trước khi chạy E2E.

```powershell
python -m pip install -r requirements.txt
$env:PLAGIARISM_PROFILE = 'legacy'
$env:PLAGIARISM_E5_PATH = Join-Path $env:LOCALAPPDATA 'AI-text-similarity/models/614241f622f53c4eeff9890bdc4f31cfecc418b3'
python -m pytest --collect-only -q
python -m pytest backend/tests -ra
npm run build --prefix frontend
python frontend/tests/e2e.py
docker compose config --quiet
```

- `requirements.txt` bổ sung pytest, Playwright và httpx2 cho môi trường phát triển. E2E mặc định dùng Microsoft Edge, cần cổng 55173 và 58000 trống. Nếu pytest báo lỗi đã biết, vẫn chạy lệnh E2E riêng để kiểm tra giao diện.
- `backend/tests/test_h0.py` kiểm tra M2, chỉ mục và đọc lại lịch sử giữa hai cấu hình. Test tích hợp tự chuyển profile theo kịch bản. Thiếu DSN hoặc biến đường dẫn E5 có thể khiến pytest bỏ qua các ca tương ứng. Xem lý do bằng `-ra`.
- `backend/tests/test_legacy_hybrid.py` giữ đối chứng MiniLM, trọng số 50/50 và ngưỡng 0,5. Ca `test_real_pair[same_topic]` còn báo dương tính giả. Chạy riêng bằng `python -m pytest "backend/tests/test_legacy_hybrid.py::test_real_pair[same_topic]" -v`.
- Các ca đọc TXT và DOCX nằm ở `test_file_parser.py`, vị trí câu ở `test_preprocessing.py`. `frontend/tests/e2e.py` điều phối cả các luồng trong ba module `*_workspace.py`. Các biểu đồ ViePAWS ở chế độ cũ tách biệt với AI-05.
- `python experiments/scripts/check_dataset.py` chỉ đọc bộ 100 cặp. Các script tính điểm trong cùng thư mục có thể ghi đè CSV lịch sử, không dùng chúng để kiểm tra cài đặt.

Đóng cửa sổ QA trước khi chạy lại `dev.ps1` với cấu hình H0.

**Kết quả trên Windows với PostgreSQL riêng**

| Bộ kiểm thử | Kết quả | Ghi chú |
|---|---:|---|
| Backend (pytest) | **114/115** | Cả 7 ca H0 đều đạt. Không bỏ qua ca nào. Ba ca HTTP 503 dùng lỗi mô phỏng. |
| E2E (`frontend/tests/e2e.py`) | **10/10** | Chạy trên Microsoft Edge với cấu hình legacy. |
| Trang đánh giá H0 (`study_flow` trong `frontend/tests/h0_workspace.py`) | **1/1** | Chạy riêng với tài khoản quản trị, đối chiếu biểu đồ với số liệu đã công bố. |

Ca duy nhất chưa đạt là `test_legacy_hybrid.py::test_real_pair[same_topic]`. Với MiniLM và trọng số 50/50, cặp câu cùng chủ đề đạt 0,5889, vượt ngưỡng 0,5 và gây cảnh báo nhầm. Kết quả này trùng với bản đối chứng `6f173b1`.

Trong lần kiểm thử này, Windows dành riêng cổng `55173`, nên Vite Preview dùng cổng `35429` tạm thời. Cổng mặc định trong mã vẫn là `55173`. Bộ kiểm thử hồi quy không chạy lại Final Evaluation của AI-05.

---

**Đồ án tốt nghiệp · Công nghệ thông tin**<br>
Xây dựng hệ thống dựa trên AI phục vụ đánh giá mức độ trùng lặp trên văn bản

**Sinh viên** Nguyễn Văn Phong · **Giảng viên hướng dẫn** PGS. TS. Võ Trung Hùng<br>
Khoa Công nghệ số · Trường Đại học Sư phạm Kỹ thuật · Đại học Đà Nẵng

[Mã nguồn dự án](https://github.com/VanPhongdev/datn-ai-text-similarity) · Xem lịch sử đóng góp bằng `git shortlog -sn HEAD`.
