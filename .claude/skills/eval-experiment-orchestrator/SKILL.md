---
name: eval-experiment-orchestrator
description: AI평가 모델 테스트(박사논문 검증) 전용 오케스트레이터. 프롬프트 전략·에이전트 구성·멀티모달 입력 3개 변수를 통제하여 동일 루브릭으로 7개 고유 조건을 채점한다. 1차 평가 데이터(1~34번 전원) 사용. 8명 병렬 배치. "실험 평가 시작", "실험 평가 P1 1회차", "테스트 평가", "프롬프트 전략 평가", "에이전트 전략 평가", "멀티모달 평가" 키워드에 반응. 반드시 이 스킬을 사용하라.
---

# AI평가 모델 테스트 오케스트레이터 (실험용)

> **목적**: `claude_code_AI평가모델_테스트_작업지시서_v4.md`의 통제 실험을 실행한다.
> 채점 기준(루브릭·`scoring-decision-rules.md`)은 **모든 조건에서 동일 고정**하고, 오직
> ① 프롬프트 전략 ② 에이전트 구성 ③ 입력 모달 조합만 변경한다.
>
> **⚠️ 자동 실행 금지**: 사용자가 명시적으로 조건·회차를 지시할 때만 채점한다.
> 조건/회차가 불명확하면 반드시 사용자에게 확인 후 진행한다.

---

## 평가 사양

| 항목 | 내용 |
|------|------|
| 평가 대상 | **34명 전원** (1~34번, 제외 없음) |
| 데이터 경로 | `C:/★2차 평가 신규 프로그램 개발/1차 평가/` |
| PDF 파일명 | `{num}.pdf` |
| STT 파일명 | `{num}.txt` |
| 화자 구분 | 발표자1 = 훈련생 (주 발표자), 발표자2 = 평가자 |
| 병렬 단위 | 8명 동시 (`run_in_background: true`), 5라운드 |
| 결과 루트 | `C:/★2차 평가 신규 프로그램 개발/실험_AI평가모델_테스트/` |

### 라운드 구성 (34명)

| 라운드 | 훈련생 |
|--------|-------|
| 1 | 1, 2, 3, 4, 5, 6, 7, 8 |
| 2 | 9, 10, 11, 12, 13, 14, 15, 16 |
| 3 | 17, 18, 19, 20, 21, 22, 23, 24 |
| 4 | 25, 26, 27, 28, 29, 30, 31, 32 |
| 5 | 33, 34 |

---

## 고유 조건 매트릭스 (7개 채점 + 2개 매핑)

| 조건코드 | 에이전트모드 | 프롬프트모드 | 입력모드 | 지시서 매핑 |
|---------|------------|------------|---------|------------|
| **P1** | 통합 | zero      | both (PDF+STT) | P1 |
| **P2** | 통합 | few       | both | P2 |
| **P3** | 통합 | zero_cot  | both | P3 |
| **P4** | 통합 | few_cot   | both | P4 = A1 |
| **A2** | 3분리 | few_cot   | both | A2 = M3 |
| **M1** | 3분리 | few_cot   | pdf  | M1 |
| **M2** | 3분리 | few_cot   | stt  | M2 |

- **A1은 P4를, M3은 A2를 그대로 재사용**한다(채점하지 않음). 통합 스크립트가 시트로 복사.
- 회차: `1회차`, `2회차`, `3회차` (각 조건 3회 독립 실행).

---

## 프롬프트 전략 토글 규칙 (핵심)

채점규칙·루브릭·사전확인(Pre-flight)·데이터소스 규칙은 **항상 포함**한다. 아래 두 가지만 토글한다.

| 프롬프트모드 | calibration-anchors.md 읽기 | 관찰 원장(A/B/C/D O/X) 명시 출력 |
|------------|:---:|:---:|
| `zero`      | ✕ | ✕ |
| `few`       | ○ | ✕ |
| `zero_cot`  | ✕ | ○ |
| `few_cot`   | ○ | ○ (현행 기본) |

