# Phản biện nghiệp vụ ngân hàng (23/12/2026)

Đánh giá hệ thống tư vấn vốn lưu động dưới góc độ tín dụng SME, quản trị rủi ro và tuân thủ.

**Căn cứ:**
- Đề bài Vòng 2, gói dữ liệu (`business-context.md`, `recommendation-logic.md`).
- Mã tính toán trong `backend/app/domain/`.
- Chạy lại toàn bộ 1.350 hồ sơ bằng `assess()`. Kịch bản phân tích nằm ngoài dự án, kết quả ghi dưới đây.
- Văn bản pháp luật ở mục cuối.

Tài liệu này không thay ý kiến của bộ phận pháp chế và quản lý rủi ro tín dụng. Những chỗ cần họ xác nhận được ghi rõ.

**Mức độ:**
- **Cao**: có thể dẫn tới khuyến nghị vay sai hoặc vi phạm quy định.
- **Trung bình**: làm khuyến nghị kém tin cậy.
- **Thấp**: cách trình bày.

**Trạng thái:**
- **Đã sửa**: chỉ thêm cảnh báo và chỉ số. Không kết luận nào trong 1.350 hồ sơ bị đổi.
- **Chờ xác nhận**: đổi luật, dữ liệu đầu vào hoặc chính sách.

## Tóm tắt

| # | Vấn đề | Mức | Số hồ sơ bị ảnh hưởng | Trạng thái |
|---|---|---|---|---|
| 1 | Nguồn trả nợ chỉ là khoản thu lớn trong dự báo, chưa có chứng từ | Cao | 522/1.111 hồ sơ được khuyên vay | Chờ xác nhận |
| 2 | Dòng tiền không có lịch trả gốc của dư nợ hiện hữu | Cao | 1.350/1.350 hồ sơ có dư nợ | Đã thêm cảnh báo; đổi dữ liệu chờ xác nhận |
| 3 | Không xét tổng nghĩa vụ nợ sau khi vay | Cao | 119 hồ sơ tổng dư nợ > 4 lần EBITDA, 35 hồ sơ > 6 lần, cao nhất 13,3 lần | Đã hiện chỉ số; ngưỡng chờ chính sách |
| 4 | Trợ lý AI gửi số liệu khách hàng tới dịch vụ ở nước ngoài | Cao (tuân thủ) | Mọi hồ sơ khi bật AI | Chờ pháp chế |
| 5 | Chính sách dữ liệu thiếu nội dung bắt buộc | Trung bình (tuân thủ) | Mọi doanh nghiệp | Chờ pháp chế |
| 6 | Ngày nhận hoặc trả tiền rơi vào ngày nghỉ | Trung bình | 85 hồ sơ dính Tết 04–10/02/2027 | Đã thêm cảnh báo; tính theo ngày làm việc chờ xác nhận |
| 7 | Chiết khấu trả sớm 2% trông rẻ nhưng chi phí năm tương đương 13–52% | Trung bình | 532 biện pháp | Đã hiện chi phí năm |
| 8 | Lùi hạn trả nhà cung cấp tính chi phí 0 | Trung bình | Mọi biện pháp lùi hạn | Đã thêm lưu ý; nhập phí phạt chờ xác nhận |
| 9 | "Nhu cầu vốn" là số tiền bù thiếu hụt, khác hạn mức vốn lưu động ngân hàng xác định | Trung bình | Mọi hồ sơ | Chờ xác nhận |
| 10 | Công thức "lợi ích ước tính" thiếu căn cứ | Trung bình | Mọi khuyến nghị vay | Chờ xác nhận |
| 11 | Phương án phủ 45–70% nhu cầu | Trung bình | 4 hồ sơ | Chờ xác nhận (đã hỏi trước đó) |
| 12 | Một số ngưỡng tự đặt (1,5 lần trung vị, 40% tập trung khách hàng) | Thấp | Chỉ phần "dấu hiệu" | Ghi rõ là gợi ý |

