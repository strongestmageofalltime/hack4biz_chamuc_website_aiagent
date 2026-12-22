# CapitalFlow AI

Công cụ giúp chuyên viên quan hệ khách hàng (RM) tư vấn vốn lưu động cho doanh nghiệp vừa và nhỏ. Hack4Biz Vòng 2, Chủ đề 1.

RM nhập dòng tiền của khách, hệ thống dự báo 26 tuần, tính số tiền thiếu, so sánh các cách bù thiếu (có cả cách không cần vay), thử tình huống tiền về trễ rồi soạn bản tư vấn. Một người khác duyệt trước khi khách hàng đọc được. Đây là công cụ tư vấn, không phê duyệt khoản vay.

## Mở web

### Lần đầu, trên máy mới (Windows)

1. Cài Python 3.14 từ https://www.python.org/downloads/windows/ và đánh dấu ô "Add python.exe to PATH".
2. Tải mã về: trên GitHub bấm **Code**, chọn **Download ZIP**, rồi giải nén. Không chạy thẳng trong file ZIP.
3. Bấm đúp `MO_WEB.bat`. Nếu Windows hỏi có chạy không, chọn chạy. File này tự cài thư viện (cần mạng, mất vài phút), tạo cơ sở dữ liệu và nạp dataset.
4. Cửa sổ hỏi tên đăng nhập, họ tên và mật khẩu quản trị: bạn tự đặt. Gõ mật khẩu sẽ không hiện chữ.
5. Trình duyệt tự mở trang đăng nhập.

Tài khoản và dữ liệu nằm riêng trên từng máy, trong thư mục `var/`. Mỗi thành viên tạo tài khoản của mình; dữ liệu không đồng bộ giữa các máy.

### Các lần sau

Bấm đúp `MO_WEB.bat`. Web chạy ngầm nên đóng cửa sổ đen cũng không sao. Muốn tắt web thì bấm đúp `TAT_WEB.bat`; khởi động lại máy thì bấm `MO_WEB.bat` lần nữa. Nếu cổng 8000 bận, web tự dùng cổng kế tiếp và hiện địa chỉ trong cửa sổ. Nếu web tự tắt, xem `var/log/web.log`.

### Dataset của ban tổ chức

Nằm ở `H4B S1_Round 2_Topic 1_dataset/ai-working-capital-financing/`, gồm `data/`, `docs/`, `samples/`, `practice_set/`. Ứng dụng chỉ đọc, không sửa. Danh sách 27 file kèm mã băm ở [docs/06-testing/dataset-sha256.txt](docs/06-testing/dataset-sha256.txt); kiểm tra bằng `python scripts\verify_dataset.py`.

Hai file `data/working_capital.sqlite` và `data/bank_transactions.csv` quá lớn để tải lên bằng trang web GitHub nên có thể vắng mặt. Ứng dụng và kiểm thử không dùng hai file này. Nếu thiếu cả dataset, chép thư mục trên từ gói của ban tổ chức vào thư mục gốc dự án.

### Dùng lệnh thay cho file .bat

```powershell
python -m venv .venv
```
```powershell
.venv\Scripts\python -m pip install -r requirements-dev.txt
```
```powershell
.venv\Scripts\python manage.py start
```

Các lệnh lẻ (`migrate`, `create-admin`, `import-dataset`, `run`, `stop`) xem bằng `python manage.py --help`. Không cần Node, Docker hay máy chủ cơ sở dữ liệu.

## Luồng sử dụng

1. Quản trị: cấp một tài khoản RM, một người duyệt và một SME, rồi phân công hồ sơ (ví dụ SME1091) cho cả ba.
2. RM: ghi nhận văn bản đồng ý, bấm "Đánh giá nhu cầu vốn", xem Dự báo, Phương án, Tiền về trễ, soạn và trình bản tư vấn.
3. Người duyệt: duyệt, yêu cầu sửa hoặc từ chối kèm lý do.
4. RM: công bố. SME đăng nhập và đọc.

Khách hàng không có trong dataset: RM tạo hồ sơ, tải file Excel mẫu, điền lịch thu chi rồi nhập lại.

## Bật trợ lý AI

Chép `.env.example` thành `.env`, điền `AI_API_KEY`, kiểm tra `AI_BASE_URL` đúng khu vực của khóa và `AI_MODEL`, rồi khởi động lại. Dịch vụ có thể tính phí theo tài khoản của bạn. Mặc định trỏ tới Qwen (`qwen-plus`) qua giao diện tương thích OpenAI.

Khi chưa có khóa, trang Trợ lý AI ghi rõ "chưa kết nối"; mọi phần khác vẫn chạy vì phép tính không dùng AI.

## Testing

Máy cài bằng `MO_WEB.bat` cần thêm thư viện kiểm thử: `.venv\Scripts\python -m pip install -r requirements-dev.txt`.

```powershell
.venv\Scripts\python scripts\run_tests.py
```
```powershell
.venv\Scripts\python -B scripts\check_practice.py
```
```powershell
.venv\Scripts\python -B scripts\verify_dataset.py
```

