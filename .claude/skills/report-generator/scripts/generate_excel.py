"""
반도체 설계 교과목 AI 평가 시스템 - Excel 보고서 생성기 v3
Usage: python generate_excel.py <workspace_dir> <output_path>

시트 구조:
  Sheet 1 - 전체 점수 요약: 훈련생별 19개 지표 점수 + 영역합계 + 총점 + 채점소요(초)
  Sheet 2 - 항목별 채점 근거: 훈련생 × 항목별 300자 이내 근거
  Sheet 3 - 영역별 통계: 평균/최고/최저/표준편차 + 상위·하위 5명
  Sheet 4 - 종합 피드백: 훈련생별 영역 피드백(각 300자) + 총평(300자)
  Sheet 5 - 채점 소요 시간: 훈련생별 초/분:초.00 + 통계(평균·최장·최단·합계)
"""
import json
import glob
import sys
import os
from datetime import datetime

try:
    import openpyxl
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from openpyxl.utils import get_column_letter
except ImportError:
    print("openpyxl 미설치. pip install openpyxl 실행 후 재시도하세요.")
    sys.exit(1)

# ── 지표 구성 ──────────────────────────────────────────────
PRESENTATION_INDICATORS = [
    "전달력", "강조및설득력", "논리성", "태도및표현", "시간관리", "Q&A대응력"
]
MATERIAL_INDICATORS = [
    "자료구성체계성", "가독성", "시각적완성도", "다이어그램품질", "코드파형가독성"
]
TECH_INDICATORS = [
    "프로젝트개요및목적", "기본블록도및구조", "명령어타입별이해",
    "시뮬레이션및검증", "코드이해및설명", "데이터패스흐름설명",
    "제어신호설계", "예외에지케이스처리"
]
ALL_INDICATORS = PRESENTATION_INDICATORS + MATERIAL_INDICATORS + TECH_INDICATORS

# 발표자료구성 환산 비율: 5개 지표 × 5점 = 25점 원점수 → 30점 만점 환산
MATERIAL_SCALE = 30 / 25  # 1.2

# Sheet1 헤더
SCORE_HEADERS = (
    ["훈련생번호"]
    + PRESENTATION_INDICATORS + ["발표역량합계"]
    + MATERIAL_INDICATORS + ["발표자료구성합계(30점환산)"]
    + TECH_INDICATORS + ["기술내용합계", "총점", "채점소요(초)"]
)

# ── 색상 ────────────────────────────────────────────────────
COLOR_HEADER_BASE  = "2F5496"
COLOR_PRES_HEAD    = "4472C4"
COLOR_MAT_HEAD     = "70AD47"
COLOR_TECH_HEAD    = "ED7D31"
COLOR_SUBTOTAL     = "D9E1F2"
COLOR_TOTAL        = "FCE4D6"
COLOR_ROW_EVEN     = "F2F2F2"
COLOR_FONT_WHITE   = "FFFFFF"

COLOR_PRES_LIGHT   = "DDEEFF"
COLOR_MAT_LIGHT    = "E2EFDA"
COLOR_TECH_LIGHT   = "FCE4D6"


def fill(hex_color):
    return PatternFill("solid", fgColor=hex_color)


def thin_border():
    s = Side(style="thin")
    return Border(left=s, right=s, top=s, bottom=s)


def load_eval_files(workspace_dir):
    pattern = os.path.join(workspace_dir, "eval_*.json")
    records, errors = [], []
    for path in sorted(glob.glob(pattern)):
        # 부분 파일(eval_N_발표역량.json 등) 제외
        fname = os.path.basename(path)
        parts = fname.replace("eval_", "").replace(".json", "").split("_")
        if len(parts) > 1:
            continue
        try:
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
            records.append(data)
        except Exception as e:
            errors.append((path, str(e)))
    return records, errors


