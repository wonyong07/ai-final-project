import os
import tempfile
import unittest

import config
import main


class ProjectTests(unittest.TestCase):
    def test_default_domain_points_to_an_existing_data_file(self):
        settings = config.설정()
        path = os.path.join(os.path.dirname(__file__), settings["파일"])

        self.assertEqual(config.사용할_도메인, "배달주문")
        self.assertTrue(os.path.isfile(path))

    def test_read_returns_csv_rows_and_surfaces_missing_file(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "records.csv")
            with open(path, "w", encoding="utf-8", newline="") as file:
                file.write("날짜,분류,수치\n2026-01-01,테스트,12\n")

            self.assertEqual(
                main.읽기(path),
                [{"날짜": "2026-01-01", "분류": "테스트", "수치": "12"}],
            )
            with self.assertRaises(FileNotFoundError):
                main.읽기(os.path.join(temp_dir, "missing.csv"))

    def test_cleaning_keeps_inclusive_max_and_counts_discard_reasons(self):
        settings = {
            "날짜열": "날짜",
            "분류열": "분류",
            "수치열": "수치",
            "최댓값": 80,
        }
        rows = [
            {"날짜": "2026-01-01", "분류": "경계", "수치": "80"},
            {"날짜": "2026-01-02", "분류": "정상", "수치": "0"},
            {"날짜": "2026-01-03", "분류": "빈값", "수치": ""},
            {"날짜": "2026-01-04", "분류": "문자", "수치": "abc"},
            {"날짜": "2026-01-05", "분류": "초과", "수치": "81"},
            {"날짜": "2026-01-06", "분류": "음수", "수치": "-1"},
        ]

        kept, discarded = main.정제(rows, settings)

        self.assertEqual(
            kept,
            [("2026-01-01", "경계", 80), ("2026-01-02", "정상", 0)],
        )
        self.assertEqual(
            discarded,
            {"수치가 비어 있음": 1, "숫자가 아님": 1, "범위 밖": 2},
        )


if __name__ == "__main__":
    unittest.main()
