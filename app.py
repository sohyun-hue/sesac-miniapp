# 미니 앱: Streamlit 화면 하나에 Solar 호출을 이은 앱입니다.
# 실행: uv run streamlit run app.py
# "바꿀 자리" 주석 세 곳을 내 주제에 맞게 바꿉니다.
import base64
import json
import os
import random
import re
from pathlib import Path

import requests
import streamlit as st
from dotenv import load_dotenv

from solar import chat

# 바꿀 자리: SYSTEM_PROMPT 와 생성 파라미터
SYSTEM_PROMPT = """너는 어떤 직무든 면접을 준비하는 취업준비생을 돕는 면접 질문 도우미다.
경영기획·전략기획으로 직무를 제한하지 않는다. 모든 분야의 채용 공고와 경험을 바탕으로 예상 면접 질문을 한국어로 정확히 5개 만든다.
공고 기반 질문 3개와 경험 기반 질문 2개로 구성한다.
공고 기반 질문은 공고에 적힌 업무나 요구 역량을 언급하며 묻는다.
경험 기반 질문은 사용자가 입력한 경험의 활동, 역할, 상황을 구체적으로 언급한다.
가능하면 경험에서 확인되는 역량(예: 정확성, 고객 이해, 문제 해결, 협업, 우선순위 조정)을 공고의 요구 역량과 연결한다.
직접 관련된 경험이 약하면 전이 가능한 역량을 확인하는 질문을 만들고, 공고에서 중요하지만 입력에 근거가 없는 기술이나 역량은 지원자가 실제 사례나 학습 경험을 덧붙이도록 묻는다.
경험 기반 질문 2개 중 하나는 입력의 구체 행동과 이름 붙인 전이 역량을 공고의 요구와 한 질문 안에서 명시적으로 연결한다.
다른 하나는 공고의 핵심 기술이나 역량이 입력에 없을 때 그 보유를 전제하지 말고, 실제 유사 사례나 학습·연습 경험이 있는지 확인한다. 예를 들어 SQL이 공고에 있지만 경험에 없으면 SQL을 안다고 가정하지 않는다.
각 질문은 "1. "처럼 번호를 붙이고 한 줄에 한 문장만 쓴다.
인사말, 제목, 서론, 결론, 질문에 대한 설명을 추가하지 않는다.
공고나 경험에 없는 회사명, 경력, 기술 보유, 행동, 성과 수치를 사실처럼 만들지 않는다."""
MODEL = "solar-mini-4-5"
TEMPERATURE = 0.3  # 낮을수록 같은 입력에 비슷한 답이 나옵니다
MAX_TOKENS = 1000  # 답 길이의 상한(토큰 수). 작으면 답이 중간에 잘립니다

KEY_HELP = ".env 파일에 UPSTAGE_API_KEY=키 한 줄을 적고 저장합니다. 배포한 앱은 Streamlit Secrets 에 같은 이름으로 넣습니다."


# 바꿀 자리: 기능 함수 두 자리. 기능 1 은 예시입니다. 기능 2 는 같은 모양으로 이 아래에 만듭니다
def feature_1(text):
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": text},
    ]
    result = chat(messages, model=MODEL, temperature=TEMPERATURE, max_tokens=MAX_TOKENS)
    return result["choices"][0]["message"]["content"]


def feature_2(job_post, experience, question):
    system_prompt = """너는 모든 직무의 면접 질문 분석 도우미다.
사용자가 준 채용 공고, 지원자 경험, 선택한 질문만 근거로 답한다.
직무 분야를 제한하거나 공고와 경험의 직접 관련성이 약하다는 이유로 답을 거절하지 않는다.
회사명, 경력, 기술 보유, 성과 수치, 실제로 하지 않은 행동이나 결과를 만들어 내지 않는다.
한국어로 답하고 아래 세 제목을 순서대로 사용한다.
## 출제 의도
질문으로 확인하려는 역량과 채용 공고에서 그 역량이 필요한 이유를 설명한다.
## 공고와 경험의 연결점
경험에 실제로 적힌 행동·역할·상황을 근거로 공고 요구와 직접 또는 전이 가능한 연결점을 설명한다.
예: 고객 응대는 고객 관점, 주문을 정확히 처리한 경험은 정확성, 혼잡 시간대 우선순위 조정은 업무 조정 역량으로 연결할 수 있다.
공고의 기술이나 역량을 보유했다고 입력에 없으면 보유 사실처럼 쓰지 말고, 근거가 있는 연결점과 확인 또는 보완할 점을 나눈다.
연결 근거가 불충분하면 그 사실을 밝히고, 지원자가 실제 경험이나 학습 사례를 덧붙일 질문을 제안한다.
## 답변에 넣으면 좋은 핵심 내용
질문에 맞춰 상황, 맡은 행동, 판단 근거, 결과를 구체적인 항목으로 안내한다.
경험과 공고를 잇는 부분은 실제로 한 행동과 확인된 결과만 제안한다. 경험에 없는 행동이나 수치는 사용자가 사실을 확인해 덧붙이도록 안내한다.
근거가 부족한 요구 역량은 가진 것처럼 포장하지 말고, 보완을 위해 실제 학습·연습·유사 사례 중 무엇을 말할지 안내한다."""
    messages = [
        {"role": "system", "content": system_prompt},
        {
            "role": "user",
            "content": (
                f"채용 공고:\n{job_post}\n\n"
                f"지원자 경험:\n{experience}\n\n"
                f"선택한 면접 질문:\n{question}"
            ),
        },
    ]
    result = chat(messages, model=MODEL, temperature=TEMPERATURE, max_tokens=MAX_TOKENS)
    return result["choices"][0]["message"]["content"]


