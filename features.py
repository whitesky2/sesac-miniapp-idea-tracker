"""AI 응답과 앱스토어 서버 응답을 처리하는 기능 모듈입니다."""
import json
import os
from datetime import datetime
from pathlib import Path
from dotenv import load_dotenv
from langchain_upstage import ChatUpstage
from langchain_core.messages import HumanMessage, SystemMessage
from model.feature1_response import Feature1Response
from model.feature2_response import Feature2Response
from model.rank_app_response import RankAppResponse

import requests

from solar import chat

MODEL = "solar-mini-4-5"
TEMPERATURE = 0.3  # 낮을수록 같은 입력에 비슷한 답이 나옵니다
MAX_TOKENS = 300  # 답 길이의 상한(토큰 수). 작으면 답이 중간에 잘립니다
APP_STORE_SEARCH_URL = "https://itunes.apple.com/search"

load_dotenv(".env", override=True)

API_KEY = os.getenv("UPSTAGE_API_KEY")
if API_KEY:
    llm = ChatUpstage(model="solar-mini-4-5", base_url="https://api.upstage.ai/v1", api_key=API_KEY, temperature=TEMPERATURE)
    print("LLM 준비 완료")
else:
    print(".env 파일에 UPSTAGE_API_KEY=키 한 줄을 적고 저장한 뒤 이 셀을 다시 실행합니다.")

class SolarJSONParseError(ValueError):
    """Solar 응답의 JSON을 읽지 못했을 때 표시할 오류입니다."""


def log_solar_json_error(operation, detail):
    timestamp = datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S %z")
    log_path = Path(__file__).with_name("log.txt")
    try:
        with log_path.open("a", encoding="utf-8") as log_file:
            log_file.write(f"\n[{timestamp}] {operation}\n{detail}\n")
        return True
    except OSError:
        # 로그 파일을 쓸 수 없어도 화면에는 파싱 오류를 알립니다.
        return False


def parse_solar_json_object(content, operation, expected_keys=()):
    if not isinstance(content, str):
        detail = "Solar 응답 내용이 문자열 형식이 아닙니다."
        logged = log_solar_json_error(operation, detail)
        log_notice = "자세한 내용은 log.txt를 확인해 주세요." if logged else "log.txt에 오류를 기록하지 못했습니다."
        raise SolarJSONParseError(f"{detail} {log_notice}")

    decoder = json.JSONDecoder()
    parse_errors = []
    valid_objects = []
    for start, character in enumerate(content):
        if character != "{":
            continue
        try:
            parsed, _ = decoder.raw_decode(content, start)
        except json.JSONDecodeError as error:
            parse_errors.append(error)
            continue
        if isinstance(parsed, dict):
            if not expected_keys or all(key in parsed for key in expected_keys):
                return parsed
            valid_objects.append(parsed)

    if valid_objects:
        missing_keys = [
            key for key in expected_keys if key not in valid_objects[0]
        ]
        response_keys = sorted(valid_objects[0].keys())
        detail = (
            "JSON 객체에서 필수 항목 누락: " + ", ".join(missing_keys)
            + "; 응답 JSON 키: " + (", ".join(response_keys) or "없음")
            if missing_keys
            else ""
        )
        if detail:
            logged = log_solar_json_error(operation, detail)
            log_notice = "자세한 내용은 log.txt를 확인해 주세요." if logged else "log.txt에 오류를 기록하지 못했습니다."
            raise SolarJSONParseError(f"{detail}. {log_notice}")
        return valid_objects[0]

    if parse_errors:
        error = max(parse_errors, key=lambda item: item.pos)
        if error.msg == "Expecting ',' delimiter":
            cause = "쉼표가 필요한 위치"
        elif error.msg == "Expecting ':' delimiter":
            cause = "콜론이 필요한 위치"
        elif "property name" in error.msg:
            cause = "객체의 키를 큰따옴표로 감싸야 하는 위치"
        elif "Unterminated string" in error.msg:
            cause = "문자열의 닫는 따옴표가 필요한 위치"
        elif "Expecting value" in error.msg:
            cause = "JSON 값이 필요한 위치"
        else:
            cause = "JSON 구문을 확인해야 하는 위치"
        detail = f"{error.lineno}행 {error.colno}열: {cause}"
    else:
        detail = "Solar 응답에서 JSON 객체를 찾지 못했습니다."

    logged = log_solar_json_error(operation, detail)
    log_notice = "자세한 내용은 log.txt를 확인해 주세요." if logged else "log.txt에 오류를 기록하지 못했습니다."
    raise SolarJSONParseError(
        f"Solar 응답을 JSON으로 해석하지 못했습니다 ({detail}). {log_notice}"
    )

