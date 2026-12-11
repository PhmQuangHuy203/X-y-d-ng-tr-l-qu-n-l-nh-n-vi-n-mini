"""Giao diện dòng lệnh (menu) — nơi DUY NHẤT gọi input() / print().

Mọi nghiệp vụ đều gọi qua EmployeeService; validators chỉ được dùng để
kiểm tra từng ô nhập ngay khi gõ (báo lỗi và cho nhập lại tại chỗ).
"""

from employee_manager import validators
from employee_manager.models import FIELD_LABELS
from employee_manager.repository import RepositoryError
from employee_manager.services import ServiceError

# (tên trường, tiêu đề cột, độ rộng)
COLUMNS = [
    ("emp_id", "Mã NV", 6),
    ("name", "Họ tên", 22),
    ("department", "Phòng ban", 14),
    ("position", "Chức vụ", 16),
    ("salary", "Lương", 16),  # vừa mức trần "10.000.000.000 đ"
    ("email", "Email", 24),
]
LINE_WIDTH = sum(width for *_, width in COLUMNS) + len(COLUMNS) - 1  # cột + dấu cách
# Trường có thể sửa và hàm kiểm tra tương ứng
EDITABLE_FIELDS = [
    ("name", lambda v: validators.validate_text(v, FIELD_LABELS["name"])),
    ("department", lambda v: validators.validate_text(v, FIELD_LABELS["department"])),
    ("position", lambda v: validators.validate_text(v, FIELD_LABELS["position"])),
    ("salary", validators.validate_salary),
    ("email", validators.validate_email),
]


# ---------- Định dạng hiển thị ----------

def format_money(amount):
    """15000000 -> '15.000.000 đ' (số thực được làm tròn)."""
    return f"{round(amount):,} đ".replace(",", ".")


def fit(text, width):
    """Cắt chuỗi cho vừa cột (thêm '…').

    Dữ liệu đã được chuẩn NFC khi nhập nên mỗi chữ tiếng Việt có dấu chiếm 1 ô.
    """
    text = str(text)
    return text if len(text) <= width else text[: width - 1] + "…"


def print_title(title):
    print()
    print("=" * LINE_WIDTH)
    print(title.center(LINE_WIDTH))
    print("=" * LINE_WIDTH)


def print_table(employees):
    """In danh sách nhân viên dạng bảng."""
    if not employees:
        print("(Không có nhân viên nào)")
        return
    header = " ".join(
        f"{label:>{width}}" if field == "salary" else f"{label:<{width}}"
        for field, label, width in COLUMNS
    )
    print(header)
    print("-" * LINE_WIDTH)
    for emp in employees:
        cells = []
        for field, _, width in COLUMNS:
            if field == "salary":
                cells.append(f"{format_money(emp.salary):>{width}}")
            else:
                cells.append(f"{fit(getattr(emp, field), width):<{width}}")
        print(" ".join(cells))
    print("-" * LINE_WIDTH)
    print(f"Tổng: {len(employees)} nhân viên")


def print_employee(emp):
    """In chi tiết một nhân viên, mỗi trường một dòng."""
    for field, label in FIELD_LABELS.items():
        value = format_money(emp.salary) if field == "salary" else getattr(emp, field)
        print(f"  {label:<10}: {value}")


# ---------- Nhập liệu ----------

def ask(prompt, validate, allow_empty=False):
    """Hỏi tới khi nhập hợp lệ. allow_empty=True: Enter trả về None (giữ nguyên)."""
    while True:
        raw = input(prompt)
        if allow_empty and not raw.strip():
            return None
        try:
            return validate(raw)
        except ValueError as e:
            print(f"  ⚠ {e}")


def ask_existing_id(service):
    """Hỏi mã NV đang tồn tại; Enter để hủy (trả về None)."""
    while True:
        raw = input("Nhập mã nhân viên (Enter để hủy): ").strip()
        if not raw:
            return None
        if service.exists(raw):
            return validators.normalize_id(raw)
        print(f"  ⚠ Không tìm thấy nhân viên có mã {validators.normalize_id(raw)}.")


def confirm(prompt):
    """Hỏi c/k cho tới khi trả lời hợp lệ."""
    while True:
        answer = input(f"{prompt} (c/k): ").strip().lower()
        if answer in ("c", "có", "co", "y"):
            return True
        if answer in ("k", "không", "khong", "n"):
            return False
        print("  ⚠ Vui lòng nhập 'c' hoặc 'k'.")


# ---------- Các chức năng menu ----------

def menu_add(service):
    """Thêm nhân viên mới (gợi ý mã tiếp theo)."""
    print_title("THÊM NHÂN VIÊN")
    suggested = service.next_employee_id()

    def validate_new_id(raw):
        emp_id = validators.validate_employee_id(raw.strip() or suggested or "")
        if service.exists(emp_id):
            raise ValueError(f"Mã nhân viên {emp_id} đã tồn tại.")
        return emp_id

    hint = f" (Enter = {suggested})" if suggested else ""
    data = {"emp_id": ask(f"Mã NV{hint}: ", validate_new_id)}
    for field, validate in EDITABLE_FIELDS:
        data[field] = ask(f"{FIELD_LABELS[field]}: ", validate)

    emp = service.add_employee(**data)
    print(f"✔ Đã thêm nhân viên {emp.emp_id} - {emp.name}.")


def menu_list(service):
    """Hiển thị toàn bộ danh sách."""
    print_title("DANH SÁCH NHÂN VIÊN")
    print_table(service.list_employees())


