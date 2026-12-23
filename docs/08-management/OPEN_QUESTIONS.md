# Câu hỏi còn mở

## Hỏi ban tổ chức

1. Nhật ký giải đáp chưa có trong thư mục. Nếu có, nó được ưu tiên hơn cách làm hiện tại.
2. Dòng chi dự báo ghi rõ có lãi vay, không nhắc nợ gốc. Hiện không cộng thêm nợ gốc. Nếu thực tế chưa gồm, nhu cầu vốn đang bị tính thấp.
3. ~~Khi một sản phẩm trượt nhiều điều kiện, lý do nào ghi trước?~~ Đã suy ra từ tập luyện tập (23/12/2026): doanh thu sàn đang giữ xét ngay sau phạm vi và đối tượng; vay tuần hoàn trượt điều kiện 10 ghi nhãn "Không có nguồn tài trợ phù hợp với sản phẩm". Nay khớp 684/684. Nếu nhật ký giải đáp nói khác thì đổi lại.
4. Thời gian giải ngân tính theo ngày lịch hay ngày làm việc?

## VietHung quyết

0. Phương án chỉ phủ 45–70% nhu cầu (4 hồ sơ): giữ "Không nên vay" hay thêm kết luận "Vay một phần, bù bằng vốn chủ" như luật tham chiếu? Xem `docs/01-product/DE_XUAT_TINH_NANG.md`.

1. Khi khách rút đồng ý, RM có còn được xem dữ liệu gốc không, và giữ bao lâu?
2. Mức chiết khấu 2% và thời gian lùi 30 ngày có hợp lý làm giá trị ban đầu không?
3. Lợi ích ước tính giả định phần tiền thiếu dùng để mua hàng bán ra ở biên lợi nhuận hiện tại. Có nên hiện cho RM không?
4. Nguồn trả nợ chỉ có trong dự báo (522/1.111 hồ sơ được khuyên vay): giữ "Nên vay, kèm điều kiện" hay đổi thành "Cần xác minh nguồn trả nợ"? Xem `docs/01-product/PHAN_BIEN_NGHIEP_VU.md` mục 1.
5. Ngưỡng tổng dư nợ/EBITDA: hiện chỉ hiển thị, không chặn (119 hồ sơ trên 4 lần). Cần quản lý rủi ro đặt ngưỡng nếu muốn dùng.
6. Thêm lịch trả gốc dư nợ hiện hữu và thưởng Tết vào file Excel mẫu?
8. Độ nhạy của kết luận (rà soát 23/12/2026): dòng thu thấp hơn dự báo 1% làm đổi 6,3% kết luận của dataset, 5% làm đổi 45,7% (gần như toàn bộ từ "Nên vay, kèm điều kiện" sang "Không nên vay"). Hệ thống chỉ hiển thị cho RM và người duyệt. Có cần đặt mức dự phòng sai số dự báo, hoặc yêu cầu thêm điều kiện khi kết luận đổi ở mức dưới 5%? Cần quản lý rủi ro quyết.
7. Dịch vụ AI mặc định đặt ở nước ngoài: cần pháp chế xác nhận trước khi bật (Luật TCTD 2024 Điều 13, Luật BVDLCN 2025, NĐ 356/2025).

## Giới hạn cần biết

- File gốc đề bài không có trong thư mục; luật Phụ lục A lấy từ nội dung được chuyển qua dự án.
- Dataset chốt số liệu 03/12/2026, nên một số ngày nhận tiền đề xuất đã qua so với hôm nay. Hệ thống tính theo ngày chốt và chỉ nhắc khi số liệu cũ quá 30 ngày.
- Trễ vài ngày trong cùng một tuần có thể gây thiếu tiền đúng ngày trả nợ mà phép thử theo tuần không thấy.

## Tư vấn trực tuyến (23/12/2026)

- **Thời hạn phản hồi (SLA) và giờ làm việc:** hệ thống đo thời gian tiếp nhận và phản hồi nhưng không hứa thời hạn với khách. Đơn vị vận hành cần chốt SLA trước khi ghi lên giao diện.
- **Quy trình khiếu nại:** hệ thống đánh dấu và ưu tiên khiếu nại, nhưng chưa có luồng báo cáo theo quy định xử lý khiếu nại của ngân hàng. Cần pháp chế và đơn vị chăm sóc khách hàng xác nhận.
- **Thời hạn lưu tin nhắn và tệp đính kèm:** hiện lưu vô thời hạn trong cơ sở dữ liệu. Cần chính sách lưu trữ.
- **Quét mã độc tệp đính kèm:** hiện chỉ kiểm định dạng và chữ ký đầu file. Triển khai thật cần quét mã độc trước khi RM mở.