**Đã đạt, không cần sửa:**
- Tiền lãi tính theo năm 365 ngày, từ ngày giải ngân đến ngày trả, đúng Thông tư 14/2017/TT-NHNN.
- Mặc định dùng lãi trần của danh mục khi chưa có báo giá, để không đánh giá thấp chi phí vốn.
- Nợ quá hạn không được khuyên vay.
- EBITDA âm kéo dài thì không khuyên vay. Đúng với `business-context.md`: lỗ vận hành là bằng chứng để không vay.
- Hai người kiểm soát trước khi công bố; mọi con số có mã dẫn chứng; bản tư vấn ghi rõ không phải quyết định cấp tín dụng.

## Chi tiết

### 1. Nguồn trả nợ chưa có chứng từ (Cao)

**Hiện trạng.** `find_receipts` coi một tuần có tổng thu từ 1,5 lần trung vị là "khoản thu lớn trong dự báo" và dùng làm nguồn trả nợ. Trong 1.111 hồ sơ được khuyên vay, 522 hồ sơ (47%) chỉ có loại nguồn này. Kết luận vẫn là "Nên vay, kèm điều kiện", với điều kiện "chưa có hóa đơn hoặc hợp đồng chứng minh".

**Cơ sở phản biện.** Thông tư 39/2016/TT-NHNN (văn bản hợp nhất 21/VBHN-NHNN), Điều 7 yêu cầu khách hàng có phương án sử dụng vốn khả thi và có khả năng tài chính để trả nợ. Tài trợ vốn lưu động ngắn hạn thường gắn với nguồn thu xác định được: hóa đơn, hợp đồng, đơn hàng. Một con số dự báo không có chứng từ chưa phải nguồn trả nợ.

**Hậu quả.**
- Doanh nghiệp đọc "Nên vay" rồi đi vay. Nếu khoản thu dự báo không về, họ thiếu tiền trả nợ và có thể chuyển nhóm nợ.
- Ngân hàng nhận một hồ sơ có phương án trả nợ yếu.

**Phương án đề xuất.**
- *Trước:* có khoản thu đủ lớn trong dự báo → được xét như nguồn trả nợ → "Nên vay, kèm điều kiện".
- *Sau:* chia nguồn trả nợ làm ba mức:
  - (a) hóa đơn hoặc hợp đồng đã được khách mua xác nhận;
  - (b) có chứng từ nhưng chưa xác nhận;
  - (c) chỉ có trong dự báo.
- Mức (c) cho kết luận mới "Cần xác minh nguồn trả nợ" thay cho "Nên vay". RM gắn chứng từ thì đánh giá lại và nâng lên (a) hoặc (b).

**Tác động.**
- Thêm một mã kết luận và các luồng đọc mã đó: soạn tư vấn, trang doanh nghiệp, `audit_dataset.py`, các kiểm thử.
- Thêm thao tác "gắn chứng từ cho nguồn trả nợ".
- Khoảng 522 hồ sơ đổi kết luận.

**Cần xác nhận:** đây là đổi luật kết luận.

### 2. Lịch trả gốc của dư nợ hiện hữu (Cao)

**Hiện trạng.** Theo từ điển dữ liệu, dòng chi dự báo chỉ gồm lãi vay, không gồm trả gốc. Cả 1.350 hồ sơ đều có dư nợ, tổng dư nợ có hồ sơ lên tới hơn 9 tỷ đồng. Hệ thống ngầm giả định dư nợ được gia hạn hoặc giải ngân lại trong suốt 26 tuần. Việc này đã ghi ở OPEN_QUESTIONS mục 2.

**Hậu quả.** Nếu một khoản vay cũ đến hạn trong 26 tuần mà không được gia hạn, số tiền cần bù bị tính thấp đúng bằng phần gốc đó.

**Đã sửa.** Mỗi khuyến nghị vay có thêm rủi ro: "Dự báo chỉ gồm lãi của dư nợ hiện hữu … chưa gồm trả gốc … Cần xác nhận lịch trả gốc với tổ chức cho vay". Kết luận không đổi.

**Đề xuất (chờ xác nhận):**
- Thêm trang tính "Lịch trả nợ" vào file Excel mẫu: tổ chức cho vay, ngày đến hạn, số gốc, có gia hạn tự động hay không.
- Phần gốc không gia hạn được cộng vào dòng chi.
- Cần migration nhập dữ liệu, đổi mẫu Excel và bộ kiểm tra file.

