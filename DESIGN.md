# DESIGN.md: giao diện CapitalFlow AI

Nền tảng tư vấn vốn lưu động gồm ba phần dùng chung một hệ thiết kế: **website công khai** (giới thiệu, giải pháp, chính sách dữ liệu, đăng nhập, đăng ký), **cổng doanh nghiệp** và **không gian làm việc của ngân hàng** (RM và quản trị viên). Cảm giác cần có: **nghiêm túc, gọn, đáng tin**, giống Internet Banking doanh nghiệp, không giống trang quảng cáo.

## Căn cứ: các website ngân hàng đã xem (23/12/2026, khổ 1440 px)

| Trang | Điều quan sát được |
|---|---|
| vpbank.com.vn/doanh-nghiep | Chữ màu xanh than `#2E3A5B`, không dùng đen tuyền. Xanh lá thương hiệu chỉ dùng cho nút và điểm nhấn. Nền phụ xanh bạc hà rất nhạt `#F5FFF8`. Đầu trang trắng, có thanh phân khúc (Cá nhân, Hộ kinh doanh, Doanh nghiệp) ở trên cùng. H1 52/60 đậm 700, thân bài 16/24 |
| techcombank.com | Nền trang xám rất nhạt `#F5F6F8`, thẻ trắng bo 8 px, gần như không đổ bóng. Tiêu đề nét mảnh 300 (H1 32 px, H2 28 px). Nút bo 8 px, chữ đậm 600. Trang chủ có khối tối bên trái chứa danh sách phân khúc khách hàng, mỗi mục một dòng kèm mũi tên. Đầu trang cao 60 px: tiện ích nhỏ (Hỗ trợ, Liên hệ, ngôn ngữ) rồi một nút "Đăng nhập" nổi bật ở góc phải. Chân trang nền tối, nhiều cột, có số tổng đài |
| vietcombank.com.vn | Font Manrope, chữ `rgba(0,0,0,.8)`. Nút bo 8 px, đậm 600. Menu ngang phẳng, có đường dẫn vị trí, không có banner màu ở trang nội dung |
| mbbank.com.vn | Font Averta, thân bài 14,4 px. Nút phụ là nền nhạt cùng màu thương hiệu, chữ đậm. Có đường dẫn vị trí ngay dưới đầu trang |

**Bản 2 (23/12/2026) lấy thêm từ Techcombank:** khối tối có danh sách điều hướng dạng dòng (dùng cho thanh bên của cổng và khung giới thiệu ở trang đăng nhập), tiêu đề lớn nét mảnh ở website công khai, đầu trang công khai có nút đăng nhập nổi bật bên phải, chân trang tối nhiều cột. Màu, logo, câu chữ là của CapitalFlow AI.

**Điểm chung giữ lại:** đầu trang trắng và phẳng; một màu thương hiệu, dùng tiết kiệm; chữ xanh than hoặc gần đen; nền trang xám hoặc xanh rất nhạt; thẻ trắng có viền mảnh, bo 8 px; nút bo 8 px, không dùng chuyển màu; có đường dẫn vị trí; bảng số liệu dày đặc, căn phải.

**Không làm** (dễ trông như AI hoặc như hàng outsource làm hàng loạt): banner chuyển màu ở mọi trang, hình tròn trang trí, nút chuyển màu có quầng sáng, vạch màu ở đầu mỗi thẻ, dấu tích trong vòng tròn, mọi thứ đều bo tròn viên thuốc, chữ chuyển màu, emoji làm biểu tượng.

Không dùng logo, ảnh, câu chữ hay tài sản thương hiệu của bất kỳ ngân hàng nào. Biểu tượng là của CapitalFlow AI.

## Màu

