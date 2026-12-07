# 미니 앱: Streamlit 화면 하나에 Solar 호출을 이은 앱입니다.
# 실행: uv run streamlit run app.py
# "바꿀 자리" 주석 세 곳을 내 주제에 맞게 바꿉니다.
import os
import re

import requests
import streamlit as st
from dotenv import load_dotenv

from solar import chat

# 바꿀 자리: SYSTEM_PROMPT 와 생성 파라미터
SYSTEM_PROMPT = """너는 경영기획·전략기획 직무 면접을 준비하는 취업준비생을 돕는 면접 질문 도우미다.
먼저 채용 공고가 경영기획·전략기획 직무와 관련 있는지 확인한다.
공고가 경영기획·전략기획 직무와 관련이 없으면 질문을 만들지 않고 "입력 내용이 경영기획·전략기획 면접과 관련이 낮아 보여요. 공고와 경험을 다시 확인해 주세요."라고만 쓴다.
관련이 있을 때만 사용자가 입력한 채용 공고와 경험을 근거로 예상 면접 질문을 한국어로 정확히 5개 만든다.
공고 기반 질문 3개와 경험 기반 질문 2개로 구성한다.
공고 기반 질문은 공고에 적힌 업무나 요구 역량을 언급하며 묻는다.
경험 기반 질문은 사용자가 입력한 경험의 구체적인 내용(활동, 역할, 상황)을 언급하며 경영기획·전략기획 역량과 연결해 묻는다.
각 질문은 "1. "처럼 번호를 붙이고 한 줄에 한 문장만 쓴다.
인사말, 제목, 서론, 결론, 질문에 대한 설명을 추가하지 않는다.
입력에 없는 회사명, 경력, 성과 수치를 만들지 않는다."""
MODEL = "solar-mini-4-5"
TEMPERATURE = 0.3  # 낮을수록 같은 입력에 비슷한 답이 나옵니다
MAX_TOKENS = 1000  # 답 길이의 상한(토큰 수). 작으면 답이 중간에 잘립니다

KEY_HELP = ".env 파일에 UPSTAGE_API_KEY=키 한 줄을 적고 저장합니다. 배포한 앱은 Streamlit Secrets 에 같은 이름으로 넣습니다."


# 바꿀 자리: 기능 함수 두 자리. 기능 1 은 예시입니다. 기능 2 는 같은 모양으로 이 아래에 만듭니다
def feature_1(text):
    job_post = text.split("나의 경험:", maxsplit=1)[0]
    normalized_job_post = job_post.lower()
    direct_terms = (
        "경영기획", "전략기획", "경영 전략", "사업계획", "경영진 보고",
        "실적 분석", "관리회계", "성과관리", "연간 계획", "경영 분석",
        "전략 수립", "운영 계획", "kpi",
    )
    context_terms = (
        "경영", "전략", "사업", "예산", "실적", "재무", "손익", "성과", "kpi", "관리회계",
    )
    planning_actions = ("기획", "계획", "수립", "분석", "관리", "편성", "예측", "조정", "보고")
    is_relevant = any(term in normalized_job_post for term in direct_terms) or (
        any(term in normalized_job_post for term in context_terms)
        and any(term in normalized_job_post for term in planning_actions)
    )
    if not is_relevant:
        return "입력 내용이 경영기획·전략기획 면접과 관련이 낮아 보여요. 공고와 경험을 다시 확인해 주세요."

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": text},
    ]
    result = chat(messages, model=MODEL, temperature=TEMPERATURE, max_tokens=MAX_TOKENS)
    return result["choices"][0]["message"]["content"]


def feature_2(job_post, experience, question):
    system_prompt = """너는 경영기획·전략기획 면접 질문 분석 도우미다.
사용자가 준 채용 공고, 지원자 경험, 선택한 질문만 근거로 답한다.
회사명, 경력, 성과 수치, 실제로 하지 않은 행동이나 결과를 만들어 내지 않는다.
질문이 채용 공고와 무관하면 "입력 내용이 경영기획·전략기획 면접과 관련이 낮아 보여요. "
"공고와 경험을 다시 확인해 주세요."라고 먼저 알린다.
한국어로 답하고 아래 두 제목을 사용한다.
## 출제 의도
질문으로 확인하려는 직무 역량을 설명한다.
## 답변에 넣으면 좋은 핵심 내용
상황, 분석 과정, 개선 제안, 결과를 각각 구체적인 항목으로 안내한다.
경험에 없는 결과나 수치는 지어내지 말고, 사용자가 실제 사실을 덧붙이도록 안내한다."""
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
st.title("면접 질문 도우미")
st.write("채용 공고와 나의 경험으로 예상 질문을 만들고, 답변 준비에 필요한 핵심 내용을 살펴봅니다.")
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
    st.caption("위에서 만든 예상 질문을 선택하면 출제 의도와 답변의 핵심 내용을 알려 줍니다.")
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