- **Few-shot ON** → 프롬프트에 `calibration-anchors.md`를 읽으라는 지시 포함.
- **CoT ON** → 각 지표 채점 전 `observation-protocol.md`의 A/B/C/D 관찰 항목을 O/X로 **명시 기록한 뒤 집계→결정**하도록 지시. CoT OFF → 관찰 원장 출력 없이 채점규칙에 따라 점수를 직접 부여(사전확인·데이터소스 규칙은 그대로 적용).
- **운영 참조파일은 절대 수정하지 않는다.** 프롬프트에서 읽기 대상과 출력 절차만 조건부로 구성한다.

---

## 입력 모달 게이팅 규칙

| 입력모드 | PDF 전달 | STT 전달 | 자연 채점 게이트 |
|---------|:---:|:---:|---|
| `both` | ○ | ○ | 기존 규칙 동일 |
| `pdf`  | ○ | ✕ | STT 없음 → 발표역량 6지표·Q&A·STT의존 기술지표를 STT 부재 상태에서 자연 채점. Q&A대응력 = 1점. |
| `stt`  | ✕ | ○ | PDF 없음 → 발표자료구성 5지표·PDF의존 기술지표를 PDF 부재 상태에서 자연 채점. 코드파형가독성·시뮬레이션및검증 = 1점. |

- **없는 모달은 추정·대체하지 않는다.** 있는 모달만으로 19지표를 최선 채점하며, 의존 지표가 자연스럽게 낮게 나오는 것을 허용한다(인위적 일괄 0/1 강제 금지, 단 기존 게이트는 적용).
- `pdf`/`stt` 단일모드에서도 19개 지표 점수를 모두 산출한다(분석 비교를 위해 빈칸 대신 채점).

---

## Phase 0: 조건·회차·경로 설정

사용자 입력에서 **조건코드(P1~P4/A2/M1/M2)**와 **회차(1~3)**를 파악한다.
- 둘 중 하나라도 불명확 → "어떤 조건(P1~P4/A2/M1/M2)의 몇 회차를 실행할까요?" 확인 후 진행.

```
COND      = "{조건코드}"           # 예: P1
ROUND     = "{회차}"               # 예: 1회차
ROUND_N   = {회차 숫자}            # 예: 1
ROOT      = "C:/★2차 평가 신규 프로그램 개발/실험_AI평가모델_테스트"
OUT_DIR   = "{ROOT}/outputs/{COND}/round{ROUND_N}/"
RUBRIC    = "{ROOT}/rubric.json"
```

폴더 생성:
```bash
mkdir -p "{ROOT}/outputs/{COND}/round{ROUND_N}/"
```

`OUT_DIR`에 `eval_*.json`이 이미 있으면 사용자에게 "이미 {COND} {ROUND} 결과가 있습니다. 덮어쓸까요?" 확인 후 진행.

조건코드 → (에이전트모드, 프롬프트모드, 입력모드)는 위 **고유 조건 매트릭스**에서 조회한다.

---

## Phase 1: 루브릭 로딩 (최초 1회)

`{ROOT}/rubric.json`이 없으면 생성한다(전 조건 공유, 1회만).

```
Agent(
  subagent_type: "general-purpose", model: "opus",
  description: "채점 기준표 로딩",
  prompt: """
    rubric-loader 에이전트 역할 수행.
    정의: C:/★2차 평가 신규 프로그램 개발/.claude/agents/rubric-loader.md
    아래를 읽어 {ROOT}/rubric.json 저장:
    - C:/★2차 평가 신규 프로그램 개발/평가 루브릭 기준표.xlsx
    - C:/★2차 평가 신규 프로그램 개발/5월 26일 채점 기준표.docx
    - C:/★2차 평가 신규 프로그램 개발/LM1903060102_23v5_반도체+아키텍처+설계.pdf
    - C:/★2차 평가 신규 프로그램 개발/LM1903060104_23v5_디지털+회로+설계.pdf
    - C:/★2차 평가 신규 프로그램 개발/LM1903060113_23v2_반도체+설계+검증.pdf
    완료 후 저장 경로와 지표 수 반환.
  """
)
```

