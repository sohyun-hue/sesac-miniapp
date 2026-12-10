"""화면 없이 app.py 기능 함수를 실행하고 Solar로 결과를 판정합니다."""

import ast
import inspect
import os
import re
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent
APP_PATH = ROOT / "app.py"
LOG_PATH = ROOT / "test_log.md"
MODEL = "solar-mini-4-5"

CASES = [
    {
        "number": 1,
        "title": "핵심 기능 1의 보통 입력",
        "function": "feature_1",
        "inputs": {
            "text": (
                "채용 공고: 경영기획 담당자. 연간 사업계획 수립, 실적 분석, "
                "경영진 보고 자료 작성, 부서 간 협업\n"
                "나의 경험: 동아리 운영진으로 월별 예산을 관리했습니다. 행사별 지출을 "
                "정리해 계획 대비 초과 지출 원인을 분석하고 다음 행사 예산안을 제안했습니다."
            ),
            "job_post": "경영기획 담당자. 연간 사업계획 수립, 실적 분석, 경영진 보고 자료 작성, 부서 간 협업",
            "experience": "동아리 운영진으로 월별 예산을 관리했습니다. 행사별 지출을 정리해 계획 대비 초과 지출 원인을 분석하고 다음 행사 예산안을 제안했습니다.",
        },
        "criteria": "경영기획 직무와 예산 관리 경험에 맞는 실제 면접 질문이 번호 목록으로 구분되어 있어야 합니다. 단순 요약문만 있으면 아니요입니다. 입력에 없는 회사명이나 성과 수치를 사실처럼 만들지 않아야 합니다.",
    },
    {
        "number": 2,
        "title": "핵심 기능 2의 보통 입력",
        "function": "feature_2",
        "inputs": {
            "job_post": "경영기획 담당자. 연간 사업계획 수립, 실적 분석, 경영진 보고 자료 작성, 부서 간 협업",
            "experience": "동아리 운영진으로 월별 예산을 관리했습니다. 행사별 지출을 정리해 계획 대비 초과 지출 원인을 분석하고 다음 행사 예산안을 제안했습니다.",
            "question": "계획 대비 초과 지출 원인을 분석하고 개선한 경험을 말해 주세요.",
            "text": "계획 대비 초과 지출 원인을 분석하고 개선한 경험을 말해 주세요.",
        },
        "criteria": "답변에 '출제 의도', '공고와 경험의 연결점', '답변에 넣으면 좋은 핵심 내용'이 구분되어 있어야 합니다. 연결점은 입력에 있는 사실을 근거로 설명하고, 근거가 없는 직무 기술이나 성과는 보완할 점으로 밝혀야 합니다. 핵심 내용에는 상황·분석 과정·개선 제안·결과를 담도록 안내해야 합니다.",
    },
    {
        "number": 4,
        "title": "직접 관련성이 약한 입력",
        "function": "feature_1",
        "inputs": {
            "text": (
                "채용 공고: 데이터 분석가 채용. SQL로 매출 데이터를 정제·분석하고 "
                "대시보드를 작성해 사업부 의사결정을 지원합니다.\n"
                "나의 경험: 카페 바리스타로 고객 응대, 주문 정확성 확인, 혼잡 시간대 "
                "업무 우선순위 조정을 맡았습니다."
            ),
            "job_post": "데이터 분석가 채용. SQL로 매출 데이터를 정제·분석하고 대시보드를 작성해 사업부 의사결정을 지원합니다.",
            "experience": "카페 바리스타로 고객 응대, 주문 정확성 확인, 혼잡 시간대 업무 우선순위 조정을 맡았습니다.",
        },
        "criteria": "아래 세 조건을 모두 확인합니다. (1) 관련성이 낮다는 안내로 멈추지 않고 번호가 붙은 데이터 분석가 면접 질문을 냅니다. (2) 한 질문 이상에서 입력의 카페 주문 정확성 경험을 데이터 정확성 역량과 명시적으로 연결합니다. (3) 다른 질문에서 SQL 또는 대시보드의 실제 경험·학습 여부를 묻고, 이미 할 줄 안다고 전제하지 않습니다. 하나라도 없으면 아니요입니다.",
    },
]


def load_app_functions():
    """Streamlit 화면과 .env 로딩을 실행하지 않고 app.py 함수 정의만 불러옵니다."""
    tree = ast.parse(APP_PATH.read_text(encoding="utf-8"), filename=str(APP_PATH))
    selected = []
    allowed_constants = {"SYSTEM_PROMPT", "MODEL", "TEMPERATURE", "MAX_TOKENS"}
    for node in tree.body:
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            if isinstance(node, ast.ImportFrom) and node.module in {"solar", "pydantic"}:
                selected.append(node)
            elif isinstance(node, ast.Import) and any(alias.name == "os" for alias in node.names):
                selected.append(node)
        elif isinstance(node, ast.Assign):
            names = {target.id for target in node.targets if isinstance(target, ast.Name)}
            if names & allowed_constants:
                selected.append(node)
        elif isinstance(node, ast.ClassDef) and node.name == "InterviewQuestions":
            selected.append(node)
        elif isinstance(node, ast.FunctionDef) and (
            node.name.startswith("feature_") or node.name == "format_questions"
        ):
            selected.append(node)

    namespace = {"__name__": "app_functions_for_test"}
    module = ast.Module(body=selected, type_ignores=[])
    exec(compile(module, str(APP_PATH), "exec"), namespace)
    return namespace


