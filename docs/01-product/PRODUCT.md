# Sản phẩm

## Ai dùng, để làm gì

| Vai trò | Việc làm được |
|---|---|
| RM | Tạo hồ sơ, ghi nhận đồng ý, nhập Excel, đánh giá, thử tiền về trễ, hỏi AI, soạn, trình và công bố tư vấn. Kiêm người duyệt: duyệt, yêu cầu sửa hoặc từ chối bản của RM khác cùng phụ trách hồ sơ |
| Người duyệt (vai trò cũ) | Chỉ còn cho tài khoản đã tạo trước đây. Tài khoản mới không cấp vai trò này |
| SME | Đọc bản tư vấn đã công bố của chính mình |
| Quản trị | Cấp và khóa tài khoản, phân công hồ sơ, nạp dataset, xem nhật ký. Không xem nội dung hồ sơ |

## Chín chức năng chính

1. Hồ sơ khách hàng và nhập dữ liệu.
2. Đồng ý sử dụng dữ liệu, có hạn và rút lại được.
3. Dự báo số dư 26 tuần, chỉ ra tuần âm và dấu hiệu gây thiếu.
4. Tính nhu cầu vốn gồm tiền dự phòng.
5. So sánh sản phẩm vay và biện pháp không cần vay.
6. Kiểm tra khoản thu dùng để trả nợ về trễ.
7. Trợ lý AI giải thích bằng số liệu đã kiểm chứng (cần khóa API).
8. Soạn, trình, duyệt và công bố tư vấn.
9. Trang đọc tư vấn cho SME.

Kèm theo: đăng nhập, quản trị, nhật ký.

## Cách tính

- Số dư tuần = số dư trước + thu - chi. Tuần 1 bắt đầu từ ngày chốt số liệu.
- Mức an toàn = số lớn hơn giữa 30 triệu đồng và 14 ngày chi phí vận hành.
- Nhu cầu = mức an toàn trừ số dư thấp nhất, làm tròn lên triệu đồng.
- Sản phẩm phải qua mười điều kiện của Phụ lục A: đạt, không đạt hoặc cần xác minh.
- Thứ tự phương án: đủ tiền, kịp ngày, có nguồn trả nợ, rồi tổng lãi và phí thấp nhất.
- Lãi suất mặc định là mức trần trong danh mục; RM nhập báo giá thật thì dùng báo giá.

## Các kết luận

Không cần vốn; chỉ thiếu tiền dự phòng; xử lý không cần vay; nên vay; nên vay kèm điều kiện; không nên vay; chưa đủ dữ liệu. Không kết luận nào có nghĩa là khoản vay đã được duyệt.

"Không nên vay" luôn kèm việc nên làm thay: xử lý nợ quá hạn (nếu có), vốn chủ đủ bù thiếu thật, mức cải thiện EBITDA mỗi tháng để hòa vốn (nếu đang lỗ), thu hồi phải thu quá hạn, đàm phán điều khoản với đối tác. Mỗi kết luận kèm độ nhạy theo mức dòng thu thấp hơn dự báo 1–20%.