# ── Sheet 1: 전체 점수 요약 ────────────────────────────────
def write_score_sheet(wb, records, errors):
    ws = wb.active
    ws.title = "전체 점수 요약"

    # 헤더
    for col_idx, header in enumerate(SCORE_HEADERS, start=1):
        cell = ws.cell(row=1, column=col_idx, value=header)
        cell.font = Font(bold=True, color=COLOR_FONT_WHITE, size=10)
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = thin_border()

        if header == "훈련생번호":
            cell.fill = fill(COLOR_HEADER_BASE)
        elif header in PRESENTATION_INDICATORS or header == "발표역량합계":
            cell.fill = fill(COLOR_PRES_HEAD)
        elif header in MATERIAL_INDICATORS or header == "발표자료구성합계(30점환산)":
            cell.fill = fill(COLOR_MAT_HEAD)
        elif header in TECH_INDICATORS or header == "기술내용합계":
            cell.fill = fill(COLOR_TECH_HEAD)
        elif header == "총점":
            cell.fill = fill(COLOR_HEADER_BASE)
        elif header == "채점소요(초)":
            cell.fill = fill("4A86C8")  # 중간 파랑

    ws.row_dimensions[1].height = 35

    # 데이터 행
    sorted_records = sorted(records, key=lambda x: int(x.get("훈련생번호", 9999)))
    for row_idx, data in enumerate(sorted_records, start=2):
        is_even = (row_idx % 2 == 0)
        num = data.get("훈련생번호", "?")
        scores = data.get("지표별점수", {})
        # "영역점수" 또는 "영역별점수" 키 모두 처리
        area = data.get("영역점수", data.get("영역별점수", {}))
        total = data.get("총점", 0)

        # 발표자료구성 30점 환산: 원점수(5~25) × 1.2 → 30점 만점
        mat_raw = area.get("발표자료구성")
        if mat_raw is None:
            mat_scaled = "PDF오류"
        else:
            mat_scaled = round(mat_raw * MATERIAL_SCALE, 1) if isinstance(mat_raw, (int, float)) else ""

        # 발표역량(raw, max 30) + 발표자료구성(scaled, max 30) + 기술내용(raw, max 40)
        pres_score = area.get("발표역량", 0) or 0
        tech_score = area.get("기술내용", 0) or 0
        if total is None:
            total_scaled = "산출불가"
        else:
            total_scaled = round(pres_score + (mat_raw * MATERIAL_SCALE if isinstance(mat_raw, (int, float)) else 0) + tech_score, 1)

        row_data = [num]
        for ind in PRESENTATION_INDICATORS:
            row_data.append(scores.get(ind, {}).get("점수", ""))
        row_data.append(area.get("발표역량", ""))
        for ind in MATERIAL_INDICATORS:
            row_data.append(scores.get(ind, {}).get("점수", ""))
        row_data.append(mat_scaled)
        for ind in TECH_INDICATORS:
            row_data.append(scores.get(ind, {}).get("점수", ""))
        row_data.append(area.get("기술내용", ""))
        row_data.append(total_scaled)
        # 채점소요(초) — 평가메타에서 읽기, 없으면 "N/A"
        elapsed = data.get("평가메타", {}).get("채점소요초", "N/A")
        if isinstance(elapsed, (int, float)):
            elapsed = round(elapsed, 2)
        row_data.append(elapsed)

        for col_idx, value in enumerate(row_data, start=1):
            cell = ws.cell(row=row_idx, column=col_idx, value=value)
            cell.border = thin_border()
            cell.alignment = Alignment(horizontal="center", vertical="center")
            header = SCORE_HEADERS[col_idx - 1]
            if header in ("발표역량합계", "발표자료구성합계(30점환산)", "기술내용합계"):
                cell.fill = fill(COLOR_SUBTOTAL)
                cell.font = Font(bold=True)
            elif header == "총점":
                cell.fill = fill(COLOR_TOTAL)
                cell.font = Font(bold=True)
            elif header == "채점소요(초)":
                cell.fill = fill("EAF0FB")
                cell.number_format = "0.00"
            elif is_even:
                cell.fill = fill(COLOR_ROW_EVEN)

    # 열 너비
    for col_idx in range(1, len(SCORE_HEADERS) + 1):
        header = SCORE_HEADERS[col_idx - 1]
        if header == "훈련생번호":
            ws.column_dimensions[get_column_letter(col_idx)].width = 12
        elif header.endswith("합계") or header == "총점":
            ws.column_dimensions[get_column_letter(col_idx)].width = 14
        elif header == "채점소요(초)":
            ws.column_dimensions[get_column_letter(col_idx)].width = 13
        else:
            ws.column_dimensions[get_column_letter(col_idx)].width = 10

    # 에러 표시
    if errors:
        err_row = len(sorted_records) + 3
        ws.cell(row=err_row, column=1, value="[평가 오류]").font = Font(bold=True, color="FF0000")
        for i, (path, msg) in enumerate(errors):
            ws.cell(row=err_row + i + 1, column=1, value=os.path.basename(path))
            ws.cell(row=err_row + i + 1, column=2, value=msg)

    ws.freeze_panes = "B2"