| Token | Giá trị | Dùng cho |
|---|---|---|
| `--c-text` | `#1F2A44` | Chữ chính, tiêu đề (xanh than, như VPBank) |
| `--c-text-2` | `#4A5468` | Chữ phụ, nhãn |
| `--c-text-3` | `#626A7C` | Gợi ý, chú thích (5,4:1 trên nền trắng, 4,9:1 trên `--c-brand-tint`; bản cũ `#6B7385` chỉ đạt 4,29:1 trên dòng được khuyến nghị) |
| `--c-line` | `#E3E6EC` | Viền thẻ, đường kẻ bảng |
| `--c-line-strong` | `#C8CDD7` | Viền ô nhập, nút phụ |
| `--c-page` | `#F4F6F8` | Nền trang |
| `--c-surface` | `#FFFFFF` | Thẻ, đầu trang, bảng |
| `--c-surface-2` | `#F8F9FB` | Đầu bảng, ô số liệu |
| `--c-brand` | `#00843D` | Nút chính, liên kết, mục đang chọn (trắng trên nền này đạt 4,9:1) |
| `--c-brand-hover` | `#006B31` | Nút chính khi rê chuột; chữ thương hiệu trên nền tô màu (mục đang chọn của thanh chọn, 6:1 trên `--c-brand-tint`). `--c-brand` trên `--c-brand-tint` chỉ đạt 4,33:1 nên không dùng cho chữ nhỏ trên nền đó |
| `--c-brand-tint` | `#EAF6EF` | Nền nhạt: nút phụ dạng màu, dòng được khuyến nghị |
| `--c-accent` | `#C8102E` | Điểm nhấn duy nhất: số âm, bị từ chối, số lượng chờ duyệt |
| `--c-ok` / `--c-ok-bg` | `#0E7A3B` / `#E7F5EC` | Trạng thái đạt |
| `--c-warn` / `--c-warn-bg` | `#8A5300` / `#FFF4DD` | Cần xác minh, chờ |
| `--c-bad` / `--c-bad-bg` | `#B4232F` / `#FDECEE` | Lỗi, không đạt |
| `--c-info-bg` | `#EEF3FA` | Ghi chú trung tính |
| `--c-ink` | `#0F2A20` | Nền tối: thanh bên của cổng, khung giới thiệu ở trang đăng nhập, chân trang công khai |
| `--c-ink-2` | `#183A2D` | Mục đang chọn và mục rê chuột trên nền tối |
| `--c-ink-text` | `#C9D6D0` | Chữ trên nền tối (tương phản 10:1); chữ phụ `#8FA59B` |
| `--c-on-dark` | `#FFFFFF` | Chữ trên nền thương hiệu hoặc nền tối |
| `--c-line-hover` / `--c-grid` | `#AEB5C2` / `#EDF0F4` | Viền ô khi rê chuột / lưới biểu đồ |
| `--c-ok-line` `--c-warn-line` `--c-bad-line` `--c-brand-line` | `#C4E6D1` `#F1D9A6` `#ECBCC1` `#CFE9DA` | Viền của huy hiệu, khung lưu ý, bong bóng tin nhắn cùng tông |
| `--c-warn-strong` / `--c-warn-wash` / `--c-bad-wash` | `#D08A00` / `#FFFCF5` / `#FFFAFA` | Vạch trái và nền rất nhạt của khung kết luận |
| `--c-ink-accent` / `--c-ink-accent-2` | `#2FB36A` / `#7FD1A3` | Vạch mục đang chọn và số thứ tự trên nền tối |

Mọi màu chỉ khai báo trong `:root` của `styles.css`; quy tắc bên dưới chỉ dùng tên token (kiểm thử `test_css_uses_design_tokens_only` chặn mã màu và cỡ chữ viết thẳng).

Không có chế độ tối: công cụ dùng trong giờ làm việc tại ngân hàng.

## Chữ

Font hệ thống, không tải font ngoài (CSP chỉ cho phép `self`): `"Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif`. Cả ba font đều đủ dấu tiếng Việt.

| Token | Cỡ / dòng | Độ đậm | Dùng cho |
|---|---|---|---|
| `--t-hero` | 40 / 48 | 400 | Tiêu đề lớn ở website công khai, ngắt dòng cân (`text-wrap: balance`); 28 / 36 trên điện thoại. Nét 300 trên Segoe UI quá mảnh ở màn Windows nên đổi sang 400 |
| `--t-display` | 28 / 36 | 300 | Tiêu đề khu vực ở website công khai, tiêu đề trang đăng nhập |
| `--t-h1` | 24 / 32 | 700 | Tiêu đề trang |
| `--t-h2` | 18 / 26 | 600 | Tiêu đề thẻ |
| `--t-h3` | 16 / 24 | 600 | Tiêu đề nhóm trong thẻ |
| `--t-body` | 15 / 24 | 400 | Thân bài, ô nhập |
| `--t-table` | 14 / 20 | 400 | Bảng, mô tả |
| `--t-small` | 13 / 18 | 400–600 | Nhãn, chú thích, huy hiệu |
| `--t-num` | 20 / 28 | 700 | Số liệu chính |

Cỡ chữ trong CSS là token `--fs-12` … `--fs-40` (12, 13, 14, 15, 16, 18, 20, 24, 28, 32, 40). Trước rà soát 23/12/2026 có 13 cỡ viết thẳng, trong đó 17, 22, 30, 34 px lệch thang; nay gộp về thang trên.

