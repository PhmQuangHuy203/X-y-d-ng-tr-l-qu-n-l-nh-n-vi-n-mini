"""Điểm chạy ứng dụng quản lý nhân viên.

Cách chạy (trong thư mục employee-manager):
    python main.py                        # dùng data/employees.json
    python main.py --data duong_dan.json  # dùng file dữ liệu khác (vd: để thử nghiệm)

Mã thoát: 0 = bình thường, 1 = lỗi dữ liệu, 130 = bị dừng bằng Ctrl+C.
"""

import argparse
import sys
from pathlib import Path

from employee_manager.cli import run
from employee_manager.repository import CorruptDataError, EmployeeRepository, RepositoryError
from employee_manager.services import EmployeeService

DEFAULT_DATA_FILE = Path(__file__).resolve().parent / "data" / "employees.json"
EXIT_OK, EXIT_DATA_ERROR, EXIT_INTERRUPTED = 0, 1, 130


def use_utf8_console():
    """Dùng UTF-8 cho stdin/stdout để in/nhập tiếng Việt không lỗi.

    Trên Windows, khi output được chuyển ra file hoặc pipe, Python mặc định dùng
    bảng mã cũ (cp1252...) và print("QUẢN LÝ") sẽ ném UnicodeEncodeError.
    """
    for stream in (sys.stdin, sys.stdout):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")


def main(argv=None):
    parser = argparse.ArgumentParser(description="Ứng dụng quản lý nhân viên")
    parser.add_argument("--data", type=Path, default=DEFAULT_DATA_FILE,
                        help="đường dẫn file JSON chứa dữ liệu (mặc định: data/employees.json)")
    args = parser.parse_args(argv)

    service = EmployeeService(EmployeeRepository(args.data))
    try:
        try:
            if service.initialize():
                print(f"Chưa có dữ liệu — đã tạo dữ liệu mẫu tại {args.data}")
        except CorruptDataError as e:
            print(f"Lỗi: {e}")
            print("File dữ liệu được giữ nguyên. Hãy sửa hoặc đổi tên file rồi chạy lại.")
            return EXIT_DATA_ERROR
        except RepositoryError as e:
            print(f"Lỗi: {e}")
            print("Hãy kiểm tra đường dẫn --data và quyền đọc/ghi thư mục.")
            return EXIT_DATA_ERROR
        run(service)
    except EOFError:  # Ctrl+D (Linux/macOS), Ctrl+Z + Enter (Windows), hoặc hết input
        print("\nTạm biệt!")
    except KeyboardInterrupt:  # Ctrl+C
        print("\nTạm biệt!")
        return EXIT_INTERRUPTED
    return EXIT_OK


if __name__ == "__main__":
    use_utf8_console()
    sys.exit(main())