# ── Sheet 2: 항목별 채점 근거 ──────────────────────────────
AREA_MAP = (
    [(ind, "발표역량") for ind in PRESENTATION_INDICATORS]
    + [(ind, "발표자료구성") for ind in MATERIAL_INDICATORS]
    + [(ind, "기술내용") for ind in TECH_INDICATORS]
)

AREA_BG = {
    "발표역량":     COLOR_PRES_LIGHT,
    "발표자료구성": COLOR_MAT_LIGHT,
    "기술내용":     COLOR_TECH_LIGHT,
}

FEEDBACK_HEADERS = ["훈련생번호", "영역", "항목", "점수", "채점 근거 (300자 이내)"]


def write_feedback_sheet(wb, records):
    ws = wb.create_sheet("항목별 채점 근거")

    # 헤더
    for col_idx, header in enumerate(FEEDBACK_HEADERS, start=1):
        cell = ws.cell(row=1, column=col_idx, value=header)
        cell.font = Font(bold=True, color=COLOR_FONT_WHITE)
        cell.fill = fill(COLOR_HEADER_BASE)
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = thin_border()
    ws.row_dimensions[1].height = 25

    sorted_records = sorted(records, key=lambda x: int(x.get("훈련생번호", 9999)))
    row_idx = 2

    for data in sorted_records:
        num = data.get("훈련생번호", "?")
        scores = data.get("지표별점수", {})

        # 영역 구분선: 훈련생 번호 행 (병합 없이 배경색으로 구분)
        for ind, area in AREA_MAP:
            ind_data = scores.get(ind, {})
            score_val = ind_data.get("점수", "")
            reason_raw = ind_data.get("근거", "")

            # 100자 초과 시 자름
            reason = reason_raw[:300] if len(reason_raw) > 300 else reason_raw

            row_data = [num, area, ind, score_val, reason]
            row_bg = AREA_BG.get(area, "FFFFFF")
            is_even = (row_idx % 2 == 0)

            for col_idx, value in enumerate(row_data, start=1):
                cell = ws.cell(row=row_idx, column=col_idx, value=value)
                cell.border = thin_border()
                if col_idx == 5:  # 근거 열
                    cell.alignment = Alignment(
                        horizontal="left", vertical="top", wrap_text=True
                    )
                else:
                    cell.alignment = Alignment(horizontal="center", vertical="center")

                # 영역별 배경색 (짝수 행은 약간 어둡게)
                if is_even:
                    cell.fill = fill(row_bg)
                # 점수 열 bold
                if col_idx == 4:
                    cell.font = Font(bold=True)

            ws.row_dimensions[row_idx].height = 30
            row_idx += 1

        # 훈련생 간 구분 (빈 행)
        row_idx += 1

    # 열 너비
    ws.column_dimensions["A"].width = 12
    ws.column_dimensions["B"].width = 14
    ws.column_dimensions["C"].width = 18
    ws.column_dimensions["D"].width = 8
    ws.column_dimensions["E"].width = 80

    ws.freeze_panes = "E2"