### 3. Tổng nghĩa vụ nợ sau khi vay (Cao)

**Hiện trạng.** Hệ thống chỉ xét khoản vay mới có tự trả được bằng một khoản thu hay không. Hệ thống không xét tổng dư nợ so với khả năng tạo tiền.

Trên 1.111 hồ sơ được khuyên vay, tỷ lệ (dư nợ hiện hữu + vay mới) / EBITDA 12 tháng như sau:

| Phân vị | Tỷ lệ |
|---|---|
| p10 | 0,9 lần |
| Trung vị | 1,96 lần |
| p90 | 4,11 lần |
| Cao nhất | 13,3 lần |

Có 119 hồ sơ trên 4 lần và 35 hồ sơ trên 6 lần.

**Cơ sở phản biện.** Khả năng tài chính để trả nợ (Thông tư 39/2016, Điều 7) được đánh giá trên toàn bộ nghĩa vụ của khách hàng, không chỉ khoản vay đang xét. Pháp luật Việt Nam không quy định ngưỡng nợ/EBITDA cho SME. Ngưỡng do chính sách tín dụng nội bộ từng ngân hàng đặt. Vì vậy hệ thống không tự đặt ngưỡng.

**Đã sửa.** Tab phương án có thêm mục "Nghĩa vụ nợ sau khi vay" gồm:
- dư nợ hiện hữu, vay mới, tổng dư nợ;
- tổng dư nợ / doanh thu 12 tháng;
- tổng dư nợ / EBITDA 12 tháng.

Kèm câu: ngưỡng chấp nhận do chính sách của ngân hàng quy định.

**Cần chuyên gia quản lý rủi ro:** có đặt ngưỡng cảnh báo hoặc ngưỡng chặn không, và ở mức nào. Khi có ngưỡng, hệ thống thêm điều kiện hoặc đổi kết luận.

### 4. Trợ lý AI và dữ liệu ra nước ngoài (Cao, tuân thủ)

**Hiện trạng.** Địa chỉ mặc định của dịch vụ AI là `dashscope-intl.aliyuncs.com` (máy chủ ở nước ngoài). Trước khi gửi, hệ thống che tên doanh nghiệp, tên đối tác, mã số thuế và số tài khoản. Số liệu tài chính vẫn được gửi. AI chỉ chạy khi có khóa; máy thử chưa có khóa.

**Cơ sở phản biện.**
- Luật Các tổ chức tín dụng 2024 (32/2024/QH15), Điều 13 về bảo mật thông tin: tổ chức tín dụng không được cung cấp thông tin khách hàng cho bên khác khi chưa có chấp thuận, trừ trường hợp luật cho phép.
- Luật Bảo vệ dữ liệu cá nhân 2025 (91/2025/QH15, hiệu lực 01/01/2026) và Nghị định 356/2025/NĐ-CP (thay Nghị định 13/2023) yêu cầu đánh giá tác động khi chuyển dữ liệu cá nhân ra nước ngoài, kể cả khi xử lý trên nền tảng đám mây ở nước ngoài.
- Số liệu của doanh nghiệp phần lớn không phải dữ liệu cá nhân, nhưng vẫn là thông tin khách hàng cần bảo mật. Nội dung câu hỏi của RM có thể chứa dữ liệu cá nhân mà bộ lọc không che hết.

**Đề xuất (chờ pháp chế):**
- Bỏ địa chỉ mặc định để AI chỉ chạy với dịch vụ được cấu hình rõ ràng. Ưu tiên mô hình chạy trong hạ tầng của ngân hàng hoặc tại Việt Nam.
- Ghi tên và nơi đặt máy chủ của bên xử lý vào chính sách dữ liệu.
- Lập hồ sơ đánh giá tác động trước khi bật.

### 5. Chính sách dữ liệu thiếu nội dung (Trung bình, tuân thủ)

