# -*- coding: utf-8 -*-
"""배달 주문 CSV를 읽어 음식 종류별로 요약하는 프로그램.

실행
    python3 main.py 배달주문

선택 기능
    python3 main.py 배달주문 --category 중식
    python3 main.py 배달주문 --export 결과.csv
"""
import argparse
import csv
from pathlib import Path

import config


def 읽기(경로):
    """CSV 파일을 읽어 사전 목록으로 돌려준다."""
    행들 = []
    with open(경로, encoding="utf-8") as f:
        for 행 in csv.DictReader(f):
            행들.append(행)
    return 행들


def 정제(행들, 설정):
    """쓸 수 없는 행을 걸러 내고 (날짜, 분류, 수치) 목록으로 바꾼다."""
    남김 = []
    버림 = {"수치가 비어 있음": 0, "숫자가 아님": 0, "범위 밖": 0}

    for 행 in 행들:
        분류 = 행[설정["분류열"]]
        원값 = 행[설정["수치열"]]

        if 원값 is None or 원값.strip() == "":
            버림["수치가 비어 있음"] += 1
            continue

        try:
            값 = int(원값)
        except ValueError:
            버림["숫자가 아님"] += 1
            continue

        if 값 < 0 or 값 > 설정["최댓값"]:
            버림["범위 밖"] += 1
            continue

        남김.append((행[설정["날짜열"]], 분류, 값))

    return 남김, 버림


def 분류별_집계(남김):
    """분류별 합계·건수·최댓값을 한 번의 순회로 계산한다."""
    결과 = {}
    for 날짜, 분류, 값 in 남김:
        if 분류 not in 결과:
            결과[분류] = {"합계": 0, "건수": 0, "최댓값": 값}

        결과[분류]["합계"] += 값
        결과[분류]["건수"] += 1
        if 값 > 결과[분류]["최댓값"]:
            결과[분류]["최댓값"] = 값

    return 결과


def 표_찍기(제목, 표, 단위=""):
    """분류별 숫자 표를 큰 값부터 화면에 출력한다."""
    print()
    print("[%s]" % 제목)
    for 분류 in sorted(표, key=lambda k: -표[k]):
        print("  %-12s %10s %s" % (
            분류, format(표[분류], ","), 단위))


def 분석하고_출력하기(남김, 설정):
    """분류별 합계 · 건수 · 최댓값과 전체 평균을 화면에 찍는다."""
    단위 = 설정["단위"]
    집계 = 분류별_집계(남김)

    표_찍기(
        "분류별 합계",
        {분류: 값["합계"] for 분류, 값 in 집계.items()},
        단위,
    )
    표_찍기(
        "분류별 건수",
        {분류: 값["건수"] for 분류, 값 in 집계.items()},
        "건",
    )
    표_찍기(
        "분류별 최댓값",
        {분류: 값["최댓값"] for 분류, 값 in 집계.items()},
        단위,
    )

    print()
    if len(남김) > 0:
        전체합 = 0
        for 날짜, 분류, 값 in 남김:
            전체합 = 전체합 + 값
        print("전체 평균: %.1f %s" % (전체합 / len(남김), 단위))
    else:
        print("전체 평균: 분석할 행이 없습니다")

    return 집계


def 결과_내보내기(집계, 파일경로):
    """분류별 집계 결과를 엑셀에서 열 수 있는 CSV로 저장한다."""
    with open(파일경로, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["분류", "합계", "건수", "최댓값"])
        for 분류 in sorted(집계, key=lambda k: -집계[k]["합계"]):
            writer.writerow([
                분류,
                집계[분류]["합계"],
                집계[분류]["건수"],
                집계[분류]["최댓값"],
            ])


def main(argv=None):
    parser = argparse.ArgumentParser(description="기록 CSV를 분석합니다.")
    parser.add_argument(
        "domain",
        nargs="?",
        choices=tuple(config.DOMAINS),
        help="분석할 도메인 이름입니다. 생략하면 config.py의 기본값을 씁니다.",
    )
    parser.add_argument(
        "--category",
        help="입력한 분류만 검색해 요약합니다.",
    )
    parser.add_argument(
        "--export",
        metavar="FILE",
        help="분류별 집계 결과를 CSV 파일로 저장합니다.",
    )
    args = parser.parse_args(argv)

    설정 = (
        config.DOMAINS[args.domain]
        if args.domain is not None
        else config.설정()
    )
    print("=== %s 분석 ===" % 설정["이름"])

    데이터_경로 = Path(설정["파일"])
    if not 데이터_경로.is_absolute():
        데이터_경로 = Path(__file__).resolve().parent / 데이터_경로

    행들 = 읽기(데이터_경로)
    print("읽은 행 수: %d" % len(행들))

    남김, 버림 = 정제(행들, 설정)
    print("분석할 행 수: %d" % len(남김))
    print("버린 행 수: %d  (%s)" % (
        sum(버림.values()),
        " · ".join("%s %d" % (k, v) for k, v in 버림.items())))

    if args.category is not None:
        남김 = [행 for 행 in 남김 if 행[1] == args.category]
        print("검색 분류: %s" % args.category)
        print("검색 결과 행 수: %d" % len(남김))
        if not 남김:
            print("검색 결과가 없습니다.")

    집계 = 분석하고_출력하기(남김, 설정)
    if args.export is not None:
        결과_내보내기(집계, args.export)
        print("집계 결과 저장: %s" % args.export)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
