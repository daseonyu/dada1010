---
name: semiconductor-eval-3way-orchestrator
description: 반도체 설계 교과목 AI 평가 시스템 3분리 오케스트레이터. 훈련생 1명당 발표역량(STT전용)·발표자료구성(PDF전용)·기술내용(PDF+STT) 에이전트를 병렬 실행하여 Excel 보고서를 생성한다. "3분리 평가 시작", "3way 평가", "영역 분리 평가", "3분리 재평가", "3분리 평가 업데이트" 키워드에 반응. 반드시 이 스킬을 사용하라.
---

# 반도체 설계 교과목 AI 평가 오케스트레이터 (3분리 버전)

**실행 모드**: 하이브리드
- Phase 1 (루브릭 로딩): 서브 에이전트 1개
- Phase 2 (병렬 평가): 배치당 훈련생 1명 × 3개 에이전트 병렬 → 배치 4개 순차
- Phase 3 (결과 병합): 각 훈련생 3개 부분 JSON → eval_{num}.json 병합
- Phase 4 (보고서 생성): 서브 에이전트 1개

---

## Phase 0: 컨텍스트 확인

```bash
ls "C:/2차 평가 신규 프로그램 개발/_workspace/" 2>/dev/null
```

| 상태 | 처리 |
|------|------|
| `_workspace/` 없음 | Phase 1부터 전체 실행 |
| `rubric.json`만 있음 | Phase 2부터 |
| `eval_*_기술내용.json` 일부 있음 | 완료된 훈련생 건너뜀, 미완료만 재실행 |
| 전체 완료 | Phase 3~4(병합+보고서)만 실행 |

기존 `_workspace/`가 있고 전체 재실행 시 → `_workspace_prev_{timestamp}/`로 백업 후 새로 시작.

---

## 평가 대상 및 배치

**평가 대상 (31명)**: 1, 2, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33
**제외**: 3번, 14번 (STT 없음)

| 배치 | 훈련생 목록 |
|------|-----------|
| 배치 1 | 1, 2, 4, 5, 6, 7, 8, 9 |
| 배치 2 | 10, 11, 12, 13, 15, 16, 17, 18 |
| 배치 3 | 19, 20, 21, 22, 23, 24, 25, 26 |
| 배치 4 | 27, 28, 29, 30, 31, 32, 33 |

---

## Phase 1: 루브릭 로딩

기존 오케스트레이터와 동일. rubric.json이 이미 있으면 건너뜀.

```
Agent(
  subagent_type: "general-purpose",
  model: "opus",
  description: "채점 기준표 로딩",
  prompt: """
    rubric-loader 에이전트 역할을 수행하라.
    정의 파일: C:/2차 평가 신규 프로그램 개발/.claude/agents/rubric-loader.md

    아래 파일들을 읽고 _workspace/rubric.json을 생성하라:
    - C:/2차 평가 신규 프로그램 개발/평가 루브릭 기준표.xlsx
    - C:/2차 평가 신규 프로그램 개발/5월 26일 채점 기준표.docx
    - C:/2차 평가 신규 프로그램 개발/LM1903060102_23v5_반도체+아키텍처+설계.pdf
    - C:/2차 평가 신규 프로그램 개발/LM1903060104_23v5_디지털+회로+설계.pdf
    - C:/2차 평가 신규 프로그램 개발/LM1903060113_23v2_반도체+설계+검증.pdf

    완료 후 rubric.json 생성 성공 여부와 포함된 지표 수를 반환하라.
  """
)
```

---

## Phase 2: 배치별 병렬 평가

### 실행 구조

배치 4개를 **순차 실행**한다. 각 배치 내에서 훈련생별로 **3개 에이전트를 동시 실행**한다.

```
배치 1 실행 (8명)
  └─ 1번 훈련생: 발표역량 에이전트 ─┐
                자료구성 에이전트 ─┤ 동시 실행 → 완료 후 2번으로
                기술내용 에이전트 ─┘
  └─ 2번 훈련생: 3개 에이전트 동시 실행 → ...
  └─ ...
배치 2 실행 (배치 1 완료 후)
  ...
```

> 배치를 순차 실행하는 이유: 동시 에이전트 수를 3개(훈련생당) 수준으로 제한하여 API 부하 관리

### 배치 에이전트 프롬프트 템플릿

각 배치에 아래 프롬프트를 훈련생 목록을 치환하여 전달한다:

```
Agent(
  subagent_type: "general-purpose",
  model: "opus",
  description: "배치 {N} — 3분리 평가 ({훈련생 목록}번)",
  prompt: """
    아래 훈련생들을 번호 순서대로 한 명씩 평가하라.
    훈련생 목록: {훈련생 번호 목록}

    각 훈련생에 대해 다음 3개 에이전트를 동시에(run_in_background: true) 실행하라:

    ─── 에이전트 A: 발표역량 ───
    역할: presentation-skill-evaluator
    정의: C:/2차 평가 신규 프로그램 개발/.claude/agents/presentation-skill-evaluator.md
    스킬: C:/2차 평가 신규 프로그램 개발/.claude/skills/presentation-skill-evaluator/SKILL.md
    입력: C:/2차 평가 신규 프로그램 개발/2차 평가/{num}stt.txt
          C:/2차 평가 신규 프로그램 개발/_workspace/rubric.json
    출력: C:/2차 평가 신규 프로그램 개발/_workspace/eval_{num}_발표역량.json
    작업: STT만 읽어 발표역량 6개 지표를 1~5점으로 채점한다.

    ─── 에이전트 B: 발표자료구성 ───
    역할: material-evaluator
    정의: C:/2차 평가 신규 프로그램 개발/.claude/agents/material-evaluator.md
    스킬: C:/2차 평가 신규 프로그램 개발/.claude/skills/material-evaluator/SKILL.md
    입력: C:/2차 평가 신규 프로그램 개발/2차 평가/{num}.pdf
          C:/2차 평가 신규 프로그램 개발/_workspace/rubric.json
    출력: C:/2차 평가 신규 프로그램 개발/_workspace/eval_{num}_자료구성.json
    작업: PDF를 이미지 포함 시각 분석하여 발표자료구성 5개 지표를 채점한다.

    ─── 에이전트 C: 기술내용 ───
    역할: tech-content-evaluator
    정의: C:/2차 평가 신규 프로그램 개발/.claude/agents/tech-content-evaluator.md
    스킬: C:/2차 평가 신규 프로그램 개발/.claude/skills/tech-content-evaluator/SKILL.md
    입력: C:/2차 평가 신규 프로그램 개발/2차 평가/{num}.pdf
          C:/2차 평가 신규 프로그램 개발/2차 평가/{num}stt.txt
          C:/2차 평가 신규 프로그램 개발/_workspace/rubric.json
    출력: C:/2차 평가 신규 프로그램 개발/_workspace/eval_{num}_기술내용.json
    작업: PDF+STT 교차 분석으로 기술내용 8개 지표를 채점한다.

    ─── 공통 규칙 ───
    - 훈련생 실명 사용 금지 (번호로만 식별)
    - 정수 점수만 사용 (1~5)
    - Q&A 구간 없으면 Q&A대응력 = 1점
    - eval_{num}_발표역량.json, eval_{num}_자료구성.json, eval_{num}_기술내용.json 3개 파일 모두 저장

    한 훈련생의 3개 에이전트가 모두 완료된 후 다음 훈련생으로 넘어간다.
    배치 내 모든 훈련생 완료 후 완료 목록과 실패 목록을 반환하라.
  """
)
```

---

## Phase 3: 결과 병합

3개 부분 JSON을 병합하여 `eval_{num}.json`을 생성한다. 종합피드백은 없으며 지표별 근거(300자 이내)가 피드백을 대신한다.

```
Agent(
  subagent_type: "general-purpose",
  model: "opus",
  description: "평가 결과 병합",
  prompt: """
    _workspace/ 폴더에서 eval_*_발표역량.json, eval_*_자료구성.json, eval_*_기술내용.json
    파일들을 읽어 훈련생별로 아래 작업을 수행하라.

    평가 대상: 1, 2, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 15, 16, 17, 18,
               19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33

    각 훈련생에 대해:
    1. 3개 부분 JSON을 읽어 19개 지표 점수를 통합한다.
    2. 영역합계 3개와 총점을 계산한다.
    3. 각 지표의 근거(근거 필드)가 300자를 초과하면 300자로 축약한다. 핵심 증거만 남긴다.
    4. 종합피드백은 작성하지 않는다.
    5. 아래 형식으로 eval_{num}.json을 저장한다:

    {
      "훈련생번호": N,
      "영역점수": {
        "발표역량": ...,
        "발표자료구성": ...,
        "기술내용": ...
      },
      "총점": ...,
      "지표별점수": {
        "전달력": {"점수": ..., "근거": "300자 이내"},
        ... (19개 전부)
      },
      "평가메타": {
        "평가방식": "3분리",
        "불일치사항": [...],
        "QA구간식별": true/false
      }
    }

    모든 병합 완료 후 생성된 eval_*.json 파일 목록을 반환하라.
  """
)
```

---

## Phase 4: 보고서 생성

기존 오케스트레이터와 동일한 report-generator 에이전트를 호출한다.

```
Agent(
  subagent_type: "general-purpose",
  model: "opus",
  description: "Excel 보고서 생성",
  prompt: """
    report-generator 에이전트 역할을 수행하라.
    정의: C:/2차 평가 신규 프로그램 개발/.claude/agents/report-generator.md
    스크립트: C:/2차 평가 신규 프로그램 개발/.claude/skills/report-generator/scripts/generate_excel.py

    1. openpyxl 설치 확인: python3 -c "import openpyxl" || pip install openpyxl
    2. 스크립트 실행:
       python3 "[스크립트 경로]" \
         "C:/2차 평가 신규 프로그램 개발/_workspace/" \
         "C:/2차 평가 신규 프로그램 개발/평가결과_반도체설계_3분리_YYYYMMDD.xlsx"
    3. 완료 후 파일 경로와 훈련생 수 반환.
  """
)
```

출력 파일명: `평가결과_반도체설계_3분리_{날짜}.xlsx` (통합 버전과 구분)

---

## 에러 핸들링

| 상황 | 대응 |
|------|------|
| 3개 에이전트 중 일부 실패 | 성공한 부분 JSON으로 병합, 실패 지표는 빈칸 + "평가오류" 표시 |
| 배치 전체 실패 | 성공 배치로 보고서 생성, 실패 배치 재실행 안내 |
| 병합 단계 실패 | 부분 JSON 파일 보존, 수동 병합 가능 |

---

## 테스트 시나리오

**정상 흐름**:
`3분리 평가 시작` → rubric.json 생성 → 배치 1(1번: 3 에이전트 병렬 → 완료 → 2번: 3 에이전트 병렬 → ...) → 배치 2~4 순차 → 병합 → Excel

**에러 흐름**:
기술내용 에이전트 실패 시 → 발표역량·자료구성 결과는 보존, 기술내용만 재실행 가능