**Hiện trạng.**
- Chính sách hiện có mục đích, loại dữ liệu, người được xem, cách xử lý, quyền rút đồng ý và bảo mật.
- Chính sách thiếu: thời gian lưu trữ, bên xử lý dữ liệu (dịch vụ AI, dịch vụ email), quyền yêu cầu xem, sửa và xóa, đầu mối liên hệ.
- Câu "Không chia sẻ dữ liệu cho bên thứ ba ngoài mục đích nêu trên" chưa nói tới dịch vụ AI và email bên ngoài.

**Đề xuất (chờ pháp chế):**
- Bổ sung các nội dung trên rồi tăng `POLICY_VERSION`.
- Doanh nghiệp đã đồng ý bản cũ được hỏi đồng ý lại.

### 6. Ngày nghỉ lễ (Trung bình)

**Hiện trạng.** Ngày giải ngân và ngày thu tính theo ngày lịch (DECISION_LOG). Tết Nguyên đán 2027 là thứ Bảy 06/02/2027; khu vực hành chính nghỉ 04–10/02/2027 theo thông báo của Bộ Nội vụ. 85 hồ sơ được khuyên vay có ngày nhận tiền hoặc ngày thu trả nợ rơi vào khoảng này. Trong khoảng đó ngân hàng và khách mua thường không chuyển tiền. Dữ liệu cũng không có thưởng Tết; `recommendation-logic.md` nói rõ luật tham chiếu chưa xử lý thưởng Tết.

**Đã sửa.**
- Thêm danh sách ngày nghỉ trong 26 tuần: 01/01, 04–10/02, 16/04 (Giỗ Tổ Hùng Vương, bổ sung ở vòng nghiệm thu), 30/04–01/05/2027. Căn cứ: Bộ luật Lao động 2019 Điều 112 và thông báo của Bộ Nội vụ.
- Khi ngày nhận tiền hoặc ngày thu rơi vào ngày nghỉ, khuyến nghị có thêm rủi ro, kèm gợi ý dùng phép thử tiền về trễ.
- Phép tính không đổi.

**Đề xuất (chờ xác nhận):**
- Đổi ngày giải ngân sang ngày làm việc. Việc này thay một lựa chọn đã ghi trong DECISION_LOG.
- Cho RM nhập thưởng Tết dự kiến như một khoản chi. Thưởng do doanh nghiệp tự quyết theo Bộ luật Lao động Điều 104, nên phải nhập theo từng hồ sơ, không được giả định.

### 7. Chi phí thật của chiết khấu trả sớm (Trung bình)

**Hiện trạng.** Biện pháp "xin khách trả sớm" tính chi phí bằng 2% giá trị hóa đơn, bất kể khách trả sớm bao nhiêu ngày. Quy ra năm theo công thức chi phí tín dụng thương mại, chiết khấu ÷ (1 − chiết khấu) × 365 ÷ số ngày:

| Chỉ tiêu | Chi phí năm tương đương |
|---|---|
| Trung vị | 14% |
| p90 | 41% |
| Cao nhất | 52% |

Mức này thường cao hơn lãi vay.

**Đánh giá.** Cách so tổng chi phí bằng đồng giữa biện pháp không vay và khoản vay vẫn đúng, vì cả hai cùng xử lý một khoản thiếu. Nhưng nhìn con số 2%, RM và doanh nghiệp dễ tưởng là rẻ.

**Đã sửa.** Bảng biện pháp không vay hiện thêm "≈ x%/năm, sớm n ngày", kèm công thức.

### 8. Lùi hạn trả nhà cung cấp tính 0 đồng (Trung bình)

**Hiện trạng.** Chi phí của biện pháp lùi hạn trả là 0. Trên thực tế có thể phát sinh:
- lãi phạt chậm trả theo hợp đồng (Luật Thương mại 2005 cho thỏa thuận phạt vi phạm);
- mất chiết khấu thanh toán sớm;
- nhà cung cấp ngừng giao hàng (khó khăn P12 trong dataset).

**Đã sửa.** Thêm lưu ý dưới bảng.

**Đề xuất:** cho RM nhập phí phạt hoặc chiết khấu bị mất cho từng hóa đơn, để biện pháp này được so đúng chi phí.

### 9. "Nhu cầu vốn" và hạn mức vốn lưu động (Trung bình)