Lần lượt là: toàn bộ kiểm thử, đối chiếu bộ luyện tập của ban tổ chức, và so mã băm để chắc dataset không bị đổi. Kết quả mới nhất ở [docs/06-testing/TESTING.md](docs/06-testing/TESTING.md).

Bốn tình huống dưới đây là kết quả thật của bộ tính, dùng lãi suất trần trong danh mục khi chưa có báo giá.

### SME1091: vay được, phụ thuộc một hóa đơn

- **Đầu vào:** chỉ tư vấn sản phẩm VPBank; số liệu chốt 03/12/2026.
- **Đầu ra:** nên vay, kèm điều kiện. Số dư âm từ tuần 3, thiếu 3.157.704.000 đồng, cần 4.035.000.000 đồng gồm tiền dự phòng. Đứng đầu là bao thanh toán P-VPB-FACT, nhận 17/12/2026, trả 11/02/2027, lãi và phí 112.095.616 đồng. Nếu RM nhập báo giá 13,7%/năm và phí 0,4% thì còn 100.952.384 đồng.
- **Tiền về trễ:** trễ 7 ngày thì tuần 11 âm 2.134.728.384 đồng; trễ 30 ngày thì âm sâu nhất 2.232.245.384 đồng ở tuần 13.
- **Vì sao:** hóa đơn AR-SME1091-0061 (5.519.000.000 đồng) đủ trả nợ, hai phương án VPBank xếp sau chỉ được tối đa 500 triệu đồng. Hệ thống cũng nhắc hỏi khách mua trả sớm trước khi vay vì cách này rẻ hơn so với mức lãi trần.

### SME0009: so sánh toàn thị trường

- **Đầu vào:** tư vấn toàn thị trường; số liệu chốt 03/12/2026.
- **Đầu ra:** nên vay, kèm điều kiện. Chạm đáy tuần 4, thiếu 4.959.512.000 đồng, cần 5.306.000.000 đồng. Đứng đầu là P-MB-WC của MB, chi phí 287.759.644 đồng. Phương án VPBank gần nhất là P-VPB-REV, đắt hơn 37.868.849 đồng; bằng giá nếu lãi còn 12,92%/năm.
- **Vì sao:** cả hai đều đủ tiền và kịp ngày nên chi phí quyết định thứ tự. Khoản thu để trả nợ ở tuần 21 chỉ thấy trong dự báo, chưa có hóa đơn, nên thành điều kiện RM phải xác minh.

### SME0007: không nên vay

- **Đầu vào:** tư vấn toàn thị trường; EBITDA 12 tháng âm 2.772.152.000 đồng.
- **Đầu ra:** không nên vay. Số dư âm từ tuần 4 và không phục hồi; tới tuần 26 thiếu 3.076.525.000 đồng.
- **Vì sao:** doanh nghiệp lỗ kéo dài và không có khoản thu nào đủ trả nợ. Vay thêm chỉ làm tăng nợ. Hệ thống chặn đề xuất vay, kể cả khi RM gọi thẳng API.

### SME1332: hộ kinh doanh, hỏi nhà cung cấp trước

- **Đầu vào:** hộ kinh doanh, chỉ tư vấn sản phẩm VPBank.
- **Đầu ra:** thiếu 403.672.000 đồng ở tuần 2, cần 434.000.000 đồng. Thấu chi P-VPB-OD-HDDT tốn 6.064.110 đồng, kèm điều kiện hỏi nhà cung cấp cho lùi hóa đơn AP-SME1332-0035. Khi RM ghi nhận họ đã đồng ý, kết luận đổi thành xử lý không cần vay.
- **Vì sao:** lùi hóa đơn 438.871.000 đồng đủ giữ số dư trên mức an toàn mà không tốn chi phí. Khoản vay còn sát ngày phải chi nên cần xác nhận giờ tiền về.

## Chưa chạy được hoặc chưa kiểm chứng

- Trợ lý AI chưa từng gọi mô hình thật. Phần này mới được kiểm thử bằng phản hồi giả trong bộ kiểm thử.
- PostgreSQL cấu hình được nhưng chưa kiểm thử và cần cài thêm `psycopg`. Mặc định dùng SQLite.
- Chưa triển khai lên máy chủ nào; ứng dụng chỉ nghe trên máy này (127.0.0.1).
- Phần lớn lãi suất trong danh mục là minh họa. Phải có báo giá thật trước khi tư vấn.
- Các câu hỏi nghiệp vụ còn mở: [docs/08-management/OPEN_QUESTIONS.md](docs/08-management/OPEN_QUESTIONS.md).

## Tài liệu

[Sản phẩm](docs/01-product/PRODUCT.md) · [Kiến trúc](docs/02-architecture/ARCHITECTURE.md) · [API](docs/03-api/API.md) · [Kiểm thử](docs/06-testing/TESTING.md) · [Tiến độ](docs/08-management/PROGRESS.md) · [Bàn giao](docs/08-management/HANDOFF.md) · [Quyết định](docs/08-management/DECISION_LOG.md)