---

## Phase 2: 5라운드 병렬 채점

- 라운드당 8명을 **동시** 실행(`run_in_background: true`). 한 라운드 완료 후 다음 라운드.
- 각 에이전트 호출 시 아래 **조건 변수**를 치환한다:
  - `{AGENT_MODE}` = 통합 | 3분리
  - `{FEWSHOT}` = true | false  (calibration-anchors 포함 여부)
  - `{COT}` = true | false      (관찰 원장 명시 출력 여부)
  - `{INPUT_MODE}` = both | pdf | stt
  - `{num}` = 훈련생 번호, `{COND}`, `{ROUND}`, `{OUT_DIR}`

### 공통 프롬프트 골격 (조건 치환)

```
Agent(
  subagent_type: "general-purpose", model: "sonnet", run_in_background: true,
  description: "{COND} {ROUND} — {num}번",
  prompt: """
    [실험 조건] 조건={COND}, 회차={ROUND}, 에이전트모드={AGENT_MODE},
              Few-shot={FEWSHOT}, CoT={COT}, 입력모드={INPUT_MODE}

    ─── 항상 읽을 참조 (고정 채점기준) ───
    - 채점 결정 규칙: C:/★2차 평가 신규 프로그램 개발/.claude/skills/shared-references/scoring-decision-rules.md
    - 관찰 프로토콜(사전확인·데이터소스 규칙): C:/★2차 평가 신규 프로그램 개발/.claude/skills/shared-references/observation-protocol.md
    - 루브릭: C:/★2차 평가 신규 프로그램 개발/실험_AI평가모델_테스트/rubric.json
    ─── 조건부 읽기 ───
    - Few-shot=true 일 때만: C:/★2차 평가 신규 프로그램 개발/.claude/skills/shared-references/calibration-anchors.md
    ─── 에이전트모드=3분리 일 때만 (역할 정의) ───
    - C:/★2차 평가 신규 프로그램 개발/.claude/agents/presentation-skill-evaluator.md
    - C:/★2차 평가 신규 프로그램 개발/.claude/agents/material-evaluator.md
    - C:/★2차 평가 신규 프로그램 개발/.claude/agents/tech-content-evaluator.md
    ─── 에이전트모드=통합 일 때만 (역할 정의) ───
    - C:/★2차 평가 신규 프로그램 개발/.claude/agents/trainee-evaluator.md

    ─── 입력 파일 (입력모드에 따라) ───
    - INPUT_MODE in [both, pdf]: PDF = C:/★2차 평가 신규 프로그램 개발/1차 평가/{num}.pdf
    - INPUT_MODE in [both, stt]: STT = C:/★2차 평가 신규 프로그램 개발/1차 평가/{num}.txt
    - 화자 구분: 발표자1=훈련생

    STEP 0. 사전 확인(Pre-flight)
      - INPUT_MODE에서 요구하는 파일만 로딩 확인. 요구 파일 로딩 실패 시 실패 JSON 저장 후 종료.
      - (pdf 모드는 PDF만, stt 모드는 STT만 필수)

    STEP 1. 채점 절차
      - CoT=true: 각 지표마다 scoring-decision-rules의 A/B/C/D 관찰 항목을 O/X로 명시 기록 →
                  집계 → 점수 결정 (observation-protocol 출력형식 준수).
      - CoT=false: 관찰 원장 출력 없이 채점규칙에 따라 점수를 직접 부여(근거는 작성).
      - Few-shot=true: calibration-anchors의 점수별 예시를 기준점으로 활용.

    STEP 2. 영역별 채점 (에이전트모드에 따라)
      [통합] trainee-evaluator 역할로 19지표 일괄 채점.
      [3분리] 발표역량(presentation, STT) · 발표자료구성(material, PDF) · 기술내용(tech, PDF+STT)
              을 순서대로 채점.
      - 데이터소스 규칙(observation-protocol): 발표역량=STT, 발표자료구성=PDF, 기술내용=PDF+STT.
      - 입력 게이팅: 없는 모달 의존 지표는 자연 채점 + 기존 게이트
        · STT 없음 → Q&A대응력=1
        · PDF 없음 → 코드파형가독성=1, 시뮬레이션및검증=1
        · 없는 모달을 추정/대체 금지. 있는 모달만으로 19지표 모두 산출.

    ─── 공통 규칙 ───
    - 정수 점수만(1~5). 훈련생 실명 금지. 각 지표 근거 300자 이내(슬라이드/타임스탬프 포함).
    - 회색 경계 = 높은 점수(scoring-decision-rules 정책).

    ─── 결과 저장 ───  {OUT_DIR}eval_{num}.json
    {{
      "훈련생번호": {num}, "회차": "{ROUND}", "조건코드": "{COND}",
      "영역점수": {{"발표역량": X, "발표자료구성": X, "기술내용": X}},
      "총점": X,
      "지표별점수": {{ "전달력": {{"점수": X, "근거": "..."}}, ... 19개 ... }},
      "평가메타": {{
        "에이전트모드": "{AGENT_MODE}", "프롬프트모드": {{"fewshot": {FEWSHOT}, "cot": {COT}}},
        "입력모드": "{INPUT_MODE}", "QA구간식별": true/false, "채점소요초": Y.YY
      }}
    }}
    저장 후 "eval_{num}.json 저장 완료, 총점 X, 소요 Y초" 반환.
  """
)
```