**Hiện trạng.** Nhu cầu vốn = mức an toàn − số dư thấp nhất. Đây là số tiền cần bù thiếu hụt thanh khoản, như đề bài định nghĩa.

**Cơ sở phản biện.** Khi cấp hạn mức, ngân hàng thường xác định nhu cầu vốn lưu động theo vòng quay vốn lưu động trong năm (chi phí sản xuất kinh doanh ÷ số vòng quay), rồi trừ vốn chủ sở hữu và các nguồn khác. Hai con số khác nhau về bản chất. Doanh nghiệp có thể hiểu nhầm số tiền cần bù là hạn mức sẽ được cấp.

**Đề xuất (chờ xác nhận).**
- Giữ cách tính của đề bài. Trên trang doanh nghiệp, đổi nhãn thành "Số tiền cần bù thiếu hụt" và thêm một câu giải thích khác biệt với hạn mức.
- Nếu cần, hiện thêm số ngày thu tiền bình quân và số ngày trả tiền bình quân từ công nợ có sẵn.
- Dataset không có tồn kho nên không tính được trọn vòng quay tiền mặt.

### 10. Lợi ích ước tính (Trung bình)

**Hiện trạng.** Lợi nhuận gộp giữ được = thiếu hụt ÷ (1 − biên gộp) × biên gộp. Công thức giả định toàn bộ số tiền thiếu dùng để mua hàng bán ra ở biên gộp bình quân. `business-context.md` chỉ tính lợi ích cho hồ sơ có doanh thu gắn với khoản chi cụ thể (đơn hàng, lô hàng, công nợ). Thiếu hụt do trả lương hoặc trả nợ cũ thì không tạo ra doanh thu.

**Đề xuất (chờ xác nhận):** chỉ tính lợi ích khi khoản chi gây thiếu gắn với hợp đồng hoặc đơn hàng đã ký (`chi_phi_don_hang_vnd`, `sales_orders`). Các trường hợp khác ghi "Không ước tính được".

### 11. Phương án phủ 45–70% nhu cầu (Trung bình)

Đã nêu ở `DE_XUAT_TINH_NANG.md` và OPEN_QUESTIONS. Luật tham chiếu cho "vay một phần, bù bằng vốn chủ"; hệ thống kết luận "Không nên vay". Các ngưỡng 70% và 45% lấy từ luật tham chiếu của dataset, không phải quy định pháp luật.

### 12. Ngưỡng gợi ý tự đặt (Thấp)

Mục "dấu hiệu" dùng các ngưỡng không có nguồn chính thức:
- 1,5 lần trung vị cho chi bất thường và cho khoản thu lớn;
- 40% cho tập trung phải thu vào một khách;
- 10% hạn mức còn lại.

Các ngưỡng này chỉ tạo gợi ý để RM xác minh, không vào kết luận. Riêng ngưỡng 1,5 lần còn quyết định khoản nào thành nguồn trả nợ, nên liên quan mục 1. Cần chuyên gia xác nhận hoặc thay bằng ngưỡng theo chính sách.

## Thay đổi đã làm trong lượt này

| Nơi | Thay đổi |
|---|---|
| `backend/app/domain/recommend.py` | `ENGINE_VERSION` thành 1.1.0. Thêm `HOLIDAYS`, `holiday()`, `trade_credit_cost()`. Rủi ro ngày nghỉ và dư nợ hiện hữu trong `loan_conditions`. `debt_metrics` trong khuyến nghị vay. `annual_cost`, `days_earlier` trong biện pháp không vay |
| `frontend/js/case.js` | Mục "Nghĩa vụ nợ sau khi vay"; chi phí năm của chiết khấu trả sớm; lưu ý về lùi hạn trả |
| `backend/tests/test_domain.py` | Kiểm thử công thức chi phí năm, ngày nghỉ, chỉ số nợ, rủi ro theo từng phương án |
| `backend/app/services/advice.py`, `frontend/js/advice.js` | Vòng 2: bản tư vấn mang `debt_metrics` và rủi ro của đúng phương án được chọn; trang duyệt và trang doanh nghiệp hiện mục "Nghĩa vụ nợ sau khi vay" |
| `backend/tests/test_api.py` | Bản tư vấn theo phương án đứng đầu và theo phương án khác đều có đủ rủi ro và chỉ số nợ |