Số tiền luôn dùng `font-variant-numeric: tabular-nums` và căn phải. Văn bản dài tối đa 80 ký tự một dòng. Thân bài 15 px vì là công cụ có mật độ cao như Internet Banking doanh nghiệp. Trang đọc của SME dùng 16 px.

## Khoảng cách và bố cục

Thang 4 px: `4, 8, 12, 16, 20, 24, 32, 40, 48`. Nội dung rộng tối đa 1280 px, lề 24 px (16 px trên điện thoại). Khoảng cách giữa các thẻ là 16 px. Đệm trong thẻ là 20 px 24 px.

Ba khung trang:

- **Website công khai:** đầu trang trắng cao 64 px (logo, menu Trang chủ, Giải pháp, Quy trình, Bảo mật dữ liệu; bên phải "Đăng ký doanh nghiệp" dạng nút phụ và "Đăng nhập" dạng nút chính). Các khu vực xen kẽ nền trắng và nền `--c-page`, đệm trên dưới 64 px. Chân trang `--c-ink` bốn cột.
- **Đăng nhập, đăng ký, quên mật khẩu:** hai cột. Trái là khối `--c-ink` với tiêu đề nét mảnh và danh sách lưu ý an toàn; phải là biểu mẫu trên nền trắng. Dưới 960 px chỉ còn biểu mẫu, khối tối thu thành dải ngắn ở trên.
- **Cổng (doanh nghiệp, RM, quản trị):** thanh bên `--c-ink` rộng 256 px, cố định, nhóm chức năng theo quyền, mỗi nhóm có nhãn chữ hoa 12 px. Mục đang chọn: nền `--c-ink-2`, vạch trái 3 px `--c-brand`, chữ trắng. Số chưa đọc là huy hiệu `--c-accent`. Bên phải: thanh trên trắng cao 56 px (nút mở menu trên điện thoại, chuông thông báo, tên người dùng, đăng xuất), rồi dải tiêu đề trang và nội dung như cũ. Dưới 960 px thanh bên ẩn, mở bằng nút "Menu" và đè lên nội dung.

## Hình khối

- Bo góc: `--r-sm 4px` (huy hiệu, ô chọn), `--r-md 8px` (nút, ô nhập, thẻ, bảng), `--r-lg 12px` (khung đăng nhập).
- Đổ bóng: chỉ `--shadow-1: 0 1px 2px rgba(16,24,40,.06)` cho thẻ, và `--shadow-pop: 0 8px 24px rgba(16,24,40,.14)` cho thông báo nổi. Không dùng bóng màu.

## Thành phần