# ── Sheet 3: 영역별 통계 ───────────────────────────────────
def write_stats_sheet(wb, records):
    ws = wb.create_sheet("영역별 통계")
    if not records:
        ws.cell(row=1, column=1, value="평가 데이터 없음")
        return

    import statistics

    row = 1
    ws.cell(row=row, column=1, value="영역별 통계").font = Font(bold=True, size=12)
    row += 1

    stat_headers = ["영역 / 지표", "평균", "최고", "최저", "표준편차"]
    for c, h in enumerate(stat_headers, start=1):
        cell = ws.cell(row=row, column=c, value=h)
        cell.font = Font(bold=True, color=COLOR_FONT_WHITE)
        cell.fill = fill(COLOR_HEADER_BASE)
        cell.alignment = Alignment(horizontal="center")
    row += 1

    sections = [
        ("발표역량", PRESENTATION_INDICATORS, "발표역량"),
        ("발표자료구성", MATERIAL_INDICATORS, "발표자료구성"),
        ("기술내용", TECH_INDICATORS, "기술내용"),
    ]

    for area_name, indicators, area_key in sections:
        # 영역 합계 행 (발표자료구성은 30점 환산 적용)
        area_scores = [
            data.get("영역점수", data.get("영역별점수", {})).get(area_name)
            for data in records
        ]
        area_scores = [s for s in area_scores if isinstance(s, (int, float))]
        if area_name == "발표자료구성":
            area_scores = [round(s * MATERIAL_SCALE, 1) for s in area_scores]
        if area_scores:
            ws.cell(row=row, column=1, value=f"▶ {area_name} 합계").font = Font(bold=True)
            ws.cell(row=row, column=2, value=round(statistics.mean(area_scores), 2))
            ws.cell(row=row, column=3, value=max(area_scores))
            ws.cell(row=row, column=4, value=min(area_scores))
            ws.cell(row=row, column=5,
                    value=round(statistics.stdev(area_scores), 2) if len(area_scores) > 1 else 0)
            for c in range(1, 6):
                ws.cell(row=row, column=c).fill = fill(AREA_BG.get(area_name, "FFFFFF"))
            row += 1

        # 지표별 행
        for ind in indicators:
            ind_scores = [
                data.get("지표별점수", {}).get(ind, {}).get("점수")
                for data in records
            ]
            ind_scores = [s for s in ind_scores if isinstance(s, (int, float))]
            if not ind_scores:
                continue
            ws.cell(row=row, column=1, value=f"  {ind}")
            ws.cell(row=row, column=2, value=round(statistics.mean(ind_scores), 2))
            ws.cell(row=row, column=3, value=max(ind_scores))
            ws.cell(row=row, column=4, value=min(ind_scores))
            ws.cell(row=row, column=5,
                    value=round(statistics.stdev(ind_scores), 2) if len(ind_scores) > 1 else 0)
            row += 1

        row += 1

    # 총점 통계 (발표자료구성 환산 적용 후 재계산)
    totals = []
    for data in records:
        a = data.get("영역점수", data.get("영역별점수", {}))
        pres = a.get("발표역량")
        mat = a.get("발표자료구성")
        tech = a.get("기술내용")
        if isinstance(pres, (int, float)) and isinstance(mat, (int, float)) and isinstance(tech, (int, float)):
            totals.append(round(pres + mat * MATERIAL_SCALE + tech, 1))
    if totals:
        ws.cell(row=row, column=1, value="총점").font = Font(bold=True)
        ws.cell(row=row, column=2, value=round(statistics.mean(totals), 2))
        ws.cell(row=row, column=3, value=max(totals))
        ws.cell(row=row, column=4, value=min(totals))
        ws.cell(row=row, column=5,
                value=round(statistics.stdev(totals), 2) if len(totals) > 1 else 0)
        for c in range(1, 6):
            ws.cell(row=row, column=c).fill = fill(COLOR_TOTAL)
            ws.cell(row=row, column=c).font = Font(bold=True)
        row += 2

    # 상위·하위 5명 (환산 총점 기준)
    def calc_scaled_total(data):
        a = data.get("영역점수", data.get("영역별점수", {}))
        pres = a.get("발표역량", 0) or 0
        mat = a.get("발표자료구성", 0) or 0
        tech = a.get("기술내용", 0) or 0
        return round(pres + mat * MATERIAL_SCALE + tech, 1)

    sorted_by_total = sorted(records, key=calc_scaled_total, reverse=True)
    ws.cell(row=row, column=1, value="총점 상위 5명 (100점 환산)").font = Font(bold=True)
    row += 1
    for data in sorted_by_total[:5]:
        ws.cell(row=row, column=1, value=f"{data.get('훈련생번호')}번")
        ws.cell(row=row, column=2, value=f"{calc_scaled_total(data)}점")
        row += 1
    row += 1
    ws.cell(row=row, column=1, value="총점 하위 5명 (100점 환산)").font = Font(bold=True)
    row += 1
    for data in sorted_by_total[-5:]:
        ws.cell(row=row, column=1, value=f"{data.get('훈련생번호')}번")
        ws.cell(row=row, column=2, value=f"{calc_scaled_total(data)}점")
        row += 1

    ws.column_dimensions["A"].width = 22
    for c in "BCDE":
        ws.column_dimensions[c].width = 12


# ── Sheet 4: 종합 피드백 ───────────────────────────────────
COMP_FEEDBACK_HEADERS = [
    "훈련생번호",
    "발표역량 합계", "발표역량 피드백",
    "발표자료구성 합계", "발표자료구성 피드백",
    "기술내용 합계", "기술내용 피드백",
    "총평",
]


