# Kế hoạch phát triển — Ứng dụng quản lý nhân viên

Tài liệu này ghi lại phần phân tích, thiết kế và kế hoạch đã được phê duyệt
trước khi viết code. Cập nhật cột "Trạng thái" sau mỗi giai đoạn.

## 1. Phân tích yêu cầu

**Mục tiêu:** chương trình dòng lệnh (menu) quản lý danh sách nhân viên,
chỉ dùng thư viện chuẩn của Python, không dùng database.
Dữ liệu được lưu vào file JSON để không mất khi tắt chương trình.

### Thông tin nhân viên

| Trường | Ví dụ | Ràng buộc |
|---|---|---|
| Mã NV | `NV001` | Không trùng, tự viết hoa, dạng `NV` + 3 chữ số |
| Họ tên | Nguyễn Văn An | Không được để trống |
| Phòng ban | Kỹ thuật | Không được để trống |
| Chức vụ | Lập trình viên | Không được để trống |
| Lương (VNĐ) | 15000000 | Số nguyên, lớn hơn 0 |
| Email | an@congty.vn | Đúng định dạng email |

### Chức năng

1. Thêm nhân viên
2. Hiển thị danh sách (dạng bảng)
3. Tìm theo tên (không phân biệt hoa thường)
4. Lọc theo phòng ban
5. Sửa thông tin (Enter để giữ giá trị cũ)
6. Xóa nhân viên (có xác nhận)
7. Sắp xếp theo lương
8. Thống kê: tổng số NV, tổng quỹ lương, lương trung bình, số NV theo phòng ban
9. Lưu / đọc dữ liệu từ file JSON

### Yêu cầu phi chức năng

- Nhập sai thì báo lỗi và cho nhập lại, chương trình không dừng.
- Ctrl+C / hết dữ liệu vào (EOF) thì thoát gọn, không in traceback.
- Tách lớp: phần xử lý dữ liệu không gọi `input` / `print`.
- Kiểm thử bằng `unittest` (có sẵn, không cần cài thêm).

## 2. Cấu trúc thư mục

```
employee-manager/
├── KE_HOACH_PHAT_TRIEN.md   # Tài liệu này
├── main.py                  # Điểm chạy chương trình
├── employee_manager/        # Package chứa logic
│   ├── __init__.py
│   ├── models.py            # Lớp Employee (dataclass), chuyển đổi dict
│   ├── validators.py        # Kiểm tra mã NV, tên, lương, email
│   ├── repository.py        # Lưu trong bộ nhớ + đọc/ghi file JSON
│   ├── services.py          # Nghiệp vụ: thêm, sửa, xóa, tìm, lọc, sắp xếp, thống kê
│   └── cli.py               # Menu, nhập liệu, in bảng (chỉ nơi này dùng input/print)
├── tests/
│   ├── test_validators.py
│   ├── test_models.py
│   ├── test_repository.py   # Dùng thư mục tạm, không đụng file dữ liệu thật
│   ├── test_services.py
│   └── test_cli.py          # Chạy menu với input giả lập
├── data/
│   └── employees.json       # Tự tạo lần chạy đầu, có dữ liệu mẫu
└── README.md
```

Chiều phụ thuộc (mũi tên = "import", một chiều, không vòng):

```
main → cli → services → repository → models → validators
        └──────────────→ validators   (kiểm tra từng ô ngay khi nhập)
```

## 3. Kế hoạch theo giai đoạn

Mỗi giai đoạn xong sẽ dừng lại báo cáo, chờ phê duyệt rồi mới làm tiếp.

| GĐ | Nội dung | Kiểm tra | Trạng thái |
|---|---|---|---|
| 1 | `models.py`, `validators.py` | `test_validators.py`, `test_models.py` | ✅ Xong |
| 2 | `repository.py` (JSON) | `test_repository.py`: lưu/đọc lại, file hỏng, file không tồn tại | ✅ Xong — đã sửa theo review (42 test đạt) |
| 3 | `services.py` | `test_services.py`: trùng mã, tìm, lọc, sắp xếp, thống kê | ✅ Xong — lỗi review sửa ở GĐ6 |
| 4 | `cli.py`, `main.py` | Chạy với input giả lập: nhập sai, Ctrl+C, thoát | ✅ Xong (thêm `test_cli.py`, 78 test đạt) |
| 5 | `README.md` | Đối chiếu kết quả mẫu với kết quả chạy thật | ✅ Xong (kết quả mẫu khớp) |
| 6 | Kiểm tra toàn bộ | Chạy toàn bộ test + subagent `python-reviewer` | ✅ Xong — sửa 15 lỗi review, 106 test đạt |

## 4. Công cụ sử dụng

- **Subagent `python-reviewer`**: review sau các giai đoạn quan trọng và toàn bộ ở GĐ6 (chỉ đọc, không sửa).
- **Skill `/code-review`**: người dùng có thể gõ ở GĐ6 để tìm bug thêm một lượt.
- Chạy test: `python -m unittest discover -s tests -t . -v` (trong thư mục `employee-manager`).

## 5. Nguyên tắc an toàn dữ liệu

- Không xóa / ghi đè file có sẵn khi chưa hỏi người dùng.
- Test chỉ ghi vào thư mục tạm.
- Chỉ commit khi người dùng yêu cầu.