Kết luận của 1.350 hồ sơ không đổi: 1.111 "Nên vay, kèm điều kiện", 120 "Không cần vốn", 117 "Không nên vay", 2 "Chỉ thiếu tiền dự phòng".

## Vòng 2: rà soát phần lõi và kiểm soát nội bộ

| # | Nội dung kiểm tra | Kết quả |
|---|---|---|
| 13 | Số ngày tính lãi | Đạt. `days = ngày trả − ngày giải ngân`: không tính ngày đầu, có tính ngày cuối, đúng Thông tư 14/2017 |
| 14 | Phí trừ trước khi giải ngân | Đạt. Số vay được nâng lên `nhu cầu ÷ (1 − phí)` để tiền nhận thực đủ nhu cầu. Lãi tính trên số vay gộp |
| 15 | Hạn mức ứng trước | Đạt. Bằng min(trần sản phẩm, giá trị nguồn × tỷ lệ ứng); vay tín chấp tuần hoàn có thêm trần riêng |
| 16 | Nhóm nợ CIC | Đạt. Nhận nhóm 1–5 theo Thông tư 31/2024 và so với trần nhóm nợ của từng sản phẩm. Thiếu dữ liệu thì để "cần xác minh", không coi là đạt |
| 17 | Bốn mắt (người soạn ≠ người duyệt) | Đạt. Kiểm ở backend; `allow_self_review` mặc định tắt; khi bật thì nhật ký vẫn ghi `self_review` |
| 18 | Người duyệt không thấy nghĩa vụ nợ | **Đã sửa**, xem dưới |
| 19 | Chọn phương án khác phương án đứng đầu thì bản tư vấn mất danh sách rủi ro | **Đã sửa**, xem dưới |
| 20 | Mục đích sử dụng vốn | Chờ xác nhận, xem dưới |
| 21 | Thiếu bảng cân đối kế toán | Giới hạn dữ liệu, xem dưới |

### 18. Người duyệt không thấy nghĩa vụ nợ (Cao, kiểm soát nội bộ)

**Hiện trạng.** Ở vòng 1, chỉ số nợ chỉ hiện trên tab phương án của RM phụ trách. Bản tư vấn là ảnh chụp mà người duyệt đọc và doanh nghiệp nhận, nhưng không mang chỉ số này. Người kiểm soát vì vậy duyệt mà không thấy đòn bẩy.

**Đã sửa.**
- Bản tư vấn có `debt_metrics`, tính theo đúng phương án RM chọn: dư nợ hiện hữu, vay mới, tổng dư nợ, và tỷ lệ so với doanh thu và EBITDA.
- Mục này hiện ở cả trang duyệt lẫn trang doanh nghiệp, vì đây là số liệu của chính doanh nghiệp.

### 19. Rủi ro của phương án được chọn (Cao, kiểm soát nội bộ)

**Hiện trạng.** Khi RM chọn phương án khác phương án đứng đầu (có ghi lý do), `risks` của bản tư vấn bị đặt rỗng. Người duyệt và doanh nghiệp không thấy rủi ro tiền về trễ, ngày nghỉ hay dư nợ cũ của phương án thực sự được đề xuất. Đây chính là trường hợp cần kiểm soát chặt nhất.

**Đã sửa.**
- Mỗi phương án hợp lệ có `risks` riêng.
- Hàm tính rủi ro có chế độ không ghi vào kết quả chung, nên không làm sai `first_breach` và mã dẫn chứng của phương án đứng đầu.
- Bản tư vấn lấy đúng rủi ro của phương án được chọn.

### 20. Mục đích sử dụng vốn (Trung bình, tuân thủ)

Thông tư 39/2016 có danh mục nhu cầu vốn không được cho vay, trong đó có cho vay để trả nợ khoản vay tại chính tổ chức tín dụng, kèm các ngoại lệ do văn bản sửa đổi quy định.