def write_comprehensive_feedback_sheet(wb, records):
    ws = wb.create_sheet("종합 피드백")

    # 헤더
    for col_idx, header in enumerate(COMP_FEEDBACK_HEADERS, start=1):
        cell = ws.cell(row=1, column=col_idx, value=header)
        cell.font = Font(bold=True, color=COLOR_FONT_WHITE, size=10)
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = thin_border()
        if header == "훈련생번호" or header == "총평":
            cell.fill = fill(COLOR_HEADER_BASE)
        elif header.startswith("발표역량"):
            cell.fill = fill(COLOR_PRES_HEAD)
        elif header.startswith("발표자료구성"):
            cell.fill = fill(COLOR_MAT_HEAD)
        elif header.startswith("기술내용"):
            cell.fill = fill(COLOR_TECH_HEAD)
    ws.row_dimensions[1].height = 30

    sorted_records = sorted(records, key=lambda x: int(x.get("훈련생번호", 9999)))
    for row_idx, data in enumerate(sorted_records, start=2):
        num = data.get("훈련생번호", "?")
        area = data.get("영역점수", data.get("영역별점수", {}))
        fb = data.get("영역피드백", {})
        overall = (data.get("총평", "") or "")[:300]

        pres_sum = area.get("발표역량", "")
        mat_raw = area.get("발표자료구성")
        mat_sum = round(mat_raw * MATERIAL_SCALE, 1) if isinstance(mat_raw, (int, float)) else ""
        tech_sum = area.get("기술내용", "")

        pres_fb = (fb.get("발표역량", "") or "")[:300]
        mat_fb = (fb.get("발표자료구성", "") or "")[:300]
        tech_fb = (fb.get("기술내용", "") or "")[:300]

        row_data = [num, pres_sum, pres_fb, mat_sum, mat_fb, tech_sum, tech_fb, overall]
        for col_idx, value in enumerate(row_data, start=1):
            cell = ws.cell(row=row_idx, column=col_idx, value=value)
            cell.border = thin_border()
            header = COMP_FEEDBACK_HEADERS[col_idx - 1]
            if "피드백" in header or header == "총평":
                cell.alignment = Alignment(horizontal="left", vertical="top", wrap_text=True)
            else:
                cell.alignment = Alignment(horizontal="center", vertical="center")
                cell.font = Font(bold=True)
        ws.row_dimensions[row_idx].height = 90

    # 열 너비
    ws.column_dimensions["A"].width = 10
    ws.column_dimensions["B"].width = 12
    ws.column_dimensions["C"].width = 50
    ws.column_dimensions["D"].width = 14
    ws.column_dimensions["E"].width = 50
    ws.column_dimensions["F"].width = 12
    ws.column_dimensions["G"].width = 50
    ws.column_dimensions["H"].width = 55
    ws.freeze_panes = "B2"


# ── Sheet 5: 채점 소요 시간 ────────────────────────────────
COLOR_TIME_HEAD = "4A86C8"
COLOR_TIME_LIGHT = "EAF0FB"
COLOR_TIME_STAT = "D9E1F2"


def _fmt_mmss(sec):
    """초(float) → '분:초.00' 문자열. 숫자가 아니면 원본 반환."""
    if not isinstance(sec, (int, float)):
        return str(sec)
    mins = int(sec) // 60
    secs = sec - mins * 60
    return f"{mins}:{secs:05.2f}"


