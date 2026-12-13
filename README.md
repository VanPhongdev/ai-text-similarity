# Xây dựng hệ thống dựa trên AI phục vụ đánh giá mức độ trùng lặp trên văn bản

Ứng dụng đối chiếu văn bản tiếng Việt với kho nội bộ. Người dùng nhập nội dung hoặc mở TXT/DOCX, xem vùng được đánh dấu, so sánh câu với nguồn, xem lại lịch sử và tải Markdown, HTML hoặc CSV. Quản trị viên quản lý tài khoản, nguồn, phiên bản, nhập lô, theo dõi chỉ mục và xem kết quả đánh giá.

Điểm cho biết phần nội dung cần xem xét. Người đọc cần kiểm tra ngữ cảnh và trích dẫn trước khi đưa ra nhận định học thuật. Hệ thống không tự kết luận đạo văn, không tìm kiếm toàn Internet.

## Kiến trúc và phương pháp

React 19 và Vite kết nối FastAPI qua `/api`. PostgreSQL 18 lưu tài khoản, tài liệu, phiên bản, đoạn, lượt và bằng chứng. Chạy **một worker** cho mỗi DB vì phiên trình duyệt và snapshot chỉ mục tồn tại trong tiến trình. Khi khởi động lại API có thể cần đăng nhập lại. Vector MiniLM lịch sử vẫn ở DB. H0 lưu dẫn xuất E5 ở cache riêng, có thể dựng lại từ nội dung và phiên bản mô hình.