Phần thiếu hụt có thể đến từ khoản chi lãi vay hoặc trả nợ cũ, vì nguyên nhân thiếu tiền có ghi nhóm "lãi vay". Hệ thống chưa nhắc RM kiểm tra mục đích này.

**Đề xuất:** khi nguyên nhân thiếu tiền chính là nghĩa vụ nợ, thêm điều kiện "Xác nhận mục đích sử dụng vốn không thuộc danh mục không được cho vay". Cần pháp chế xác nhận số điều khoản theo bản hợp nhất hiện hành trước khi đưa câu chữ vào sản phẩm.

### 21. Thiếu bảng cân đối kế toán (giới hạn dữ liệu)

Dataset chỉ có dòng tiền, công nợ và kết quả kinh doanh theo tháng. Không có vốn chủ sở hữu, hàng tồn kho, tài sản ngắn hạn hay nợ ngắn hạn. Vì vậy hệ thống không tính được:
- nhu cầu vốn lưu động theo vòng quay;
- hệ số thanh toán hiện hành;
- tỷ lệ vốn tự có tham gia phương án.

Đây là các chỉ tiêu ngân hàng thường dùng khi xác định hạn mức. Muốn có thì phải thêm trang tính vào file Excel mẫu, cùng quyết định với mục 2.

## Văn bản tham chiếu

| Văn bản | Dùng cho | Ghi chú |
|---|---|---|
| Thông tư 14/2017/TT-NHNN về phương pháp tính lãi | Lãi theo năm 365 ngày; thời hạn tính lãi từ ngày tiếp theo ngày giải ngân đến hết ngày trả | Hệ thống đã đúng |
| Thông tư 39/2016/TT-NHNN về hoạt động cho vay, hợp nhất 21/VBHN-NHNN; sửa đổi bởi Thông tư 12/2024/TT-NHNN và các thông tư sau | Điều kiện vay: phương án khả thi, khả năng tài chính trả nợ | Có văn bản sửa đổi năm 2025–2026 chưa đọc được toàn văn; pháp chế cần đối chiếu bản hợp nhất mới nhất |
| Thông tư 31/2024/TT-NHNN về phân loại tài sản có, sửa đổi bởi Thông tư 37/2025/TT-NHNN | Nhóm nợ 1–5 dùng trong điều kiện CIC | Thay Thông tư 11/2021 |
| Luật Các tổ chức tín dụng 2024 (32/2024/QH15), Điều 13 | Bảo mật thông tin khách hàng | |
| Luật Bảo vệ dữ liệu cá nhân 2025 (91/2025/QH15) và Nghị định 356/2025/NĐ-CP | Đồng ý, chuyển dữ liệu ra nước ngoài | Thay Nghị định 13/2023 |
| Bộ luật Lao động 2019, Điều 104 và Điều 112 | Thưởng; ngày nghỉ lễ, Tết | |
| Thông báo lịch nghỉ Tết Âm lịch 2027 của Bộ Nội vụ | Nghỉ 04–10/02/2027 | Đọc qua báo chí, chưa đọc bản gốc |
| `business-context.md`, `recommendation-logic.md` của dataset | Luật tham chiếu, ngưỡng 70%/45%, mức an toàn | Ràng buộc của đề bài |

## Cần chuyên gia con người xác nhận

1. **Rủi ro tín dụng:**
   - Có đổi kết luận khi nguồn trả nợ chỉ có trong dự báo không (mục 1)?
   - Ngưỡng nợ/EBITDA (mục 3).
   - Phương án 45–70% (mục 11).
   - Các ngưỡng gợi ý (mục 12).
2. **Pháp chế:**
   - Dùng dịch vụ AI ở nước ngoài (mục 4).
   - Nội dung chính sách dữ liệu và việc hỏi đồng ý lại (mục 5).
   - Bản hợp nhất mới nhất của Thông tư 39/2016.
3. **Nghiệp vụ, Product Owner:**
   - Lịch trả gốc trong file Excel (mục 2).
   - Ngày làm việc và thưởng Tết (mục 6).
   - Phí lùi hạn trả (mục 8).
   - Nhãn "Số tiền cần bù thiếu hụt" (mục 9).
   - Cách tính lợi ích (mục 10).