def write_timing_sheet(wb, records):
    """Sheet 5: 훈련생별 채점 소요 시간 + 통계"""
    import statistics as _stat

    ws = wb.create_sheet("채점 소요 시간")

    TIME_HEADERS = ["훈련생번호", "채점소요(초)", "채점소요(분:초)", "회차", "총점"]

    # 헤더
    for col_idx, h in enumerate(TIME_HEADERS, start=1):
        cell = ws.cell(row=1, column=col_idx, value=h)
        cell.font = Font(bold=True, color=COLOR_FONT_WHITE, size=10)
        cell.fill = fill(COLOR_TIME_HEAD)
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = thin_border()
    ws.row_dimensions[1].height = 28

    sorted_records = sorted(records, key=lambda x: int(x.get("훈련생번호", 9999)))
    time_vals = []  # 숫자인 것만

    for row_idx, data in enumerate(sorted_records, start=2):
        num = data.get("훈련생번호", "?")
        elapsed = data.get("평가메타", {}).get("채점소요초", "N/A")
        if isinstance(elapsed, (int, float)):
            elapsed = round(elapsed, 2)
            time_vals.append(elapsed)
            fmt = _fmt_mmss(elapsed)
        else:
            fmt = "N/A"

        # 총점도 환산 적용
        a = data.get("영역점수", data.get("영역별점수", {}))
        pres = a.get("발표역량", 0) or 0
        mat = a.get("발표자료구성", 0) or 0
        tech = a.get("기술내용", 0) or 0
        total_sc = round(pres + mat * MATERIAL_SCALE + tech, 1)

        row_vals = [num, elapsed, fmt, data.get("회차", ""), total_sc]
        is_even = (row_idx % 2 == 0)

        for col_idx, val in enumerate(row_vals, start=1):
            cell = ws.cell(row=row_idx, column=col_idx, value=val)
            cell.border = thin_border()
            cell.alignment = Alignment(horizontal="center", vertical="center")
            if col_idx == 2 and isinstance(val, float):
                cell.number_format = "0.00"
            if is_even:
                cell.fill = fill(COLOR_TIME_LIGHT)

    # 통계 블록
    stat_row = len(sorted_records) + 3
    ws.cell(row=stat_row, column=1, value="통계").font = Font(bold=True, size=11)
    stat_row += 1

    stat_labels = [
        ("집계 인원(소요시간 기록)", len(time_vals)),
        ("평균 소요(초)", round(_stat.mean(time_vals), 2) if time_vals else "N/A"),
        ("평균 소요(분:초)", _fmt_mmss(_stat.mean(time_vals)) if time_vals else "N/A"),
        ("최장 소요(초)", round(max(time_vals), 2) if time_vals else "N/A"),
        ("최장 소요(분:초)", _fmt_mmss(max(time_vals)) if time_vals else "N/A"),
        ("최단 소요(초)", round(min(time_vals), 2) if time_vals else "N/A"),
        ("최단 소요(분:초)", _fmt_mmss(min(time_vals)) if time_vals else "N/A"),
        ("표준편차(초)", round(_stat.stdev(time_vals), 2) if len(time_vals) > 1 else "N/A"),
        ("합계 소요(초)", round(sum(time_vals), 2) if time_vals else "N/A"),
        ("합계 소요(분:초)", _fmt_mmss(sum(time_vals)) if time_vals else "N/A"),
    ]

    for label, val in stat_labels:
        lc = ws.cell(row=stat_row, column=1, value=label)
        vc = ws.cell(row=stat_row, column=2, value=val)
        lc.font = Font(bold=True)
        lc.fill = fill(COLOR_TIME_STAT)
        vc.fill = fill(COLOR_TIME_STAT)
        lc.border = thin_border()
        vc.border = thin_border()
        lc.alignment = Alignment(horizontal="left", vertical="center")
        vc.alignment = Alignment(horizontal="center", vertical="center")
        if isinstance(val, float):
            vc.number_format = "0.00"
        stat_row += 1

    # 열 너비
    ws.column_dimensions["A"].width = 14
    ws.column_dimensions["B"].width = 14
    ws.column_dimensions["C"].width = 14
    ws.column_dimensions["D"].width = 10
    ws.column_dimensions["E"].width = 10

    ws.freeze_panes = "B2"


def main():
    if len(sys.argv) < 3:
        print("Usage: python generate_excel.py <workspace_dir> <output_path>")
        sys.exit(1)

    workspace_dir = sys.argv[1]
    output_path = sys.argv[2]

    print(f"평가 데이터 로딩 중: {workspace_dir}")
    records, errors = load_eval_files(workspace_dir)
    print(f"  로드 성공: {len(records)}명 / 오류: {len(errors)}건")

    wb = openpyxl.Workbook()
    write_score_sheet(wb, records, errors)
    write_feedback_sheet(wb, records)
    write_stats_sheet(wb, records)
    write_comprehensive_feedback_sheet(wb, records)
    write_timing_sheet(wb, records)

    wb.save(output_path)
    print(f"Excel 저장 완료: {output_path}")
    print(f"  시트: {[ws.title for ws in wb.worksheets]}")

    if errors:
        print("\n[평가 오류 목록]")
        for path, msg in errors:
            print(f"  - {os.path.basename(path)}: {msg}")


if __name__ == "__main__":
    main()
