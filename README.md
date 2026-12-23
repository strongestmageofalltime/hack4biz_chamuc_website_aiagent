# CapitalFlow AI

Công cụ giúp chuyên viên quan hệ khách hàng (RM) tư vấn vốn lưu động cho doanh nghiệp vừa và nhỏ. Hack4Biz Vòng 2, Chủ đề 1.

RM nhập dòng tiền của khách, hệ thống dự báo 26 tuần, tính số tiền thiếu, so sánh các cách bù thiếu (có cả cách không cần vay), thử tình huống tiền về trễ rồi soạn bản tư vấn. Một RM khác cùng phụ trách hồ sơ duyệt trước khi khách hàng đọc được (RM kiêm người duyệt). Đây là công cụ tư vấn, không phê duyệt khoản vay.

## Mở web

### Lần đầu, trên máy mới (Windows)

1. Cài Python 3.12 trở lên từ https://www.python.org/downloads/windows/ và đánh dấu ô "Add python.exe to PATH". Kiểm thử chạy trên 3.12.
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

1. Quản trị: cấp hai tài khoản RM và một SME, rồi phân công hồ sơ (ví dụ SME1091) cho cả ba.
2. RM: ghi nhận văn bản đồng ý, bấm "Đánh giá nhu cầu vốn", xem Dự báo, Phương án, Tiền về trễ, soạn và trình bản tư vấn.
3. RM thứ hai (mục Chờ duyệt): duyệt, yêu cầu sửa hoặc từ chối kèm lý do. Muốn cho RM tự duyệt bản của mình, đặt `ALLOW_SELF_REVIEW=true` trong `.env`; nhật ký và bản tư vấn sẽ ghi là tự duyệt.
4. RM: công bố. SME đăng nhập và đọc.

Khách hàng không có trong dataset: RM tạo hồ sơ, tải file Excel mẫu, điền lịch thu chi rồi nhập lại.

Doanh nghiệp tự phục vụ:

1. Doanh nghiệp vào trang chủ, bấm "Đăng ký doanh nghiệp", nhập mã số thuế, người liên hệ, tài khoản và tick đồng ý chính sách dữ liệu. Tài khoản ở trạng thái chờ duyệt.
2. Quản trị viên (Đăng ký doanh nghiệp): tạo hồ sơ mới hoặc gắn hồ sơ cũ cùng mã số thuế, chọn RM phụ trách, duyệt hoặc từ chối kèm lý do. Doanh nghiệp nhận thông báo và email.
3. Doanh nghiệp (Dữ liệu và xử lý): tải file mẫu, tick đồng ý, gửi file. Sai mẫu thì thấy ngay lỗi theo ô.
4. RM (Dữ liệu doanh nghiệp gửi): xem file, chấp nhận (cần văn bản đồng ý còn hiệu lực) hoặc từ chối kèm lý do.
5. Doanh nghiệp hỏi ở mục Trao đổi. Trợ lý AI trả lời ngay câu thường gặp, nhưng chỉ dựa trên bản tư vấn đã công bố, trạng thái dữ liệu và hướng dẫn. Câu về vay, lãi suất, chính sách, khiếu nại hoặc câu không có căn cứ được chuyển cho RM kèm tóm tắt.
6. RM làm việc ở Hộp thư tư vấn: tiếp nhận, trả lời, ghi chú nội bộ, chuyển cho RM khác, đánh dấu đã giải quyết. Nút "Tóm tắt và gợi ý trả lời" cho bản nháp; RM sửa rồi tự gửi.
7. Doanh nghiệp đánh giá hoặc mở lại yêu cầu. Quản trị viên xem số liệu vận hành ở Tư vấn trực tuyến.

Thông báo trong hệ thống và email (email không chứa nội dung tin) báo cho bên kia mỗi khi có tin hoặc yêu cầu mới.

## Bật đăng nhập Google và gửi email

Điền trong `.env` rồi khởi động lại (xem `.env.example`):