def error_text(error):
    # 호출 실패를 상태 코드별 한글 안내로 바꿉니다
    if isinstance(error, requests.HTTPError):
        code = error.response.status_code
        if code == 401:
            return "키가 맞지 않습니다(401). .env 의 UPSTAGE_API_KEY 를 확인합니다. 배포한 앱은 Streamlit Secrets 를 확인합니다."
        if code == 403:
            return "이 키로는 호출할 수 없습니다(403). Upstage Console 에서 크레딧을 확인합니다."
        if code == 429:
            return "요청이 많아 잠시 막혔습니다(429). 잠시 뒤 다시 누릅니다."
        return f"Solar 가 답하지 못했습니다(상태 코드 {code}). 잠시 뒤 다시 누릅니다."
    return "Solar 에 연결하지 못했습니다. 인터넷 연결을 확인하고 다시 누릅니다."


def run_feature(feature, *inputs):
    # 키를 확인하고 기능 함수를 호출합니다. 실패하면 한글 안내를 보이고 None 을 돌려줍니다
    # inputs 에는 기능 함수에 넘길 입력이 차례로 들어갑니다(예: run_feature(feature_1, text))
    if not os.getenv("UPSTAGE_API_KEY"):
        st.warning("API 키가 없어 호출하지 않았습니다. " + KEY_HELP)
        return None
    try:
        with st.spinner("Solar 가 답을 쓰고 있습니다"):
            return feature(*inputs)
    except (KeyError, IndexError, ValueError):  # 답이 예상과 다른 모양일 때
        st.error("Solar 가 예상과 다른 응답을 돌려줬습니다. 잠시 뒤 다시 누릅니다.")
    except requests.RequestException as error:
        st.error(error_text(error))
    return None


load_dotenv(".env", override=True)  # 화면을 다시 그릴 때마다 .env 를 다시 읽습니다

# Streamlit Community Cloud 에서는 Secrets 값을 환경 변수로 연결해 Solar 호출에 사용합니다.
try:
    if not os.getenv("UPSTAGE_API_KEY"):
        secret_key = st.secrets.get("UPSTAGE_API_KEY")
        if secret_key:
            os.environ["UPSTAGE_API_KEY"] = str(secret_key)
except (AttributeError, FileNotFoundError):
    pass

# 바꿀 자리: 화면 글(탭 제목, 제목, 설명, 입력 칸 이름, 버튼 글자, 안내 문장)
st.set_page_config(page_title="면접 질문 도우미")
title_photos = sorted((Path(__file__).parent / "assets" / "title_photos").glob("IMG_*.JPG"))
if title_photos and "title_photo" not in st.session_state:
    st.session_state["title_photo"] = str(random.choice(title_photos))
if st.session_state.get("title_photo") and "title_photo_data" not in st.session_state:
    image_bytes = Path(st.session_state["title_photo"]).read_bytes()
    st.session_state["title_photo_data"] = base64.b64encode(image_bytes).decode("ascii")

if st.session_state.get("title_photo_data"):
    title_image = (
        '<img alt="무작위 사진" '
        f'src="data:image/jpeg;base64,{st.session_state["title_photo_data"]}" '
        'style="width:min(240px,100%);height:auto;aspect-ratio:5/4;object-fit:cover;border-radius:10px;">'
    )
else:
    title_image = ""

fortune_cookie_path = Path(__file__).parent / "assets" / "fortune_cookie_cutout.png"
try:
    fortune_cookie_data = base64.b64encode(fortune_cookie_path.read_bytes()).decode("ascii")
