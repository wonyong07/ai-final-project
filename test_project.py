import csv
import io
import os
import tempfile
import unittest
from contextlib import redirect_stdout

import config
import main


class ProjectTests(unittest.TestCase):
    def test_default_domain_points_to_an_existing_data_file(self):
        settings = config.설정()
        path = os.path.join(os.path.dirname(__file__), settings["파일"])

        self.assertEqual(config.사용할_도메인, "배달주문")
        self.assertTrue(os.path.isfile(path))
        output = io.StringIO()
        with redirect_stdout(output):
            result = main.main(["배달주문"])

        self.assertEqual(result, 0)
        self.assertIn("=== 배달주문 분석 ===", output.getvalue())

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

    def test_category_search_shows_only_the_requested_category(self):
        settings = config.설정()
        rows, _ = main.정제(main.읽기(settings["파일"]), settings)
        other_category = next(
            category for _, category, _ in rows if category != "중식"
        )
        output = io.StringIO()

        with redirect_stdout(output):
            result = main.main(["--category", "중식"])

        self.assertEqual(result, 0)
        self.assertIn("검색 분류: 중식", output.getvalue())
        self.assertIn("중식", output.getvalue())
        self.assertNotIn(other_category, output.getvalue())

        no_match_output = io.StringIO()
        with redirect_stdout(no_match_output):
            no_match_result = main.main(["--category", "없는분류"])

        self.assertEqual(no_match_result, 0)
        self.assertIn("검색 결과가 없습니다.", no_match_output.getvalue())

    def test_export_writes_category_aggregates_to_csv(self):
        settings = config.설정()
        rows, _ = main.정제(main.읽기(settings["파일"]), settings)
        expected = main.분류별_집계(rows)

        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "summary.csv")
            with redirect_stdout(io.StringIO()):
                result = main.main(["--export", path])

            with open(path, encoding="utf-8-sig", newline="") as file:
                reader = csv.DictReader(file)
                exported = list(reader)

        self.assertEqual(result, 0)
        self.assertEqual(
            reader.fieldnames, ["분류", "합계", "건수", "최댓값"]
        )
        self.assertEqual(len(exported), len(expected))
        for row in exported:
            category = row["분류"]
            self.assertEqual(int(row["합계"]), expected[category]["합계"])
            self.assertEqual(int(row["건수"]), expected[category]["건수"])
            self.assertEqual(int(row["최댓값"]), expected[category]["최댓값"])

    def test_duplicate_delivery_rows_are_counted_separately(self):
        settings = config.설정()
        duplicate = {
            "날짜": "2026-01-01",
            "음식종류": "중식",
            "금액": "12000",
        }

        kept, discarded = main.정제([duplicate, duplicate.copy()], settings)
        summary = main.분류별_집계(kept)

        self.assertEqual(discarded, {
            "수치가 비어 있음": 0,
            "숫자가 아님": 0,
            "범위 밖": 0,
        })
        self.assertEqual(summary["중식"], {
            "합계": 24000,
            "건수": 2,
            "최댓값": 12000,
        })


if __name__ == "__main__":
    unittest.main()