- `PUBLIC_BASE_URL`: địa chỉ người dùng mở web, ví dụ `http://127.0.0.1:8000`.
- Google: tạo OAuth client loại "Web application", thêm redirect URI `<PUBLIC_BASE_URL>/api/v1/auth/google/callback`, điền `GOOGLE_CLIENT_ID` và `GOOGLE_CLIENT_SECRET`. Google chỉ đăng nhập vào tài khoản đã có email trùng với email Google đã xác minh.
- SMTP: `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `SMTP_FROM`. Khi chưa điền, thư nằm trong Quản trị, mục Hộp thư đi; bấm "Gửi lại thư chưa gửi" sau khi đã cấu hình.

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
```powershell
.venv\Scripts\python -B scripts\profile_dataset.py
```

Lần lượt là: toàn bộ kiểm thử, đối chiếu bộ luyện tập của ban tổ chức, so mã băm để chắc dataset không bị đổi, và kiểm chất lượng dữ liệu (khóa trùng, khóa ngoại, số dư cộng trừ khớp). Sao lưu cơ sở dữ liệu: `.venv\Scripts\python manage.py backup`. Kết quả mới nhất ở [docs/06-testing/BAO_CAO_KIEM_THU.md](docs/06-testing/BAO_CAO_KIEM_THU.md) (báo cáo kiểm thử chính thức, kèm bằng chứng ở `docs/06-testing/evidence/`).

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
- **Việc nên làm thay:** bổ sung vốn chủ hoặc nguồn không phải nợ vay đủ bù 3.076.525.000 đồng thiếu thật trước tuần 4; đưa hoạt động về hòa vốn, tức cải thiện EBITDA khoảng 231.012.667 đồng mỗi tháng (EBITDA 12 tháng −2.772.152.000 đồng); thu hồi 192.864.000 đồng phải thu đã quá hạn; đàm phán điều khoản thanh toán với đối tác.
- **Vì sao:** doanh nghiệp lỗ kéo dài và không có khoản thu nào đủ trả nợ. Vay thêm chỉ tài trợ cho khoản lỗ và làm tăng nợ. Hệ thống chặn đề xuất vay, kể cả khi RM gọi thẳng API.

### SME1332: hộ kinh doanh, hỏi nhà cung cấp trước

- **Đầu vào:** hộ kinh doanh, chỉ tư vấn sản phẩm VPBank.
- **Đầu ra:** thiếu 403.672.000 đồng ở tuần 2, cần 434.000.000 đồng. Thấu chi P-VPB-OD-HDDT tốn 6.064.110 đồng, kèm điều kiện hỏi nhà cung cấp cho lùi hóa đơn AP-SME1332-0035. Khi RM ghi nhận họ đã đồng ý, kết luận đổi thành xử lý không cần vay.
- **Vì sao:** lùi hóa đơn 438.871.000 đồng đủ giữ số dư trên mức an toàn mà không tốn chi phí. Khoản vay còn sát ngày phải chi nên cần xác nhận giờ tiền về.

### Tình huống biên

Kết quả thật của bộ tính 1.2.0 trên các hồ sơ của tập luyện tập (không phải ba hồ sơ bắt buộc):

| Hồ sơ | Tình huống | Kết quả | Vì sao đúng |
|---|---|---|---|
| SME0131 | Không thiếu tiền | Không cần vốn; số dư thấp nhất 5.952.691.000 đồng, trên mức an toàn 590.300.000 đồng | Nhu cầu bằng 0 nên dừng, không chào sản phẩm (luật tham chiếu mục 6.3) |
| SME0193 | Nợ quá hạn, CIC nhóm 4 | Không nên vay; 0/14 sản phẩm đạt. Việc nên làm: xử lý dứt điểm nợ quá hạn trước, bổ sung vốn chủ 642.019.000 đồng, thu hồi 218.192.000 đồng phải thu quá hạn | Phụ lục A điều kiện 2 loại mọi kênh khi còn nợ quá hạn |
| SME0403 | Thiếu ở tuần 13 và tuần 26, lỗ | Không nên vay; số dư không phục hồi, đáy −2.917.067.000 đồng ở tuần 26 | Nhìn đủ 26 tuần chứ không dừng ở 13 tuần điều hành; EBITDA 12 tháng âm |
| SME1245 | Doanh nghiệp 2 năm, thiếu từ tuần 1, chỉ VPBank | Nên vay kèm điều kiện; thiếu 370.562.000 đồng, cần 435.000.000 đồng; 3/12 sản phẩm VPBank đạt | Doanh thu dưới sàn loại các kênh lớn, còn kênh nhỏ và biện pháp lùi hạn trả |

Thêm: nhập Excel sai mẫu (báo lỗi theo ô), số liệu cũ sau khi có file mới (chặn gửi duyệt), rút đồng ý dữ liệu (dừng đánh giá, doanh nghiệp không còn thấy bản cũ), thiếu trường bắt buộc (kết luận "Chưa đủ dữ liệu"), AI trả lời có số tự viết (bị từ chối). Xem [docs/06-testing/TESTING.md](docs/06-testing/TESTING.md).

Mỗi kết luận có dòng **độ nhạy**: chạy lại với dòng thu thấp hơn dự báo 1–20% và cho biết kết luận còn giữ tới đâu (SME0009 giữ ở 3%, đổi ở 5%; SME1091 giữ ở 2%, đổi ở 3%; SME0007 giữ tới 20%). Đây là cảnh báo cho RM, không đổi kết luận.

## Giả định và dữ liệu mô phỏng

- **Dữ liệu:** toàn bộ 1.350 hồ sơ là dữ liệu tổng hợp của ban tổ chức, ngày chốt 03/12/2026. Hệ thống ghi "Dữ liệu giả lập của ban tổ chức" trên mỗi hồ sơ. Khách hàng mới nhập bằng file Excel mẫu.
- **Tích hợp ngân hàng chưa có:** CIC, core banking, sao kê và hóa đơn điện tử chưa kết nối. Các trường tương ứng (nhóm nợ CIC, nợ quá hạn, số dư, hóa đơn) đọc từ dataset hoặc file Excel. Mỗi nguồn đi qua một bộ đọc riêng (`backend/app/services/dataset_reader.py`, `excel_import.py`) để thay bằng API thật mà không đổi bộ tính.
- **Lãi suất:** chỉ thấu chi hóa đơn điện tử VPBank có lãi công khai (1,7%/tháng, quy đổi 20,4%/năm theo dataset). Sản phẩm khác dùng mức trần của danh mục minh họa và ghi "Xin báo giá thật"; RM nhập báo giá thì dùng báo giá.
- **Tham số:** mức an toàn, ngưỡng phủ 70%, thứ tự xếp hạng, chiết khấu trả sớm 2%, lùi hạn 30 ngày; giá trị, lý do và nguồn ở [docs/08-management/DECISION_LOG.md](docs/08-management/DECISION_LOG.md) và [docs/01-product/PRODUCT.md](docs/01-product/PRODUCT.md).
- **Hộ kinh doanh không có báo cáo tài chính:** bộ tính chỉ cần dòng tiền tuần, công nợ và doanh thu 12 tháng, không cần bảng cân đối. Hộ kinh doanh được đánh giá từ dòng tiền tài khoản, hóa đơn và doanh thu kê khai, giống doanh nghiệp (ví dụ SME1332).
- **Gốc vay hiện hữu:** dự báo của dataset chỉ gồm lãi. Khuyến nghị vay luôn kèm rủi ro "chưa gồm trả gốc" và yêu cầu RM xác nhận lịch trả gốc.
- **Không phải phê duyệt tín dụng:** kết luận là gợi ý tư vấn cho RM. Bản tư vấn phải qua người duyệt mới đến khách hàng; hệ thống không giải ngân, không giao dịch, không ký.

## Chưa chạy được hoặc chưa kiểm chứng

- Đăng nhập Google và gửi email qua SMTP chưa chạy với khóa thật (chưa có cấu hình). Kiểm thử chỉ phủ phần kiểm state, khớp tài khoản và hộp thư đi.
- Chưa giới hạn số lần đăng ký và quên mật khẩu theo địa chỉ IP.
- Trợ lý AI chưa từng gọi mô hình thật. Phần này mới được kiểm thử bằng phản hồi giả trong bộ kiểm thử.
- PostgreSQL cấu hình được nhưng chưa kiểm thử và cần cài thêm `psycopg`. Mặc định dùng SQLite.
- Chưa triển khai lên máy chủ nào; ứng dụng chỉ nghe trên máy này (127.0.0.1).
- Phần lớn lãi suất trong danh mục là minh họa. Phải có báo giá thật trước khi tư vấn.
- Các câu hỏi nghiệp vụ còn mở: [docs/08-management/OPEN_QUESTIONS.md](docs/08-management/OPEN_QUESTIONS.md).

## Tài liệu

[Sản phẩm](docs/01-product/PRODUCT.md) · [Đề xuất tính năng](docs/01-product/DE_XUAT_TINH_NANG.md) · [Phản biện nghiệp vụ](docs/01-product/PHAN_BIEN_NGHIEP_VU.md) · [Kiến trúc](docs/02-architecture/ARCHITECTURE.md) · [API](docs/03-api/API.md) · [Báo cáo kiểm thử](docs/06-testing/BAO_CAO_KIEM_THU.md) · [Kiểm thử](docs/06-testing/TESTING.md) · [Kiểm định tổng thể](docs/06-testing/KIEM_DINH_TONG_THE.md) · [Đánh giá theo tiêu chí chấm](docs/06-testing/DANH_GIA_GIAM_KHAO.md) · [Prompt Engineering](docs/04-ai/PROMPT_ENGINEERING.md) · [Vận hành](docs/09-operations/RUNBOOK.md) · [Tiến độ](docs/08-management/PROGRESS.md) · [Bàn giao](docs/08-management/HANDOFF.md) · [Quyết định](docs/08-management/DECISION_LOG.md)
