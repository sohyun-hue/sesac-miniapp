# 포춘쿠키 응원 메시지 구현 계획

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 면접 도우미 상단 오른쪽의 포춘쿠키를 눌러 깨뜨리고, 제공된 응원 문구 중 하나를 보여 준다.

**Architecture:** `app.py`의 제목 영역을 열 배치로 감싸고, 오른쪽에 HTML 컴포넌트를 둔다. 이미지와 11개 문구를 컴포넌트에 전달하고 브라우저에서 애니메이션과 무작위 선택을 처리한다.

**Tech Stack:** Python, Streamlit, HTML, CSS, JavaScript.

**Spec:** `docs/superpowers/specs/2026-12-08-fortune-cookie-design.md`

## Global Constraints

- 기존 Streamlit 화면과 면접 기능을 유지한다.
- 쿠키는 제공된 이미지로 표시하고 작은 화면에서 입력 폼을 가리지 않는다.
- 응원 문구는 앱 코드에 고정하고 브라우저에서 무작위 선택한다. 새 라이브러리나 API 호출은 추가하지 않는다.
- 버튼 이름과 결과 문구에 접근성 속성을 둔다.
- `.env`, `.github`, "바꿀 자리" 주석은 수정하지 않는다.
- 수정한 파일은 README의 "프롬프트와 수정 이력" 표에 한국어로 기록한다.

## Review Focus

- 작은 화면: 헤더 제목과 쿠키가 겹치지 않고 입력 폼 영역을 덮지 않는다.
- 연속 클릭: 새 클릭 시 애니메이션이 재시작되고 새 문구가 선택된다.
- 문구 선택: 11개 원문이 모두 후보에 들어가고 한 문구만 표시된다.
- 이미지 누락/로드 실패: 버튼은 키보드로 조작 가능하고 설명 대체 텍스트가 있다.
- 화면 읽기: 깨진 뒤 문구를 `aria-live` 영역으로 알린다.

---

### Task 1: 포춘쿠키 인터랙션과 화면 배치

**Files:**
- Modify: `app.py` — 제목 영역에 HTML 위젯을 배치하고 쿠키, 애니메이션, 랜덤 문구를 구현한다.
- Create: `assets/fortune_cookie.jpg` — 사용자가 제공한 쿠키 이미지의 앱 내 사본.
- Modify: `README.md` — 자동 수정 이력 표에 요청과 변경 내용을 추가한다.

**Interfaces:**
- Consumes: 기존 Streamlit 앱과 제목 이미지/제목 렌더링.
- Produces: 키보드 조작 가능한 작은 쿠키 버튼; 클릭하면 쿠키가 갈라지고 11개 한국어 문구 중 하나를 `aria-live` 영역에 표시.

- [x] 구현 전 요청에서 제공된 이미지를 `assets/fortune_cookie.jpg`로 가져와 파일 형식을 확인한다.
- [x] `app.py`에서 HTML 위젯용 안전한 이미지 데이터와 정확한 11개 문구를 전달하고, 반응형 제목 열의 오른쪽에 위젯을 배치한다.
- [x] CSS로 쿠키 분할 애니메이션과 메시지 표시 상태를 구현하고, 재클릭 동작·대체 텍스트·`aria-live`를 제공한다.
- [x] `README.md` 수정 이력 표에 2026-12-08 요청을 추가한다.
- [x] 변경 파일을 다시 읽어 문구 원문, 배치, 접근성 속성, 기존 화면 코드 보존 여부를 검토한다. 테스트 실행은 요청 범위에 포함하지 않는다.
