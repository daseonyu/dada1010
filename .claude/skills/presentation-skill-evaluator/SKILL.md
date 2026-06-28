---
name: presentation-skill-evaluator
description: 발표역량 6개 지표 전담 채점. STT만 분석하여 전달력·강조및설득력·논리성·태도및표현·시간관리·Q&A대응력을 평가한다.
---

# 발표역량 평가 스킬

## 입력/출력

- **입력**: `{num}stt.txt` + `rubric.json`의 발표역량 영역
- **출력**: `_workspace/eval_{num}_발표역량.json`

## 채점 흐름

1. STT 읽기 → 화자 구분 (발표자 1=평가자, 발표자 2=훈련생)
2. 훈련생 발화 구간만 추출
3. Q&A 구간 식별 (평가자 질문 → 훈련생 답변)
4. 루브릭 기준으로 6개 지표 채점
5. 부분 JSON 저장
