# 기능 로직 분리 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** AI·서버 응답 처리 로직을 `features.py`로 분리하고 기존 Streamlit 화면 흐름을 유지한다.

**Architecture:** 응답 파싱, 로그 기록, App Store 조회, AI 기능, 서버 오류 해석은 `features.py`가 담당한다. `app.py`는 Streamlit UI와 `run_feature`를 유지하면서 기능 모듈에서 함수를 가져온다.

**Tech Stack:** Python, Streamlit, requests, 기존 `solar.py`의 `chat`

**Spec:** `docs/superpowers/specs/2026-12-12-features-module-design.md`

## Global Constraints

- Solar 호출은 `solar.py`의 `chat` 함수를 쓴다.
- 답, 화면 글, commit 메시지는 한국어로 쓴다.
- `app.py`의 `바꿀 자리` 주석은 지우지 않는다.
- 사용자에게 보여지는 문구에는 AI 모델 이름을 표시하지 않는다.
- 파일 변경 요청 때마다 README 이력 표에 날짜·요청·변경 파일·변경 내용을 기록한다.

## Review Focus

- 기능을 옮긴 뒤 호출부가 같은 인자와 반환 형식을 사용하는지: `app.py`의 import와 `run_feature` 호출부를 확인한다.
- JSON 파싱 실패 로그의 경로가 기존대로 유지되는지: `features.py`의 `__file__` 기반 `log.txt` 경로를 확인한다.
- `features.py`가 Streamlit을 가져오지 않는지: import 목록을 확인한다.
- `바꿀 자리` 주석이 보존되는지: `app.py`에서 해당 주석을 검색한다.
- 기존 오류 안내 문구가 유지되는지: `error_text`와 `run_feature` 호출 연결을 확인한다.

---

### Task 1: 기능·서버 로직 이동

**Files:**
- Create: `features.py`
- Modify: `app.py`
- Modify: `README.md`

**Interfaces:**
- `app.py` imports: `SolarJSONParseError`, `error_text`, `feature_1`, `feature_2`, `log_solar_json_error`, `rank_app_results`, `search_app_store`.
- `run_feature` remains in `app.py` and uses the imported logger and error formatter.

- [x] `app.py`의 기능 상수·예외·응답 파싱/로그·검색·AI 분석·오류 해석 함수를 기존 이름과 구현으로 `features.py`에 이동한다.
- [x] `app.py`에서 이동한 정의와 전용 imports를 제거하고 `features.py` imports를 추가한다. `run_feature`, dotenv 로드, UI 코드는 유지한다.
- [x] README `프롬프트와 수정 이력` 표 마지막에 2026-12-12 작업 요청, 수정 파일, 모듈 분리 내용을 한 줄 추가한다.
- [x] `git diff --check`와 변경 diff로 파일 경계, `바꿀 자리` 주석, 호출 시그니처 및 이력 한 줄을 검토한다. 테스트는 별도 요청이 없어 실행하지 않는다.