H0 dùng [multilingual-e5-small](https://huggingface.co/intfloat/multilingual-e5-small/tree/614241f622f53c4eeff9890bdc4f31cfecc418b3), 384 chiều, giới hạn 512 token, cửa sổ nội dung tối đa 400 token không chồng lấn. Underthesea và TF-IDF theo phiên bản cung cấp điểm từ vựng L. Điểm S là cosine E5 với tiền tố theo vai trò. H = 0,25L + 0,75max(0,S). Chọn đoạn tốt nhất từng phiên bản trước top 5. Ngưỡng H là 0.7190100184219044. M2 tính phần trăm ký tự NFC ngoài khoảng trắng nằm trong hợp các vùng được đánh dấu.

Trong thí nghiệm có kiểm soát AI-05 trên 72 văn bản và 764 nguồn, F1 đạt 90,48%, FPR 13,33% vượt mục tiêu 10%. Nhãn tạm thời do tác giả chấp thuận, chưa kiểm duyệt độc lập. Đây không phải cam kết độ chính xác trên dữ liệu mới.

| Thành phần | Vai trò |
|---|---|
| backend/src/plagiarism_checker | API, dịch vụ, kho dữ liệu, NLP và đối chiếu |
| backend/tests, frontend/tests | Kiểm thử tự động và trình duyệt |
| frontend/src | Giao diện hai vai trò |
| database/schema.sql | DDL PostgreSQL 18, phải giữ CRLF |
| scripts | Chuẩn bị E5, kiểm tra dữ liệu và bootstrap |
| datasets/references | [Metadata và quyền sử dụng](datasets/references/LICENSE.md) |
| datasets/text_pairs.csv, experiments/results | Tương thích thử nghiệm và lịch sử cũ, không tự kích hoạt trong H0 |
| deploy/nginx, compose*.yaml | Reverse proxy và dịch vụ Docker |

Gói mặc định có **740** bản trích Wikipedia tiếng Việt theo giấy phép chia sẻ tương tự. Có thể dựng thêm 10 bài tạp chí để đạt 750 nguồn của kho vận hành gốc. Kho khác nhau có thể làm thay đổi IDF, thứ hạng và độ phủ. Xem [mô tả bản phát hành dữ liệu](datasets/references/README.md).

## A. Phát triển native trên Windows

Dùng Git, Python 3.13 x64, Node.js 22, npm và PostgreSQL 18. Cài Python kèm launcher, thêm Node.js vào PATH. Khởi động dịch vụ PostgreSQL. Dùng pgAdmin hoặc psql tạo database UTF-8 riêng, chủ sở hữu là role dành cho ứng dụng. Nếu đã có môi trường hoạt động, giữ nguyên .env và DB, chỉ chạy `.\dev.ps1`. Không cần Docker Desktop.

Máy mới, mở PowerShell ở thư mục dự án.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r backend/requirements.txt
npm ci --prefix frontend
if (!(Test-Path backend/.env)) { Copy-Item backend/.env.example backend/.env }
```

Điền thông tin kết nối của role vào PLAGIARISM_POSTGRES_DSN và PGPASSWORD trong backend/.env. Dùng khóa riêng ngẫu nhiên ít nhất 32 byte cho PLAGIARISM_SECRET_KEY. Có thể tạo bằng trình quản lý mật khẩu. Giữ PLAGIARISM_PROFILE=h0 và cookie không Secure chỉ cho HTTP trên loopback. CORS local cho cả localhost và 127.0.0.1 cổng 5173. Không chia sẻ .env. Script dùng snapshot trong LOCALAPPDATA/AI-text-similarity/models theo revision. Có thể đặt PLAGIARISM_E5_PATH và PLAGIARISM_PROFILE_CACHE là thư mục riêng có quyền phù hợp. E5 cần đúng phiên bản của các thư viện xử lý, xem backend/requirements-linux.txt để đối chiếu bản đã kiểm tra trên Linux. Không cài wheel Linux lên Windows.

```powershell
python scripts/download_model.py
python scripts/import_references.py --verify-files
# Chỉ cho DB trống vừa tạo
python scripts/import_references.py --init-empty
python backend/scripts/bootstrap_admin.py
python scripts/import_references.py --dry-run
python scripts/import_references.py --apply
.\dev.ps1
```

Mở http://127.0.0.1:5173. API và OpenAPI native ở cổng 8000. Ctrl+C dừng hai dịch vụ. Nếu đã có snapshot đúng, thay bước tải bằng `python scripts/download_model.py --source <thu-muc-snapshot> --offline`. Khi đã xác minh có thể đặt `$env:HF_HUB_OFFLINE='1'`. Tệp hỏng không được thay bằng MiniLM. Chờ thông báo frontend sẵn sàng. PowerShell hạn chế script có thể chạy `powershell -NoProfile -ExecutionPolicy Bypass -File .\dev.ps1` sau khi đọc và tin cậy script. Không đổi chính sách toàn máy.

Kiểm thử với PostgreSQL thử nghiệm riêng, role có CREATEDB, PLAGIARISM_TEST_POSTGRES_DSN trỏ DB bảo trì của cụm thử. Đặt biến môi trường PLAGIARISM_PROFILE=legacy cho fixture gốc, PLAGIARISM_E5_PATH cho test H0 và chuẩn bị MiniLM của bộ cũ. Dùng `python -m pip install pytest httpx`, `python -m pytest backend/tests`, `npm run build --prefix frontend`. Ca legacy same_topic hiện có thể thất bại. Không chạy kiểm thử có ghi trên DB vận hành.

## B. Docker Compose trên máy mới

Chỉ cần Git và Docker Desktop ở chế độ Linux containers hoặc Docker Engine với Compose v2. Bản được kiểm tra dùng Linux amd64, Compose 2.39.2 và bộ nhớ Docker khoảng 8 GiB. Chuẩn bị mạng cho lần đầu và dư dung lượng cho image, cache build, model, dữ liệu. Dùng ổ đĩa còn ít nhất 15 GiB cho thử nghiệm nhỏ.

```sh
git clone https://github.com/VanPhongdev/datn-ai-text-similarity.git AI-text-similarity
cd AI-text-similarity
docker compose up --build
```

Chọn nhánh hoặc bản phát hành đã chứa compose.yaml. Chờ init báo số phiên bản và đoạn, sau đó backend và frontend đạt healthy. Lần đầu có thể kéo dài hàng chục phút trên CPU do mã hóa toàn bộ kho. Xem `docker compose logs -f init` và `docker compose ps -a`. Init thoát mã 0 là bình thường. Mở http://127.0.0.1:8080. APP_PORT có thể đặt tại shell trước khi chạy, ví dụ `$env:APP_PORT='8180'`.

Tài khoản ban đầu là `manager`. Mật khẩu riêng của từng cài đặt nằm trong volume runtime_secrets. Người sở hữu máy chỉ đọc trên terminal riêng bằng `docker compose exec backend cat /run/keys/admin`, đăng nhập rồi đổi trong hồ sơ và cập nhật email. Đây là giá trị ban đầu, không dùng để khôi phục mật khẩu đã đổi. Không dán đầu ra vào log, chat hoặc Git. Dùng chức năng đăng ký để tạo người dùng kiểm tra văn bản.

```sh
docker compose stop
docker compose up -d
docker compose logs --tail 50 backend
docker compose down
docker compose up -d --no-build --pull never
```

Giữ nguyên project name và các volume. Lệnh down thông thường không xóa named volume. Không thêm cờ xóa volume. Sau khi có đủ image và cache, đặt HF_HUB_OFFLINE=1 và dùng lệnh cuối để chạy khi mất mạng. Không build lại lúc offline. Nếu bị ngắt trong lúc nhập, chạy lại up, giữ cả volume trạng thái. Trước khi thao tác nhập thủ công, dừng frontend và backend, chờ init kết thúc. Không chạy hai job nhập đồng thời.

### Bổ sung 10 nguồn tạp chí tùy chọn

Đọc [điều kiện sử dụng](datasets/references/LICENSE.md). Nếu có quyền, dùng môi trường Python riêng có pdfplumber==0.11.9 và chạy `python scripts/fetch_journals.py --download --output .runtime/journals`. Có thể dùng `--pdf-dir <thu-muc>` thay cho --download với PDF đúng ID và hash. Native thêm `--journals .runtime/journals` vào bước --dry-run, --apply trước khi chạy API.

Trên Linux chỉ có Docker, chạy từ gốc checkout. Bước lấy bài báo cần mạng và chỉ thực hiện khi được phép. Các tệp đầu ra nằm ngoài image.

```sh
mkdir -p .runtime/journals
docker run --rm -v "$PWD/scripts:/repo/scripts:ro" -v "$PWD/datasets/references:/repo/datasets/references:ro" -v "$PWD/.runtime/journals:/out" python:3.13-slim-bookworm sh -c 'pip install --no-cache-dir pdfplumber==0.11.9 && python -B /repo/scripts/fetch_journals.py --download --output /out'
docker compose stop frontend backend
docker compose run --rm --no-deps -v "$PWD/.runtime/journals:/journals:ro" init python scripts/container.py import --dry-run --journals /journals
docker compose run --rm --no-deps -v "$PWD/.runtime/journals:/journals:ro" init python scripts/container.py import --apply --journals /journals
docker compose up -d
```

Kiểm tra 750 nguồn và 3.543 vector trên kho mới chưa sửa. Không tự thêm lại tài liệu đang tắt hoặc ghi đè bản của người dùng. Nếu chỉ cần kiểm tra cache, dùng --verify-index thay cho --apply. Giữ ứng dụng ngừng ghi cho tới khi thao tác kết thúc.

## C. Chuẩn bị VPS Linux

Chưa kiểm chứng trên VPS công khai. Mốc thử nghiệm là Docker Linux amd64 với khoảng 8 GiB RAM được cấp, init chạy mã hóa CPU. Đề xuất bắt đầu với 4 vCPU, RAM tối thiểu 8 GiB và SSD 30 GiB cho một worker, sau đó đo lại RAM đỉnh, độ trễ và tải đồng thời trên máy đích. Dự trù thêm không gian backup ngoài máy. Không dùng nhiều worker hoặc nhiều replica API cùng kho.

1. Cài Git, Docker Engine, Compose v2 và reverse proxy biên. Cấu hình DNS, TLS và firewall riêng. Chỉ cho phép truy cập web công khai qua proxy biên. Compose chỉ bind frontend trên loopback. Không công khai PostgreSQL, FastAPI hay thư mục dữ liệu.
2. Sao chép .env.production.example ra ngoài Git. Đặt PUBLIC_HOST là một tên miền chữ thường không có giao thức, đường dẫn hay cổng, SECRET_DIR là thư mục tuyệt đối riêng của quản trị viên, APP_PORT là cổng loopback trống. Không dùng lại tên project hoặc volume local.
3. Tạo ba tệp độc lập app, signing, admin, mỗi tệp một chuỗi ngẫu nhiên hex 64 ký tự. Ví dụ dưới đây chỉ dùng khi cấp mới. Khóa superuser PostgreSQL sinh riêng trong volume. Không ghi giá trị trực tiếp vào Compose. Sao lưu các khóa bằng kho bí mật mã hóa. Không tự tạo lại nếu đã có DB.

```sh
umask 077
mkdir -m 700 /etc/text-similarity-keys
for name in app signing admin; do
  (set -C; openssl rand -hex 32 > "/etc/text-similarity-keys/$name") || exit 1
done
```

Đặt SECRET_DIR trùng thư mục trên. Ví dụ dùng tệp môi trường /etc/text-similarity.env. Dùng cùng bộ file, project và biến trong mọi lệnh quản trị.

```sh
prod() { docker compose --env-file /etc/text-similarity.env -f compose.yaml -f compose.prod.yaml "$@"; }
prod config -q
prod up -d --build
prod ps -a
prod logs --tail 50 init backend frontend
```

4. Tại proxy TLS ngoài Compose, chuyển tiếp tới http://127.0.0.1:8080 hoặc APP_PORT đã chọn, giữ Host gốc, ghi đè các header forwarded từ client, đặt timeout ít nhất 600 giây và giới hạn request 26 MiB. Buộc HTTPS trên tên miền đã khai báo. Cookie Secure, HttpOnly và SameSite=Lax. Không cache /api/. Không công khai dịch vụ khi chưa thử HTTPS và một lượt đăng nhập bằng trình duyệt sạch. Thay mật khẩu admin ngay lần đầu và xác minh phân quyền.
5. Kiểm tra /api/health qua HTTPS, đăng ký, đăng nhập, tải TXT và DOCX, nguồn, lịch sử, báo cáo và log. Xác nhận origin lạ bị từ chối, restart host và kiểm tra volume. Xác minh riêng backup và restore tại môi trường staging trước dữ liệu thật.

### Sao lưu, phục hồi và quay lại bản cũ

- Ngừng ghi bằng `prod stop frontend backend`, bảo đảm init không còn nhập. Tạo dump bằng `prod exec -T db pg_dump -U postgres -Fc similarity > "$BACKUP_FILE"` sau khi chọn đường dẫn mới an toàn ngoài Git và đặt quyền 0600. Kiểm tra bằng `prod exec -T db pg_restore -l < "$BACKUP_FILE"`. Lưu mã phát hành, cấu hình, volume khóa, model, cache và trạng thái cùng thời điểm. Dùng snapshot nhất quán sau khi dừng PostgreSQL nếu sao lưu vật lý. Không đóng gói dữ liệu cá nhân cùng mã nguồn.
- Phục hồi thử trong một project khác, volume trống, thay APP_PORT và giữ bí mật phù hợp. Chỉ chạy keys và db bằng `prod up -d db`. Chờ DB healthy và xác nhận đúng đích rỗng. Chạy `prod exec -T db pg_restore -U postgres -d similarity --no-owner --role=similarity --exit-on-error --single-transaction < "$BACKUP_FILE"`. Không dùng cờ xóa đối tượng. Khởi động phần còn lại, so schema, số hàng, hash nội dung, tài khoản, phiên bản, lịch sử và thử xuất báo cáo trên bản sao. Không dùng bản restore chưa kiểm tra thay cho DB thật.
- Cập nhật bằng checkout mới của bản phát hành đã duyệt. Sao lưu trước, giữ tên project và volume, dừng ứng dụng, chạy config -q, build và up -d. Nếu không sẵn sàng, ngừng bản mới và khởi động lại checkout hoặc image cũ đã giữ. Nếu dữ liệu đã thay đổi, phục hồi sang project khác và chuyển proxy sau đối soát. Không xóa DB hoặc volume cũ.
- Khi reboot, DB và web có chính sách restart. Kiểm tra backend sau khi DB sẵn sàng. Nếu init trước đó chưa xong, chạy lại up với cùng bộ cấu hình. Phiên trình duyệt lưu trong RAM sẽ hết hiệu lực.

### Chẩn đoán

| Hiện tượng | Kiểm tra và cách xử lý |
|---|---|
| Cổng bận | Đặt APP_PORT khác cho Docker. Với native, giải phóng 5173 và 8000 sau khi xác định đúng tiến trình. |
| Tải E5 thất bại | Kiểm tra kết nối Hugging Face, chứng chỉ, dung lượng và quyền volume. Bỏ chế độ offline khi cần tải. Chạy lại init với cùng volume, không hạ revision. |
| Không kết nối DB | Kiểm tra service PostgreSQL, role, tên DB và port. Với Docker xem health và volume khóa. Không in cấu hình bí mật. |
| Schema sai | Dừng và đối chiếu đúng bản schema.sql, CRLF, PostgreSQL 18, extension và quyền đọc metadata. Không tự sửa DDL hay khởi tạo lại DB đã sử dụng. |
| Cache hỏng, thiếu vector | Kiểm tra model và quyền ghi. Dừng API, chạy --verify-index, hoặc dùng tab Đồng bộ embedding khi API sẵn sàng. Cache khác signature được dựng lại, giữ bản cũ để đối chiếu. |
| Permission denied | Kiểm tra Docker Desktop có quyền đọc checkout, Linux đọc được role.sh và container UID 10001 có quyền ghi model, embedding và state. Không cấp quyền ghi toàn hệ thống. |
| Lặp đăng nhập | Dùng nhất quán một hostname, HTTPS khi production, origin đúng Host. Sau restart hãy đăng nhập lại. |
| Mất Internet | Nếu máy đã chuẩn bị đầy đủ, dùng --no-build --pull never và HF_HUB_OFFLINE=1. Nếu thiếu model thì cần snapshot đã kiểm hash hoặc khôi phục kết nối. |