# 키워드를 뽑는 함수
def feature_1(text):
    SYSTEM_PROMPT = """
    [역할]
    당신은 앱 아이디어 검색을 준비하는 도우미입니다. 입력이 앱 또는 서비스 아이디어인지 판별합니다.

    [배경]
    결과를 받아보는 사람은 예비 창업자 또는 앱 서비스를 기획중인 기획자입니다.

    [할 일]
    사용자가 입력한 텍스트가 아이디어라면 입력에 실제로 담긴 핵심 개념에서 한국어 검색어를 1~3개 뽑습니다.

    [출력 형식]
    - 각 검색어는 서로 독립적으로 검색할 수 있는 짧은 2~3어절 조합으로 만들고, 입력 문장 전체를 복사하지 않습니다.
    - 입력에 없는 기능이나 사실은 추가하지 않습니다.
    """

    info_llm = llm.with_structured_output(Feature1Response)
    analysis = info_llm.invoke([SystemMessage(SYSTEM_PROMPT), HumanMessage(text)])

    return analysis


def search_app_store(keywords):
    search_terms = []
    seen_terms = set()
    for keyword in keywords:
        if not isinstance(keyword, str) or not keyword.strip():
            continue
        term = " ".join(keyword.split()[:3])
        term_key = term.casefold()
        if term_key not in seen_terms:
            seen_terms.add(term_key)
            search_terms.append(term)

    query_results = []
    successful_queries = 0
    query_errors = []
    for term in search_terms:
        try:
            response = requests.get(
                APP_STORE_SEARCH_URL,
                params={
                    "term": term,
                    "entity": "software",
                    "country": "kr",
                    "limit": 200,
                },
                timeout=15,
            )
            response.raise_for_status()
            payload = response.json()
            if not isinstance(payload, dict) or not isinstance(payload.get("results", []), list):
                raise ValueError("앱스토어 응답 형식이 올바르지 않습니다")
            successful_queries += 1
            query_results.append([
                app for app in payload.get("results", [])
                if isinstance(app, dict) and app.get("trackName") and app.get("trackViewUrl")
            ])
        except (requests.RequestException, ValueError) as error:
            query_errors.append(error)

    if not successful_queries and query_errors:
        raise query_errors[0]

    # 키워드별 결과를 번갈아 합쳐 특정 검색어가 목록을 독점하지 않도록 합니다.
    merged_results = []
    seen_apps = set()
    max_results_per_query = max((len(results) for results in query_results), default=0)
    for result_index in range(max_results_per_query):
        for results in query_results:
            if result_index >= len(results):
                continue
            app = results[result_index]
            app_key = str(app.get("trackId") or app["trackViewUrl"])
            if app_key in seen_apps:
                continue
            seen_apps.add(app_key)
            merged_results.append(app)
    return merged_results


def parse_ai_json(result, operation, expected_keys=()):
    content = result["choices"][0]["message"]["content"]
    return parse_solar_json_object(content, operation, expected_keys)


