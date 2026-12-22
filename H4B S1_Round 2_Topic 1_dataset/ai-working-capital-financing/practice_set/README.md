# Tập luyện tập — Chủ đề 1

50 hồ sơ lấy từ bộ dữ liệu công khai, không gồm các hồ sơ bắt buộc trình diễn (SME0009, SME1091, SME0007). Dùng để đội tự kiểm tra logic. Không nộp file này và không có chấm tự động.

`practice_t1_cashflow.csv`: số dư tham chiếu theo cách tính ở Phụ lục A của đề bài.

| Cột | Ý nghĩa |
|---|---|
| `case_id` | Hồ sơ |
| `so_du_thap_nhat_vnd` | Số dư dự báo thấp nhất trong 26 tuần, B(k) nhỏ nhất |
| `tuan_so_du_thap_nhat` | Tuần đầu tiên đạt số dư thấp nhất |
| `tuan_am_dau_tien` | Tuần đầu tiên B(k) < 0; để trống nếu không âm |

`practice_t1_eligibility.csv`: kết quả đủ điều kiện theo các điều kiện ràng buộc ở Phụ lục A của đề bài, cho mọi sản phẩm trong phạm vi tư vấn của hồ sơ.

| Cột | Ý nghĩa |
|---|---|
| `case_id`, `ma_san_pham` | Hồ sơ và sản phẩm |
| `phu_hop` | `1` nếu không vướng điều kiện nào, `0` nếu vướng |
| `ly_do` | Điều kiện vướng đầu tiên |

Hạn mức và thời hạn vay không nằm trong các kết quả này vì chúng phụ thuộc nhu cầu vốn do đội tự tính.
