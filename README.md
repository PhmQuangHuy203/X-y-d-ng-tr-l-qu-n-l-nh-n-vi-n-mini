# Employee Manager — Ứng dụng quản lý nhân viên

Chương trình dòng lệnh (menu) quản lý danh sách nhân viên, viết bằng Python thuần
(chỉ dùng thư viện chuẩn). Dữ liệu được lưu vào file JSON nên tắt chương trình không mất.

## Yêu cầu

- Python **3.8** trở lên (đã thử với Python 3.12). Không cần cài thêm thư viện nào.

## Cách chạy

Mở terminal **trong thư mục `employee-manager`**:

```bash
python main.py
```

Chương trình tự dùng UTF-8 khi in/nhập, nên tiếng Việt hiển thị đúng kể cả khi
chuyển output ra file (`python main.py > log.txt`) hoặc dùng pipe.

Lần chạy đầu tiên, chương trình tự tạo `data/employees.json` với 4 nhân viên mẫu.

Dùng file dữ liệu khác (ví dụ để thử nghiệm, không đụng dữ liệu thật):

```bash
python main.py --data thu_nghiem.json
```

## Chức năng

| Phím | Chức năng | Ghi chú |
|---|---|---|
| 1 | Thêm nhân viên | Gợi ý sẵn mã tiếp theo (Enter để dùng); nhập sai thì nhập lại |
| 2 | Hiển thị danh sách | Dạng bảng, tên dài bị cắt bằng `…` để giữ thẳng cột |
| 3 | Tìm theo tên | Không phân biệt hoa thường, khớp một phần tên. Gõ **không dấu** (`nguyen`) thì khớp cả "Nguyễn"; gõ có dấu thì so đúng dấu |
| 4 | Lọc theo phòng ban | Chọn số thứ tự hoặc gõ tên phòng; phòng ban xếp theo bảng chữ cái tiếng Việt |
| 5 | Sửa thông tin | Enter để giữ giá trị cũ; không đổi được mã NV |
| 6 | Xóa nhân viên | Hỏi xác nhận `c/k` trước khi xóa |
| 7 | Sắp xếp theo lương | Giảm dần hoặc tăng dần |
| 8 | Thống kê | Tổng số NV, tổng/TB/min/max lương, theo từng phòng ban |
| 0 | Thoát | Ctrl+C / Ctrl+D cũng thoát gọn, không mất dữ liệu đã lưu |

Mọi thay đổi (thêm/sửa/xóa) được **lưu ngay** vào file. Nếu lưu thất bại
(file bị khóa, đĩa đầy, bấm Ctrl+C đúng lúc đang lưu...) thao tác được hoàn tác
để màn hình luôn khớp với file.

## Quy tắc dữ liệu

| Trường | Quy tắc | Ví dụ |
|---|---|---|
| Mã NV | `NV` + 3 chữ số, không trùng, tự viết hoa | `nv007` → `NV007` |
| Họ tên, Phòng ban, Chức vụ | Không để trống, tự bỏ khoảng trắng thừa, chuẩn hóa Unicode (NFC) | `  Lê   Na ` → `Lê Na` |
| Lương (VNĐ) | Số nguyên dương, tối đa 10 tỷ; được dùng dấu phân cách hàng nghìn | `15000000`, `15.000.000` |
| Email | Đúng định dạng, tự chuyển chữ thường | `An@CongTy.vn` → `an@congty.vn` |

## Kết quả mẫu

Chọn `2` (Hiển thị danh sách) với dữ liệu mẫu:

```
=======================================================================================================
                                          DANH SÁCH NHÂN VIÊN
=======================================================================================================
Mã NV  Họ tên                 Phòng ban      Chức vụ                     Lương Email
-------------------------------------------------------------------------------------------------------
NV001  Nguyễn Văn An          Kỹ thuật       Trưởng nhóm          25.000.000 đ an.nguyen@congty.vn
NV002  Trần Thị Bình          Kế toán        Kế toán viên         14.000.000 đ binh.tran@congty.vn
NV003  Lê Minh Châu           Kỹ thuật       Lập trình viên       18.000.000 đ chau.le@congty.vn
NV004  Phạm Thu Dung          Nhân sự        Chuyên viên          12.000.000 đ dung.pham@congty.vn
-------------------------------------------------------------------------------------------------------
Tổng: 4 nhân viên
```

Chọn `8` (Thống kê):

```
  Tổng số nhân viên : 4
  Tổng quỹ lương    : 69.000.000 đ
  Lương trung bình  : 17.250.000 đ
  Lương thấp nhất   : 12.000.000 đ
  Lương cao nhất    : 25.000.000 đ

  Phòng ban        Số NV           Tổng lương           Lương TB
  --------------------------------------------------------------
  Kế toán              1         14.000.000 đ       14.000.000 đ
  Kỹ thuật             2         43.000.000 đ       21.500.000 đ
  Nhân sự              1         12.000.000 đ       12.000.000 đ
```

## Cấu trúc dự án

```
employee-manager/
├── main.py                  # Điểm chạy: tham số --data, UTF-8, khởi tạo, Ctrl+C
├── employee_manager/
│   ├── validators.py        # Kiểm tra & chuẩn hóa từng trường
│   ├── models.py            # Lớp Employee (bất biến)
│   ├── repository.py        # Lưu trong bộ nhớ + đọc/ghi JSON an toàn
│   ├── services.py          # Nghiệp vụ: thêm/sửa/xóa/tìm/lọc/sắp xếp/thống kê
│   └── cli.py               # Menu, nhập liệu, in bảng (nơi duy nhất dùng input/print)
├── tests/                   # Kiểm thử unittest cho từng module
├── data/employees.json      # Dữ liệu (tự tạo lần chạy đầu)
├── KE_HOACH_PHAT_TRIEN.md   # Phân tích, thiết kế, kế hoạch theo giai đoạn
└── README.md
```

Chiều phụ thuộc (mũi tên = "import"), một chiều, không vòng:

```
main → cli → services → repository → models → validators
        └──────────────→ validators   (kiểm tra từng ô ngay khi nhập)
```

## Chạy kiểm thử

Trong thư mục `employee-manager`:

```bash
python -m unittest discover -s tests -t . -v
```

Kiểm thử chỉ ghi vào thư mục tạm, không đụng tới `data/employees.json`.

## Xử lý sự cố

- **"File dữ liệu bị hỏng"**: chương trình **không ghi đè** file. Hãy sửa file JSON,
  hoặc đổi tên/di chuyển nó đi để chương trình tạo lại dữ liệu mẫu.
- **"Không đọc được file ... kiểm tra đường dẫn --data"**: đường dẫn trỏ vào thư mục,
  hoặc không có quyền đọc/ghi.
- **Mã thoát**: `0` bình thường, `1` lỗi dữ liệu, `130` bị dừng bằng Ctrl+C.