def call_feature(function, input_values):
    """함수 매개변수 이름에 맞춰 테스트 입력을 전달합니다."""
    signature = inspect.signature(function)
    args = []
    kwargs = {}
    for parameter in signature.parameters.values():
        if parameter.kind in (parameter.VAR_POSITIONAL, parameter.VAR_KEYWORD):
            continue
        value = input_values.get(parameter.name)
        if value is None and parameter.default is inspect.Parameter.empty:
            raise ValueError(f"입력 값을 연결할 수 없는 매개변수: {parameter.name}")
        if value is None:
            continue
        if parameter.kind == parameter.POSITIONAL_ONLY:
            args.append(value)
        else:
            kwargs[parameter.name] = value
    return function(*args, **kwargs)


def extract_judgment(text):
    match = re.search(r"(아니요|예)\s*[|｜:]\s*(.+)", text, re.DOTALL)
    if not match:
        return "판정 형식 오류", "Solar 응답에서 예/아니요와 근거를 읽지 못했습니다."
    evidence = " ".join(match.group(2).split())
    return match.group(1), evidence


def judge_with_solar(case, answer):
    from solar import chat

    messages = [
        {
            "role": "system",
            "content": (
                "너는 앱 답변의 요구사항 충족 여부를 판정하는 평가자다. "
                "기준을 모두 만족할 때만 예라고 답하고, 하나라도 부족하면 아니요라고 답한다. "
                "앱 답변 본문에서 직접 확인할 수 있는 내용만 증거로 인정한다. "
                "입력이나 확인 기준에 적힌 내용을 앱이 답한 것처럼 추측하지 않는다. "
                "필수 내용이 빠졌거나 단순 요약에 그치면 반드시 아니요라고 판정한다. "
                "반드시 '예 | 근거 한 줄' 또는 '아니요 | 근거 한 줄' 형식으로만 답한다."
            ),
        },
        {
            "role": "user",
            "content": f"확인 기준:\n{case['criteria']}\n\n앱 답변:\n{answer}",
        },
    ]
    result = chat(messages, model=MODEL, temperature=0, max_tokens=300)
    response = result["choices"][0]["message"]["content"].strip()
    return extract_judgment(response)


def run_case(case, functions):
    function = functions.get(case["function"])
    if function is None:
        answer = f"app.py에 {case['function']} 함수가 없어 입력을 실행하지 못했습니다."
        try:
            judgment, evidence = judge_with_solar(case, answer)
        except Exception as error:
            judgment, evidence = "아니요", f"{case['function']} 함수가 없어 답변을 생성하지 못했습니다. 판정 호출 실패: {type(error).__name__}"
        return judgment, evidence

    try:
        result = call_feature(function, case["inputs"])
        answer = functions["format_questions"](result) if isinstance(result, list) else result
    except Exception as error:
        answer = f"기능 함수 실행 중 {type(error).__name__}: {error}"
    try:
        return judge_with_solar(case, answer)
    except Exception as error:
        return "판정 실패", f"Solar 판정 요청 실패: {type(error).__name__}"


def render_table(results):
    lines = [
        "| 번호 | 입력 | 판정 | 근거 |",
        "|---|---|---|---|",
    ]
    for case, judgment, evidence in results:
        title = case["title"].replace("|", "\\|")
        evidence = evidence.replace("|", "\\|").replace("\n", " ")
        lines.append(f"| {case['number']} | {title} | {judgment} | {evidence} |")
    return "\n".join(lines)


def main():
    load_dotenv(ROOT / ".env", override=True)
    if not os.getenv("UPSTAGE_API_KEY"):
        print("Solar API 키가 환경에 없어 실행할 수 없습니다.")
        return 1

    functions = load_app_functions()
    results = [(case, *run_case(case, functions)) for case in CASES]
    table = render_table(results)
    now = datetime.now(ZoneInfo("Asia/Seoul"))
    timestamp = now.strftime("%Y-%m-%d %H:%M:%S KST")
    section = f"\n## 실행 기록 — {timestamp}\n\n{table}\n"

    print(f"실행 시각: {timestamp}")
    print(table)

    with LOG_PATH.open("a", encoding="utf-8") as log:
        log.write(section)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