def menu_search(service):
    """Tìm nhân viên theo tên."""
    print_title("TÌM THEO TÊN")
    keyword = input("Nhập tên (hoặc một phần tên): ")
    if not keyword.strip():
        print("  ⚠ Chưa nhập từ khóa.")
        return
    print_table(service.search_by_name(keyword))


def menu_filter(service):
    """Lọc theo phòng ban: chọn số thứ tự hoặc gõ tên phòng."""
    print_title("LỌC THEO PHÒNG BAN")
    departments = service.departments()
    if not departments:
        print("(Chưa có phòng ban nào)")
        return
    for index, name in enumerate(departments, start=1):
        print(f"  {index}. {name}")
    choice = input("Chọn số thứ tự hoặc nhập tên phòng ban: ").strip()
    if not choice:
        print("  ⚠ Chưa chọn phòng ban.")
        return
    if choice.isdigit():
        if not 1 <= int(choice) <= len(departments):
            print(f"  ⚠ Lựa chọn không hợp lệ, vui lòng chọn 1-{len(departments)}.")
            return
        department = departments[int(choice) - 1]
    else:
        department = service.find_department(choice)
        if department is None:
            print(f"  ⚠ Không có phòng ban '{choice}'.")
            return
    print(f"\nPhòng ban: {department}")
    print_table(service.filter_by_department(department))


def menu_update(service):
    """Sửa thông tin; Enter để giữ giá trị cũ."""
    print_title("SỬA THÔNG TIN NHÂN VIÊN")
    emp_id = ask_existing_id(service)
    if emp_id is None:
        print("Đã hủy.")
        return
    old = service.get_employee(emp_id)
    print_employee(old)
    print("(Nhấn Enter để giữ nguyên giá trị cũ)")
    changes = {}
    for field, validate in EDITABLE_FIELDS:
        current = format_money(old.salary) if field == "salary" else getattr(old, field)
        changes[field] = ask(f"{FIELD_LABELS[field]} [{current}]: ", validate, allow_empty=True)

    new = service.update_employee(emp_id, **changes)
    if new == old:
        print("Không có thay đổi nào.")
    else:
        print(f"✔ Đã cập nhật nhân viên {emp_id}.")
        print_employee(new)


def menu_delete(service):
    """Xóa nhân viên (có xác nhận)."""
    print_title("XÓA NHÂN VIÊN")
    emp_id = ask_existing_id(service)
    if emp_id is None:
        print("Đã hủy.")
        return
    print_employee(service.get_employee(emp_id))
    if confirm("Bạn chắc chắn muốn xóa nhân viên này?"):
        removed = service.delete_employee(emp_id)
        print(f"✔ Đã xóa nhân viên {removed.emp_id} - {removed.name}.")
    else:
        print("Đã hủy xóa.")


def menu_sort(service):
    """Sắp xếp theo lương (giảm hoặc tăng dần)."""
    print_title("SẮP XẾP THEO LƯƠNG")
    print("  1. Giảm dần (cao → thấp)")
    print("  2. Tăng dần (thấp → cao)")
    choice = input("Chọn (Enter = 1): ").strip() or "1"
    if choice not in ("1", "2"):
        print("  ⚠ Lựa chọn không hợp lệ.")
        return
    print_table(service.sort_by_salary(descending=(choice == "1")))


def menu_statistics(service):
    """Thống kê lương tổng hợp và theo phòng ban."""
    print_title("THỐNG KÊ")
    stats = service.statistics()
    print(f"  Tổng số nhân viên : {stats['count']}")
    print(f"  Tổng quỹ lương    : {format_money(stats['total_salary'])}")
    print(f"  Lương trung bình  : {format_money(stats['average_salary'])}")
    print(f"  Lương thấp nhất   : {format_money(stats['min_salary'])}")
    print(f"  Lương cao nhất    : {format_money(stats['max_salary'])}")
    if stats["by_department"]:
        print()
        print(f"  {'Phòng ban':<16} {'Số NV':>5} {'Tổng lương':>20} {'Lương TB':>18}")
        print("  " + "-" * 62)
        for name, info in stats["by_department"].items():
            print(f"  {fit(name, 16):<16} {info['count']:>5}"
                  f" {format_money(info['total_salary']):>20}"
                  f" {format_money(info['average_salary']):>18}")


MENU = {
    "1": ("Thêm nhân viên", menu_add),
    "2": ("Hiển thị danh sách", menu_list),
    "3": ("Tìm theo tên", menu_search),
    "4": ("Lọc theo phòng ban", menu_filter),
    "5": ("Sửa thông tin", menu_update),
    "6": ("Xóa nhân viên", menu_delete),
    "7": ("Sắp xếp theo lương", menu_sort),
    "8": ("Thống kê", menu_statistics),
}


def print_menu():
    print_title("QUẢN LÝ NHÂN VIÊN")
    for key, (label, _) in MENU.items():
        print(f"  {key}. {label}")
    print("  0. Thoát")


def run(service):
    """Vòng lặp menu. Lỗi của từng chức năng được báo ra, không làm dừng chương trình."""
    while True:
        print_menu()
        choice = input("Chọn chức năng: ").strip()
        if choice == "0":
            print("Tạm biệt!")
            return
        if choice not in MENU:
            print("  ⚠ Lựa chọn không hợp lệ, vui lòng chọn 0-8.")
            continue
        _, action = MENU[choice]
        # Chỉ bắt lỗi nghiệp vụ và lỗi lưu file; lỗi lập trình khác vẫn hiện
        # traceback để dễ phát hiện, không bị che thành một dòng cảnh báo.
        try:
            action(service)
        except ServiceError as e:
            print(f"  ⚠ {e}")
        except RepositoryError as e:
            print(f"  ⚠ Không lưu được dữ liệu, thao tác đã được hoàn tác: {e}")
