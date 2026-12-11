"""Kiểm thử cho employee_manager.validators."""

import unicodedata
import unittest

from employee_manager import validators as v


class TestEmployeeId(unittest.TestCase):
    def test_chuan_hoa_viet_hoa_va_bo_khoang_trang(self):
        self.assertEqual(v.validate_employee_id("  nv001 "), "NV001")

    def test_ma_sai_dinh_dang(self):
        for bad in ["", "NV1", "NV0001", "AB001", "NV00A", "001", "NV 001",
                    "NV١٢٣", "NV１２３", None, 1]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                v.validate_employee_id(bad)

    def test_normalize_id(self):
        self.assertEqual(v.normalize_id(" nv001 "), "NV001")


class TestText(unittest.TestCase):
    def test_bo_khoang_trang_thua(self):
        self.assertEqual(v.validate_text("  Nguyễn   Văn  An ", "Họ tên"), "Nguyễn Văn An")

    def test_chuoi_rong_bao_loi_kem_ten_truong(self):
        with self.assertRaisesRegex(ValueError, "Họ tên"):
            v.validate_text("   ", "Họ tên")

    def test_khong_phai_chuoi_bao_loi(self):
        for bad in [None, 123, ["x"]]:
            with self.subTest(bad=bad), self.assertRaisesRegex(ValueError, "chuỗi"):
                v.validate_text(bad, "Họ tên")

    def test_chuan_hoa_nfc(self):
        nfd = unicodedata.normalize("NFD", "Kỹ thuật")
        result = v.validate_text(nfd, "Phòng ban")
        self.assertEqual(result, "Kỹ thuật")
        self.assertEqual(len(result), len("Kỹ thuật"))


class TestSalary(unittest.TestCase):
    def test_gia_tri_hop_le(self):
        cases = {
            15000000: 15000000,
            "15000000": 15000000,
            " 15000000 ": 15000000,
            "15.000.000": 15000000,
            "15,000,000": 15000000,
            "15 000 000": 15000000,
        }
        for raw, expected in cases.items():
            with self.subTest(raw=raw):
                self.assertEqual(v.validate_salary(raw), expected)

    def test_gia_tri_khong_hop_le(self):
        for bad in ["", "abc", "1.5", "15.00.000", "-5000", "0", 0, -1, True, "١٢٣",
                    "15.000,000",          # trộn dấu phân cách
                    "000.001", "0015000",  # số 0 ở đầu
                    15000000.0, None,      # sai kiểu
                    v.MAX_SALARY + 1, "1" * 5000]:
            with self.subTest(bad=str(bad)[:20]), self.assertRaises(ValueError):
                v.validate_salary(bad)

    def test_muc_tran(self):
        self.assertEqual(v.validate_salary(v.MAX_SALARY), v.MAX_SALARY)
        self.assertEqual(v.validate_salary("10.000.000.000"), v.MAX_SALARY)


class TestEmail(unittest.TestCase):
    def test_chuan_hoa_viet_thuong(self):
        self.assertEqual(v.validate_email("  An.Nguyen@CongTy.VN "), "an.nguyen@congty.vn")

    def test_email_hop_le(self):
        for ok in ["a@b.co", "ten.ho+tag@cong-ty.com.vn"]:
            with self.subTest(ok=ok):
                self.assertEqual(v.validate_email(ok), ok)

    def test_email_khong_hop_le(self):
        for bad in ["", "abc", "a@b", "@congty.vn", "a b@congty.vn", "a@congty.", "a@@congty.vn",
                    ".a@b.co", "a.@b.co", "a..b@b.co", "a@-b-.co", "K@b.co", "an@côngty.vn",
                    None]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                v.validate_email(bad)


if __name__ == "__main__":
    unittest.main()