- **Nút chính:** nền `--c-brand`, chữ trắng 600, cao 40 px, bo 8 px. Rê chuột: `--c-brand-hover`. Tiêu điểm: viền 3 px `rgba(0,132,61,.35)`. Vô hiệu: độ mờ 50 %. Mỗi khu vực chỉ có một nút chính.
- **Nút phụ:** nền trắng, viền `--c-line-strong`, chữ `--c-text`.
- **Nút nhẹ:** chữ `--c-brand`, không nền.
- **Nút nguy hiểm:** viền và chữ `--c-bad`.
- **Ô nhập:** cao 40 px, viền `--c-line-strong`, bo 8 px. Khi chọn: viền `--c-brand` và quầng 3 px. Nhãn 13 px đậm 600, nằm trên ô.
- **Thẻ:** nền trắng, viền 1 px `--c-line`, bo 8 px, `--shadow-1`. Tiêu đề thẻ H2 nằm trên đường kẻ mảnh.
- **Bảng:** đầu bảng nền `--c-surface-2`, chữ 13 px đậm 600 màu `--c-text-2`. Dòng cao tối thiểu 44 px, kẻ ngang. Dòng được khuyến nghị: nền `--c-brand-tint` và vạch trái 3 px `--c-brand`. Dưới 960 px bảng rộng hơn màn hình cuộn trong khung riêng và giữ cột nhận diện (mã hồ sơ, tuần, hoặc số thứ tự kèm tên phương án) khi cuộn.
- **Ô chọn file:** `filePick(input)` trong `ui.js`: viền nét đứt, nút "Chọn file" và tên file kèm dung lượng. Không để ô file mặc định vì trình duyệt hiện chữ tiếng Anh.
- **Thanh chọn phần (tab):** gạch chân như Vietcombank và Techcombank. Mục đang chọn có chữ `--c-brand` và gạch dưới 2 px. Nhãn ngắn ("Số liệu", "Dòng tiền", "Phương án", "Tiền về trễ", "Tư vấn") để 7 tab của hồ sơ nằm trên một dòng ở khổ 1280 px; tên đầy đủ ở `title`. Thanh tab và thanh chọn dạng nút (`.seg`) cuộn ngang không hiện thanh cuộn trên điện thoại, chữ không xuống dòng.
- **Huy hiệu trạng thái:** bo 4 px, chữ 13 px đậm 600, nền nhạt cùng tông (đạt, chờ, lỗi, trung tính).
- **Ô số liệu:** nền `--c-surface-2`, nhãn 13 px, giá trị 20 px đậm 700. Không có vạch màu.
- **Menu chính:** chữ 15 px đậm 600. Mục đang chọn có gạch dưới 3 px `--c-brand` ở sát đáy đầu trang.
- **Đường dẫn vị trí:** 13 px, phân cách bằng `/`, mục cuối không phải liên kết.
- **Thông báo trong trang:** viền trái 3 px theo tông, nền nhạt, bo 8 px.
- **Chân trang:** công khai: nền `--c-ink`, bốn cột. Trong cổng: một dòng 13 px `--c-text-3` dưới nội dung.
- **Trạng thái trang:** đang tải: vòng quay nhỏ kèm "Đang tải…"; khi mở trang lần đầu chỉ hiện sau 0,4 giây để không nháy (tắt quay nếu người dùng chọn giảm chuyển động). Rỗng: câu nói rõ chưa có gì và việc cần làm tiếp, kèm nút nếu có. Lỗi: thông báo đỏ kèm nút "Thử lại". Kiểm lỗi biểu mẫu: lỗi hiện ngay dưới ô (13 px `--c-bad`), ô có viền `--c-bad` và `aria-invalid`, tiêu điểm chuyển về ô lỗi đầu tiên.
- **Các bước quy trình:** danh sách đánh số theo hàng dọc, mỗi bước có trạng thái (xong, đang chờ, chưa tới) bằng huy hiệu, không dùng dấu tích trong vòng tròn.
- **Trao đổi:** tin nhắn là khối viền mảnh, tin của mình nền `--c-brand-tint` căn phải, có tên người gửi, vai trò, giờ và chủ đề.
- **Khung chính sách:** hộp cuộn cao tối đa 280 px, viền mảnh, ô đồng ý nằm ngay dưới và nút gửi chỉ bật khi đã tick.

## Hình ảnh và biểu tượng

Không dùng ảnh minh họa hay ảnh người: công cụ nội bộ ưu tiên số liệu. Biểu đồ chỉ dùng hai màu: `--c-brand` cho dòng tiền gốc và `#D97706` cho phương án; mức an toàn là nét đứt `--c-accent`.

**Logo CapitalFlow AI** (`frontend/js/brand.js` hàm `logo()`, cùng hình với `frontend/favicon.svg`): ô vuông 40×40 bo góc 10, hai lớp xanh tách bằng đường chéo nhẹ (`#00843D` phía trên, `#006B31` phía dưới); chữ C trắng mở về bên phải tượng trưng vòng quay vốn; mũi tên vàng ấm `#F2B84B` đi lên, thoát ra từ chỗ mở của chữ C (dòng tiền tăng). Chỉ 3 màu cộng trắng, không chuyển màu. Ô xanh đủ tách khỏi cả nền trắng lẫn nền tối `--c-ink`, nên dùng một bản cho mọi nơi; cỡ 32 px ở đầu trang và thanh bên. Vàng chỉ dùng trong logo, không dùng làm màu giao diện.

**Avatar người dùng** (`avatar(name, { size })` trong `brand.js`, CSS ở `frontend/brand.css`): hình tròn, chữ trắng đậm 600, 1–2 chữ cái: chữ đầu của họ và của tên (từ cuối), ví dụ "Trần Thị Thử" → "TT"; một từ → một chữ; địa chỉ thư lấy phần trước @. Màu nền chọn ổn định theo tên (băm FNV-1a) trong 8 màu trầm `--avatar-1`…`--avatar-8`: `#006B31`, `#1F5F8B`, `#2E4A7D`, `#5B4B8A`, `#7A4E2D`, `#8A5300`, `#0E6B6B`, `#4A5468`; chữ trắng trên mọi màu đạt ≥ 6,3:1. Cỡ: `sm` 24, `md` 32 (mặc định), `lg` 40, `xl` 56 px. Luôn `aria-hidden`: tên người dùng phải có bằng chữ bên cạnh.
