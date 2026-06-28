---
name: report-generator
description: 반도체 설계 AI 평가 결과 Excel 보고서 생성. 모든 훈련생 평가 JSON이 모인 뒤 generate_excel.py를 실행하여 최종 결과물을 만든다. "보고서 생성", "결과 취합", "Excel 만들어", "평가 완료 후 정리" 키워드에 반응.
---

# 보고서 생성 스킬

## 역할

`_workspace/eval_*.json` 파일들을 읽어 Excel 보고서를 생성한다.

## 실행 절차

### 1. 환경 확인

```bash
python3 -c "import openpyxl" 2>/dev/null || pip install openpyxl
```

### 2. Excel 생성 스크립트 실행

```bash
python3 "C:/2차 평가 신규 프로그램 개발/.claude/skills/report-generator/scripts/generate_excel.py" \
  "C:/2차 평가 신규 프로그램 개발/_workspace/" \
  "C:/2차 평가 신규 프로그램 개발/평가결과_반도체설계_YYYYMMDD.xlsx"
```

날짜는 실행 시점의 `datetime.now().strftime("%Y%m%d")`로 치환한다.

### 3. 완료 보고

생성된 파일 경로와 포함된 훈련생 수를 보고한다.

## 출력 파일 위치

`C:/2차 평가 신규 프로그램 개발/평가결과_반도체설계_{날짜}.xlsx`