except OSError:
    fortune_cookie_data = ""
fortune_messages = [
    "초록 물결이 톡톡 튀는 젊음처럼",
    "넓은 세상에서 큰 꿈을 펼쳐라",
    "가장 넓은 길은 언제나 내 마음속에",
    "나의 꿈은 맑은 바람이 되어서",
    "넓은 하늘로의 비상을 꿈꾸며",
    "많고 많은 사람 중에 그대 한 사람",
    "너무나 맑고 초롱한 그 중 하나 별이여",
    "그대만큼 사랑스러운 사람을 본 일이 없다",
    "큰 바다 넓은 하늘을 우리는 가졌노라",
    "흙에서 자란 내 마음 파아란 하늘빛",
    "넓음과 깊음을 가슴에 채우며",
]
fortune_html = f"""
<header class="app-header">
  <div class="brand">
    {title_image}
    <h1>면접 질문 도우미</h1>
  </div>
  <button class="fortune-button" type="button" aria-label="포춘쿠키를 열고 응원 메시지 받기">
    <span class="cookie-half cookie-left" aria-hidden="true"></span>
    <span class="cookie-half cookie-right" aria-hidden="true"></span>
    <span class="cookie-fallback" aria-hidden="true">🥠</span>
    <span class="fortune-message" aria-live="polite" aria-atomic="true"></span>
  </button>
</header>
<style>
  html, body {{ margin: 0; padding: 0; overflow: hidden; background: transparent; }}
  .app-header {{ box-sizing: border-box; display: grid; grid-template-columns: minmax(0,1fr) min(220px,48vw); grid-template-areas: "brand cookie"; column-gap: 12px; width: 100%; font-family: -apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif; }}
  .brand {{ grid-area: brand; min-width: 0; display: flex; flex-direction: column; align-items: flex-start; gap: 12px; }}
  .brand h1 {{ margin: 0; min-width: 0; overflow-wrap: anywhere; color: CanvasText; font-size: clamp(1.25rem,5.8vw,2.75rem); line-height: 1.15; }}
  .fortune-button {{ grid-area: cookie; justify-self: end; align-self: start; position: relative; display: block; margin: 2px 10px 0 0; width: min(122px,30vw); aspect-ratio: 3 / 1; padding: 0; border: 0; background: transparent; cursor: pointer; transition: width 300ms ease; }}
  .fortune-button.is-broken {{ width: min(216px,46vw); }}
  .fortune-button:focus-visible {{ outline: 3px solid #69a77a; outline-offset: 2px; border-radius: 12px; }}
  .cookie-half {{ position: absolute; inset: 0; background-image: url("data:image/png;base64,{fortune_cookie_data}"); background-size: 100% 100%; background-repeat: no-repeat; transition: transform 440ms cubic-bezier(.2,.8,.25,1); }}
  .cookie-left {{ clip-path: polygon(0 0,50% 0,50% 100%,0 100%); transform: translateX(1px) rotate(-1deg); }}
  .cookie-right {{ clip-path: polygon(50% 0,100% 0,100% 100%,50% 100%); transform: translateX(-1px) rotate(1deg); }}
  .fortune-button.is-broken .cookie-left {{ transform: translate(-10px,-4px) rotate(-5deg); }}
  .fortune-button.is-broken .cookie-right {{ transform: translate(10px,-4px) rotate(5deg); }}
  .cookie-fallback {{ display: none; position: absolute; inset: 0; place-content: center; font-size: 38px; line-height: 1; }}
  .fortune-button.no-cookie-image .cookie-half {{ display: none; }}
  .fortune-button.no-cookie-image .cookie-fallback {{ display: grid; }}
  .fortune-message {{ position: absolute; z-index: 1; top: 27%; left: 26%; width: 48%; height: 40%; box-sizing: border-box; display: grid; place-items: center; overflow: hidden; color: #514230; font-size: clamp(7px,1.8vw,9px); font-weight: 600; line-height: 1.08; text-align: center; overflow-wrap: anywhere; opacity: 0; visibility: hidden; transition: opacity 180ms ease; pointer-events: none; }}
  .fortune-message.is-active {{ visibility: visible; }}
  .fortune-message.is-visible {{ opacity: 1; }}
  @media (max-width: 520px) {{ .app-header {{ grid-template-columns: minmax(0,1fr) min(184px,56vw); column-gap: 6px; }} .fortune-button {{ width: min(108px,28vw); margin-right: 0; }} .fortune-button.is-broken {{ width: min(184px,56vw); }} .fortune-message {{ font-size: 7.5px; line-height: 1; }} }}
  @media (prefers-reduced-motion: reduce) {{ *, *::before, *::after {{ transition-duration: 0.01ms !important; animation-duration: 0.01ms !important; }} }}
</style>
<script>
  const messages = {json.dumps(fortune_messages, ensure_ascii=False)};
  const button = document.querySelector('.fortune-button');
  const message = document.querySelector('.fortune-message');
  const cookieHalves = document.querySelector('.cookie-left');
  const fortuneImage = new Image();
  let revealTimer = null;
  fortuneImage.onerror = () => button.classList.add('no-cookie-image');
  if ({'true' if fortune_cookie_data else 'false'}) {{
    fortuneImage.src = 'data:image/png;base64,{fortune_cookie_data}';
  }} else {{
    button.classList.add('no-cookie-image');
  }}
  button.addEventListener('click', () => {{
    if (revealTimer !== null) window.clearTimeout(revealTimer);
    const nextMessage = messages[Math.floor(Math.random() * messages.length)];
    message.classList.remove('is-visible');
    message.textContent = '';
    message.classList.remove('is-active');
    button.classList.remove('is-broken');
    void button.offsetWidth;
    button.classList.add('is-broken');
    const breakDuration = parseFloat(window.getComputedStyle(cookieHalves).transitionDuration) * 1000;
    revealTimer = window.setTimeout(() => {{
      message.textContent = nextMessage;
      message.classList.add('is-active');
      void message.offsetWidth;
      message.classList.add('is-visible');
    }}, breakDuration + 30);
  }});
</script>
"""
st.iframe(fortune_html, height="content", alt="면접 도우미와 포춘쿠키")
st.write("어떤 직무든 채용 공고와 나의 경험을 바탕으로 예상 질문을 만들고, 두 내용을 연결해 답변을 준비합니다.")
if not os.getenv("UPSTAGE_API_KEY"):
    st.warning("API 키가 없습니다. " + KEY_HELP)