def rank_app_results(idea, apps):
    candidates = [
        {
            "track_id": str(app.get("trackId", "")),
            "name": str(app.get("trackName", "")),
            "description": str(app.get("description", ""))[:1200],
        }
        for app in apps
        if app.get("trackId") and app.get("trackName") and str(app.get("description", "")).strip()
    ]
    if not candidates:
        return [{**app, "similarity_score": None} for app in apps]

    SYSTEM_PROMPT = """
    [역할]
    당신은 앱 아이디어와 앱스토어 검색 결과의 유사도를 비교하는 역할입니다.

    [배경]
    결과를 받아보는 사람은 예비 창업자나 서비스 기획자입니다.

    [할 일]
    앱 아디이어와 각 앱의 앱스토어 설명에 실제로 적힌 기능만 근거로 0~100 정수 점수를 매깁니다.

    [출력 형식]
    - 점수는 기능과 해결하려는 문제의 겹치는 정도를 나타내며, 앱 이름만으로 추측하지 않습니다.
    - 입력된 각 앱을 results에 한 번씩 포함하고 track_id는 입력과 동일하게 반환합니다.
    - 앱 설명에 근거해 점수를 매기며, 앱 이름만으로 추측하지 않습니다.
    - 설명이 부족하면 해당 앱은 결과에서 제외합니다.
    """

    ranker = llm.with_structured_output(RankAppResponse)
    response = ranker.invoke([
        SystemMessage(SYSTEM_PROMPT),
        HumanMessage(content=json.dumps(
            {"idea": idea, "apps": candidates}, ensure_ascii=False
        )),
    ])

    score_by_id = {}
    for item in response.results:
        track_id = item.track_id
        if track_id:
            score_by_id[track_id] = max(0, min(100, round(item.similarity)))

    candidate_ids = {candidate["track_id"] for candidate in candidates}
    missing_score_count = len(candidate_ids - score_by_id.keys())
    if missing_score_count:
        diagnostic = {
            "candidate_count": len(candidates),
            "returned_items_count": len(response.results),
            "valid_score_count": len(score_by_id),
            "missing_score_count": missing_score_count,
        }
        log_solar_json_error(
            "앱 유사도 계산 일부 누락 진단",
            json.dumps(diagnostic, ensure_ascii=False),
        )

    ordered = [
        {**app, "similarity_score": score_by_id.get(str(app.get("trackId", "")))}
        for app in apps
    ]
    return [item for _, item in sorted(
        enumerate(ordered),
        key=lambda pair: (
            pair[1]["similarity_score"] is not None,
            pair[1]["similarity_score"] if pair[1]["similarity_score"] is not None else -1,
            -pair[0],
        ),
        reverse=True,
    )]


def feature_2(idea, app):
    SYSTEM_PROMPT = """
    [역할]
    당신은 앱 기획 비교 분석가입니다.

    [배경]
    결과를 받는 사람은 예비 창업자 또는 서비스 기획자

    [할 일]
    제공된 아이디어 데이터와 앱 설명을 근거로 얼마나 유사한 서비스인지 분석합니다.

    [출력 형식]
    - 앱 설명에 없는 기능, 사실, 장점은 추측하지 않는다. 확인할 수 없으면 해당 배열을 비우고 reason에 이유를 쓴다.
    - 각 배열 항목은 짧은 한국어 문장으로 작성하고, 공통점과 차이점을 구체적으로 비교한다.
    - 반드시 JSON 객체 하나만 반환한다. 형식: {"key_features":["주요 기능"],"common_points":["공통점"],"differences":["차이점"],"reason":""}'
    """

    description = str(app.get("description", "")).strip()
    if not description:
        return None

    feature2_llm = llm.with_structured_output(Feature2Response)
    response = feature2_llm.invoke([
            SystemMessage(SYSTEM_PROMPT),
            HumanMessage(content=json.dumps(
                {
                    'idea': idea,
                    'app': {
                        'name': app.get("trackName", ""),
                        'description': description[:5000]
                    }
                },
                ensure_ascii=False
            ))
        ]
    )

    return response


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
        return f"응답을 받지 못했습니다.(상태 코드 {code}). 잠시 뒤 다시 누릅니다."
    return "서버에 연결하지 못했습니다. 인터넷 연결을 확인하고 다시 누릅니다."