> 19개 지표 키 순서: 전달력·강조및설득력·논리성·태도및표현·시간관리·Q&A대응력 / 자료구성체계성·가독성·시각적완성도·다이어그램품질·코드파형가독성 / 프로젝트개요및목적·기본블록도및구조·명령어타입별이해·시뮬레이션및검증·코드이해및설명·데이터패스흐름설명·제어신호설계·예외에지케이스처리.

### 라운드별 실행
라운드1(1~8) → 완료 → 라운드2(9~16) → … → 라운드5(33~34). 각 라운드 8명 동시.

---

## Phase 3: 회차 완료 검증
- `{OUT_DIR}`에 `eval_1.json ~ eval_34.json` 34건 존재 확인.
- 실패/누락 훈련생만 재실행(전체 회차 재시작 금지).

---

## Phase 4: 분석 (전 조건·회차 완료 후, 별도 지시 시)
7조건 × 3회차 = 21패스가 모두 끝나면 아래를 순차 실행한다(개별 채점과 분리된 단계).
```bash
python "C:/★2차 평가 신규 프로그램 개발/scripts/build_score_inputs.py"
python "C:/★2차 평가 신규 프로그램 개발/scripts/analyze_eval_reliability.py" --sheet_group prompt_strategy
python "C:/★2차 평가 신규 프로그램 개발/scripts/analyze_eval_reliability.py" --sheet_group agent_strategy
python "C:/★2차 평가 신규 프로그램 개발/scripts/analyze_eval_reliability.py" --sheet_group multimodal_strategy
python "C:/★2차 평가 신규 프로그램 개발/scripts/build_final_report.py"
```

---

## Phase 5: 결과 보고
1. 조건/회차, 2. 완료 N/34, 3. 실패 번호·사유, 4. 저장 위치, 5. (분석 단계면) 산출물 경로.

---

## 권장 실행 순서
1. **파일럿**: `P1 1회차` 라운드1(8명)만 시범 → JSON 스키마·점수 확인.
2. 조건별 3회차 → 전체 7조건.
3. 21패스 완료 후 분석 스크립트 4종 실행.

## 운영 자산 보호
- 신규 `실험_AI평가모델_테스트/`에만 기록. `평가결과/`·`2차 평가 데이터/` 등 운영 자산 수정 금지.
- 운영 참조파일(scoring-decision-rules / observation-protocol / calibration-anchors) 수정 금지 — 읽기만.