job_post = st.text_area("채용 공고", placeholder="지원하는 직무의 공고 내용을 붙여 넣어 주세요.", key="job_post")
experience = st.text_area("나의 경험", placeholder="직무와 연결할 수 있는 경험을 적어 주세요.", key="experience")
if st.button("예상 질문 생성하기", type="primary", key="generate_questions"):
    if not job_post.strip() or not experience.strip():
        st.session_state.pop("generated_questions_answer", None)
        st.session_state.pop("generated_question_options", None)
        st.session_state.pop("analysis_answer", None)
        st.info("채용 공고와 나의 경험을 모두 입력해 주세요.")  # 빈 입력은 호출하지 않습니다
    else:
        text = f"채용 공고:\n{job_post.strip()}\n\n나의 경험:\n{experience.strip()}"
        answer = run_feature(feature_1, text)
        if answer:
            st.session_state["generated_questions_answer"] = answer
            st.session_state["generated_job_post"] = job_post.strip()
            st.session_state["generated_experience"] = experience.strip()
            st.session_state["generated_question_options"] = [
                re.sub(r"^\s*\d+[.)、]\s*", "", line).strip()
                for line in answer.splitlines()
                if re.match(r"^\s*\d+[.)、]\s*", line) and line.strip()
            ]
            st.session_state.pop("analysis_answer", None)

if st.session_state.get("generated_questions_answer"):
    st.subheader("예상 면접 질문")
    st.markdown(st.session_state["generated_questions_answer"])

st.divider()
with st.container(border=True):
    st.markdown("#### ⭐ 예상 질문 분석")
    st.caption("위에서 만든 질문을 선택하면 출제 의도, 공고와 경험의 연결점, 답변 핵심 내용을 알려 줍니다.")
    question_options = st.session_state.get("generated_question_options", [])
    selected_question = st.selectbox(
        "분석할 질문",
        question_options,
        index=None,
        placeholder="질문을 선택해 주세요",
        key="analysis_selected_question",
    )

    if st.button("선택한 질문 분석하기", type="primary", key="analyze_selected_question"):
        if not selected_question:
            st.info("분석할 예상 질문을 선택해 주세요.")
        elif not question_options:
            st.info("먼저 채용 공고와 나의 경험을 입력하고 예상 질문을 만들어 주세요.")
        else:
            answer = run_feature(
                feature_2,
                st.session_state["generated_job_post"],
                st.session_state["generated_experience"],
                selected_question.strip(),
            )
            if answer:
                st.session_state["analysis_answer"] = answer

    if st.session_state.get("analysis_answer"):
        st.subheader("질문 분석 결과")
        with st.container(border=True):
            st.markdown(st.session_state["analysis_answer"])
