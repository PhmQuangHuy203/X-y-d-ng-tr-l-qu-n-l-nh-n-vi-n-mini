"""Kiểm thử giao diện dòng lệnh (cli.py) và main.py bằng input giả lập.

input() được thay bằng danh sách câu trả lời soạn sẵn; output được thu lại để kiểm tra.
Dữ liệu ghi vào thư mục tạm.
"""

import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

import main
from employee_manager import cli
from employee_manager.repository import EmployeeRepository


class CliTestCase(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "employees.json"

    def run_app(self, answers):
        """Chạy main() với các câu trả lời; trả về (mã thoát, output)."""
        out = io.StringIO()
        with mock.patch("builtins.input", side_effect=list(answers)), redirect_stdout(out):
            code = main.main(["--data", str(self.path)])
        return code, out.getvalue()

    def saved(self):
        repo = EmployeeRepository(self.path)
        repo.load()
        return repo


class TestFormatting(unittest.TestCase):
    def test_format_money(self):
        self.assertEqual(cli.format_money(15000000), "15.000.000 đ")
        self.assertEqual(cli.format_money(17250000.4), "17.250.000 đ")
        self.assertEqual(cli.format_money(0), "0 đ")

    def test_fit_cat_chuoi_dai(self):
        self.assertEqual(cli.fit("Nguyễn", 10), "Nguyễn")
        self.assertEqual(cli.fit("Nguyễn Thị Hồng Nhung", 10), "Nguyễn Th…")
        self.assertEqual(len(cli.fit("Nguyễn Thị Hồng Nhung", 10)), 10)


class TestMenuFlows(CliTestCase):
    def test_lan_dau_tao_du_lieu_mau_va_thoat(self):
        code, out = self.run_app(["0"])
        self.assertEqual(code, 0)
        self.assertIn("đã tạo dữ liệu mẫu", out)
        self.assertIn("Tạm biệt!", out)
        self.assertEqual(len(self.saved()), 4)

    def test_them_nhan_vien_co_nhap_sai(self):
        answers = ["1", "NV001", "", "  Hoàng   Văn Em ", "Kinh doanh", "Nhân viên",
                   "1.5", "9.000.000", "sai", "em@congty.vn", "0"]
        _, out = self.run_app(answers)
        self.assertIn("NV001 đã tồn tại", out)
        self.assertIn("Lương phải là số nguyên dương", out)
        self.assertIn("Email không hợp lệ", out)
        self.assertIn("Đã thêm nhân viên NV005 - Hoàng Văn Em", out)
        self.assertEqual(self.saved().get("NV005").salary, 9000000)

    def test_sua_enter_giu_nguyen(self):
        answers = ["5", "nv002", "", "", "Trưởng phòng", "16000000", "", "0"]
        _, out = self.run_app(answers)
        emp = self.saved().get("NV002")
        self.assertEqual((emp.name, emp.position, emp.salary),
                         ("Trần Thị Bình", "Trưởng phòng", 16000000))
        self.assertIn("Đã cập nhật nhân viên NV002", out)

    def test_sua_khong_doi_gi(self):
        _, out = self.run_app(["5", "NV002", "", "", "", "", "", "0"])
        self.assertIn("Không có thay đổi nào", out)

    def test_xoa_huy_roi_xac_nhan(self):
        answers = ["6", "NV999", "NV004", "k", "6", "NV004", "x", "c", "0"]
        _, out = self.run_app(answers)
        self.assertIn("Không tìm thấy nhân viên có mã NV999", out)
        self.assertIn("Đã hủy xóa", out)
        self.assertIn("Vui lòng nhập 'c' hoặc 'k'", out)
        self.assertIsNone(self.saved().get("NV004"))

    def test_tim_theo_ten(self):
        _, out = self.run_app(["3", "minh", "0"])
        result = out[out.index("TÌM THEO TÊN"):]
        self.assertIn("Lê Minh Châu", result)
        self.assertIn("Tổng: 1 nhân viên", result)
        self.assertNotIn("Nguyễn Văn An", result)

    def test_tim_khong_dau(self):
        _, out = self.run_app(["3", "nguyen", "0"])
        self.assertIn("Nguyễn Văn An", out[out.index("TÌM THEO TÊN"):])

    def test_loc_phong_ban_theo_ten_chi_hien_dung_phong(self):
        _, out = self.run_app(["4", "kế TOÁN", "0"])
        result = out[out.index("LỌC THEO PHÒNG BAN"):]
        self.assertIn("Phòng ban: Kế toán", result)  # in tên chuẩn, không in chuỗi đã gõ
        self.assertIn("NV002", result)
        self.assertIn("Tổng: 1 nhân viên", result)
        self.assertNotIn("NV001", result)

    def test_loc_phong_ban_nhap_sai(self):
        _, out = self.run_app(["4", "9", "4", "", "4", "Marketing", "0"])
        self.assertIn("Lựa chọn không hợp lệ, vui lòng chọn 1-3", out)
        self.assertIn("Chưa chọn phòng ban", out)
        self.assertIn("Không có phòng ban 'Marketing'", out)
        self.assertNotIn("Phòng ban: 9", out)

    def test_loc_sapxep_thongke(self):
        answers = ["3", "  ", "4", "2", "7", "2", "7", "x", "8", "9", "0"]
        _, out = self.run_app(answers)
        self.assertIn("Chưa nhập từ khóa", out)
        self.assertIn("Phòng ban: Kỹ thuật", out)
        self.assertIn("Tổng quỹ lương    : 69.000.000 đ", out)
        self.assertIn("Lương trung bình  : 17.250.000 đ", out)
        self.assertIn("Lựa chọn không hợp lệ, vui lòng chọn 0-8", out)

    def test_sap_xep_tang_dan(self):
        _, out = self.run_app(["7", "2", "0"])
        table = out[out.index("SẮP XẾP"):]
        self.assertLess(table.index("NV004"), table.index("NV001"))


class TestExit(CliTestCase):
    def test_ctrl_c_thoat_gon(self):
        code, out = self.run_app(["1", KeyboardInterrupt()])
        self.assertEqual(code, 130)  # quy ước mã thoát khi bị Ctrl+C
        self.assertIn("Tạm biệt!", out)

    def test_het_input_eof_thoat_gon(self):
        # Ctrl+D (Linux/macOS) hoặc Ctrl+Z (Windows) làm input() ném EOFError
        code, out = self.run_app(["2", EOFError()])
        self.assertEqual(code, 0)
        self.assertIn("Tạm biệt!", out)

    def test_file_hong_bao_loi_va_giu_nguyen(self):
        self.path.write_text("{hong", encoding="utf-8")
        code, out = self.run_app([])
        self.assertEqual(code, 1)
        self.assertIn("File dữ liệu được giữ nguyên", out)
        self.assertEqual(self.path.read_text(encoding="utf-8"), "{hong")



class TestReviewFixesCli(CliTestCase):
    """Các lỗi được python-reviewer phát hiện ở GĐ6."""

    def table_lines(self, out, title):
        section = out[out.index(title):]
        return [line for line in section.splitlines() if line.startswith("NV0")]

    def test_luong_lon_khong_lech_cot(self):
        answers = ["1", "", "Người Lương Cao", "Ban giám đốc", "Giám đốc", "10.000.000.000",
                   "gd@congty.vn", "2", "0"]
        _, out = self.run_app(answers)
        lines = self.table_lines(out, "DANH SÁCH NHÂN VIÊN")
        self.assertEqual(len(lines), 5)
        email_columns = {line.index("@") - len(line.split()[-1].split("@")[0]) for line in lines}
        self.assertEqual(len(email_columns), 1, "cột Email phải thẳng hàng")
        self.assertIn("10.000.000.000 đ", out)

    def test_danh_sach_rong(self):
        answers = []
        for emp_id in ["NV001", "NV002", "NV003", "NV004"]:
            answers += ["6", emp_id, "c"]
        _, out = self.run_app(answers + ["2", "8", "0"])
        self.assertIn("(Không có nhân viên nào)", out)
        self.assertIn("Tổng số nhân viên : 0", out)

    def test_luu_loi_bao_va_hoan_tac(self):
        from employee_manager.repository import RepositoryError as RepoError
        with mock.patch("employee_manager.repository.EmployeeRepository.save",
                        side_effect=[None, RepoError("đĩa đầy")]):
            # lần save đầu (tạo dữ liệu mẫu) thành công, lần thứ hai (xóa) lỗi
            _, out = self.run_app(["6", "NV001", "c", "2", "0"])
        self.assertIn("Không lưu được dữ liệu, thao tác đã được hoàn tác", out)
        self.assertEqual(len(self.table_lines(out, "DANH SÁCH NHÂN VIÊN")), 4)

    def test_data_la_thu_muc_bao_dung_loi(self):
        self.path.mkdir()
        code, out = self.run_app([])
        self.assertEqual(code, 1)
        self.assertIn("kiểm tra đường dẫn --data", out)
        self.assertNotIn("Hãy sửa hoặc đổi tên file", out)

    def test_ctrl_c_luc_khoi_tao(self):
        with mock.patch("employee_manager.services.EmployeeService.initialize",
                        side_effect=KeyboardInterrupt):
            code, out = self.run_app([])
        self.assertEqual(code, 130)
        self.assertIn("Tạm biệt!", out)


class TestRealProcess(CliTestCase):
    """Chạy main.py thật như người dùng, KHÔNG có -X utf8, output qua pipe."""

    def test_pipe_khong_bi_unicode_error(self):
        import os
        import subprocess
        import sys
        env = {k: v for k, v in os.environ.items() if k not in ("PYTHONUTF8", "PYTHONIOENCODING")}
        result = subprocess.run(
            [sys.executable, "-B", "main.py", "--data", str(self.path)],
            input="2\n0\n".encode("utf-8"), capture_output=True, env=env,
            cwd=Path(main.__file__).parent, timeout=30,
        )
        self.assertEqual(result.returncode, 0, result.stderr.decode("utf-8", "replace"))
        out = result.stdout.decode("utf-8")
        self.assertIn("QUẢN LÝ NHÂN VIÊN", out)
        self.assertIn("Nguyễn Văn An", out)

if __name__ == "__main__":
    unittest.main()
