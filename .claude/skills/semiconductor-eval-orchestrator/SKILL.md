---
name: semiconductor-eval-orchestrator
description: 반도체 설계 교과목 AI 평가 시스템 오케스트레이터. 훈련생 발표 PDF + STT를 일괄 평가하여 Excel 보고서를 생성한다. "평가 시작", "채점 시작", "훈련생 평가", "평가 실행", "다시 평가", "재평가", "평가 업데이트", "일부만 평가" 키워드에 반응. 반드시 이 스킬을 사용하라.
---

# 반도체 설계 교과목 AI 평가 오케스트레이터

**실행 모드**: 하이브리드
- Phase 1 (루브릭 로딩): 서브 에이전트 1개
- Phase 2 (병렬 평가): 서브 에이전트 4배치 동시 실행
- Phase 3 (보고서 생성): 서브 에이전트 1개

---

## Phase 0: 컨텍스트 확인

실행 전 아래를 확인한다:

```bash
ls "C:/2차 평가 신규 프로그램 개발/_workspace/" 2>/dev/null
```

| 상태 | 판단 | 처리 |
|------|------|------|
| `_workspace/` 없음 | 초기 실행 | Phase 1부터 전체 진행 |
| `rubric.json`만 있음 | 루브릭 완료, 평가 미완 | Phase 2부터 진행 |
| `eval_*.json` 일부 있음 | 부분 완료 | 사용자에게 재실행 범위 확인 후 진행 |
| `eval_*.json` 전체 있음 | 평가 완료 | Phase 3(보고서만) 또는 재평가 여부 확인 |

기존 `_workspace/`가 있고 새로 전체 재실행 시, 기존 디렉토리를 `_workspace_prev_{timestamp}/`로 백업 후 새 `_workspace/` 생성.

---

## 평가 대상 훈련생 목록

**평가 대상 (31명)**: 1, 2, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33

**평가 제외 (STT 없음)**: 3번, 14번

**배치 구성**:
- 배치 1: [1, 2, 4, 5, 6, 7, 8, 9]
- 배치 2: [10, 11, 12, 13, 15, 16, 17, 18]
- 배치 3: [19, 20, 21, 22, 23, 24, 25, 26]
- 배치 4: [27, 28, 29, 30, 31, 32, 33]

---

## Phase 1: 루브릭 로딩

**실행 모드**: 서브 에이전트 (단일)

rubric-loader 에이전트를 호출하여 `_workspace/rubric.json`을 생성한다.

```
Agent(
  subagent_type: "general-purpose",
  model: "opus",
  description: "채점 기준표 로딩",
  prompt: """
    rubric-loader 에이전트 역할을 수행하라.
    에이전트 정의: C:/2차 평가 신규 프로그램 개발/.claude/agents/rubric-loader.md
    스킬: C:/2차 평가 신규 프로그램 개발/.claude/skills/rubric-loader/SKILL.md

    아래 파일들을 읽고 _workspace/rubric.json을 생성하라:
    - 루브릭: C:/2차 평가 신규 프로그램 개발/평가 루브릭 기준표.xlsx
    - 세부 기준: C:/2차 평가 신규 프로그램 개발/5월 26일 채점 기준표.docx
    - NCS 참고: LM1903060102_23v5_반도체+아키텍처+설계.pdf
               LM1903060104_23v5_디지털+회로+설계.pdf
               LM1903060113_23v2_반도체+설계+검증.pdf
    (NCS PDF 경로 기준: C:/2차 평가 신규 프로그램 개발/)

    완료 후 rubric.json 생성 성공 여부와 포함된 지표 수를 반환하라.
  """
)
```

rubric.json 생성 실패 시 오류를 보고하고 중단한다.

---

## Phase 2: 병렬 평가 (4배치 동시)

**실행 모드**: 서브 에이전트 4개 동시 (`run_in_background: true`)

4개 배치를 **동시에** 실행한다. 각 배치 에이전트는 배치 내 훈련생을 순차 평가한다.

### 배치 에이전트 프롬프트 템플릿

아래 프롬프트를 배치 번호와 훈련생 목록을 치환하여 4개 에이전트에 동시 전달한다:

```
Agent(
  subagent_type: "general-purpose",
  model: "opus",
  run_in_background: true,
  description: "배치 {N} 평가 ({훈련생 목록}번)",
  prompt: """
    trainee-evaluator 에이전트 역할을 수행하라.
    에이전트 정의: C:/2차 평가 신규 프로그램 개발/.claude/agents/trainee-evaluator.md
    스킬: C:/2차 평가 신규 프로그램 개발/.claude/skills/trainee-evaluator/SKILL.md
    체크리스트: C:/2차 평가 신규 프로그램 개발/.claude/skills/trainee-evaluator/references/evidence-checklist.md

    아래 훈련생들을 순서대로 평가하라: {훈련생 번호 목록}

    공통 경로:
    - 루브릭: C:/2차 평가 신규 프로그램 개발/_workspace/rubric.json
    - 데이터: C:/2차 평가 신규 프로그램 개발/2차 평가/
    - 출력: C:/2차 평가 신규 프로그램 개발/_workspace/eval_{num}.json

    각 훈련생에 대해:
    1. {num}.pdf를 Read 도구로 읽는다 (이미지 포함 시각 분석 필수).
    2. {num}stt.txt를 읽는다.
    3. 루브릭 기준으로 19개 지표를 1~5점으로 채점한다.
    4. 400자 이내 피드백을 작성한다.
    5. eval_{num}.json으로 저장한다.

    중요 규칙:
    - 훈련생 실명 사용 금지 (번호로만 식별)
    - 정수 점수만 사용 (1~5)
    - Q&A 구간이 없으면 Q&A대응력 = 1점
    - 피드백 400자 초과 금지

    모든 훈련생 평가 완료 후 완료된 번호 목록과 실패(있다면) 목록을 반환하라.
  """
)
```

### 실제 배치별 호출

**배치 1** (훈련생: 1, 2, 4, 5, 6, 7, 8, 9)
**배치 2** (훈련생: 10, 11, 12, 13, 15, 16, 17, 18)
**배치 3** (훈련생: 19, 20, 21, 22, 23, 24, 25, 26)
**배치 4** (훈련생: 27, 28, 29, 30, 31, 32, 33)

→ 4개 에이전트를 **한 번에 동시 실행**한다 (`run_in_background: true`).
→ 모든 배치 완료를 기다린 후 Phase 3으로 진행한다.

---

## Phase 3: 보고서 생성

**실행 모드**: 서브 에이전트 (단일)

report-generator 에이전트를 호출한다.

```
Agent(
  subagent_type: "general-purpose",
  model: "opus",
  description: "Excel 보고서 생성",
  prompt: """
    report-generator 에이전트 역할을 수행하라.
    에이전트 정의: C:/2차 평가 신규 프로그램 개발/.claude/agents/report-generator.md
    스킬: C:/2차 평가 신규 프로그램 개발/.claude/skills/report-generator/SKILL.md
    스크립트: C:/2차 평가 신규 프로그램 개발/.claude/skills/report-generator/scripts/generate_excel.py

    1. 먼저 openpyxl이 설치되어 있는지 확인하라:
       python3 -c "import openpyxl" 또는 pip install openpyxl

    2. 아래 명령으로 Excel을 생성하라:
       python3 "C:/2차 평가 신규 프로그램 개발/.claude/skills/report-generator/scripts/generate_excel.py" \
         "C:/2차 평가 신규 프로그램 개발/_workspace/" \
         "C:/2차 평가 신규 프로그램 개발/평가결과_반도체설계_YYYYMMDD.xlsx"
       (YYYYMMDD는 오늘 날짜로 치환)

    3. 완료 후 Excel 파일 경로, 포함된 훈련생 수, 시트 목록을 반환하라.
  """
)
```

---

## Phase 4: 결과 보고

모든 Phase 완료 후 사용자에게 다음을 보고한다:

1. **평가 완료 훈련생 수** / 전체 대상 수
2. **평가 제외 훈련생**: 3번, 14번 (STT 없음)
3. **생성된 파일**: Excel 보고서 경로
4. **오류 발생 항목**: 있다면 번호와 오류 내용
5. **전체 점수 요약**: 최고점/최저점/평균 (Excel 확인 안내)

---

## 에러 핸들링

| 상황 | 대응 |
|------|------|
| rubric.json 생성 실패 | 오류 내용 보고 후 중단, 파일 경로 확인 요청 |
| 특정 훈련생 PDF 읽기 실패 | 해당 훈련생 건너뛰고 계속, 최종 보고에 포함 |
| 배치 에이전트 일부 실패 | 성공한 배치 결과로 보고서 생성, 실패 배치 재실행 가능 |
| Excel 생성 실패 | 오류 원인 보고, `pip install openpyxl` 후 재시도 안내 |

---

## 부분 재실행 (후속 작업)

특정 훈련생만 재평가하는 경우:
- 해당 훈련생의 `eval_{num}.json`을 삭제하고 해당 배치만 재실행
- rubric.json은 재사용 (Phase 1 건너뜀)
- 완료 후 Phase 3으로 보고서 재생성

---

## 테스트 시나리오

**정상 흐름**:
1. `평가 시작` 요청 → Phase 0 확인 → rubric.json 생성 → 4배치 병렬 평가 → Excel 보고서 생성
2. 예상 완료: 31명 × 평균 평가 시간 / 4배치 병렬

**에러 흐름**:
1. rubric.json 생성 실패 → 파일 경로 오류 메시지와 함께 중단
2. 배치 2가 실패 → 배치 1, 3, 4 결과로 보고서 생성, 배치 2 재실행 안내
