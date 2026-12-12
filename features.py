"""AI 응답과 앱스토어 서버 응답을 처리하는 기능 모듈입니다."""
import json
from datetime import datetime
from pathlib import Path

import requests

from solar import chat


SYSTEM_PROMPT = (
    "너는 앱 아이디어 검색을 준비하는 도우미다. 입력이 앱 또는 서비스 아이디어인지 판별한다. "
    "아이디어라면 입력에 실제로 담긴 핵심 개념에서 한국어 검색어를 1~3개 뽑는다. "
    "각 검색어는 서로 독립적으로 검색할 수 있는 짧은 2~3어절 조합으로 만들고, 입력 문장 전체를 복사하지 않는다. "
    "아이디어가 아니면 is_app_idea 를 false로 하고 keywords 는 빈 배열로 둔다. "
    '반드시 JSON 객체 하나만 반환한다. 형식: {"is_app_idea": true, "keywords": ["키워드"]}. '
    "입력에 없는 기능이나 사실은 추가하지 않는다."
)
MODEL = "solar-mini-4-5"
TEMPERATURE = 0.3  # 낮을수록 같은 입력에 비슷한 답이 나옵니다
MAX_TOKENS = 300  # 답 길이의 상한(토큰 수). 작으면 답이 중간에 잘립니다
APP_STORE_SEARCH_URL = "https://itunes.apple.com/search"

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
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": text},
    ]
    # 내가 설명한 아이디어 텍스트에서 검색어 3개를 뽑는 chat
    result = chat(messages, model=MODEL, temperature=TEMPERATURE, max_tokens=MAX_TOKENS)
    content = result["choices"][0]["message"]["content"]
    analysis = parse_solar_json_object(
        content, "아이디어 판별·검색어 추출", ("is_app_idea", "keywords")
    )
    if not isinstance(analysis, dict) or not isinstance(analysis.get("is_app_idea"), bool):
        raise ValueError("응답 형식이 올바르지 않습니다")

    keywords = analysis.get("keywords")
    if not isinstance(keywords, list):
        raise ValueError("응답에 검색 키워드가 없습니다")
    analysis["keywords"] = list(
        dict.fromkeys(
            " ".join(keyword.split()[:3])
            for keyword in keywords
            if isinstance(keyword, str) and keyword.strip()
        )
    )[:3]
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

    messages = [
        {
            "role": "system",
            "content": (
                "너는 앱 아이디어와 앱스토어 검색 결과의 유사도를 비교한다. "
                "각 앱의 앱스토어 설명과 사용자 아이디어에 실제로 적힌 기능만 근거로 0~100 정수 점수를 매긴다. "
                "점수는 기능과 해결하려는 문제의 겹치는 정도를 나타내며, 앱 이름만으로 추측하지 않는다. "
                "설명이 부족하면 해당 앱은 결과에서 제외한다. "
                "입력된 모든 앱을 results에 각각 한 번씩 포함하고 track_id를 입력과 동일하게 반환한다. "
                '반드시 JSON 객체 하나만 반환한다. 형식: {"results":[{"track_id":"앱 ID","similarity":0}]}'
            ),
        },
        {
            "role": "user",
            "content": json.dumps(
                {"idea": idea, "apps": candidates}, ensure_ascii=False
            ),
        },
    ]
    result = chat(
        messages,
        model=MODEL,
        temperature=0.1,
        max_tokens=max(1200, len(candidates) * 30),
        response_format={
            "type": "json_schema",
            "json_schema": {
                "name": "app_similarity_scores",
                "strict": True,
                "schema": {
                    "type": "object",
                    "properties": {
                        "results": {
                            "type": "array",
                            "items": {
                                "type": "object",
                                "properties": {
                                    "track_id": {"type": "string"},
                                    "similarity": {"type": "integer"},
                                },
                                "required": ["track_id", "similarity"],
                                "additionalProperties": False,
                            },
                        }
                    },
                    "required": ["results"],
                    "additionalProperties": False,
                },
            },
        },
    )
    try:
        analysis = parse_ai_json(result, "앱 유사도 계산", ("results",))
    except SolarJSONParseError:
        choices = result.get("choices") if isinstance(result, dict) else None
        choice = choices[0] if isinstance(choices, list) and choices else {}
        message = choice.get("message") if isinstance(choice, dict) else {}
        message = message if isinstance(message, dict) else {}
        usage = result.get("usage") if isinstance(result, dict) else {}
        usage = usage if isinstance(usage, dict) else {}
        content = message.get("content")
        diagnostic = {
            "candidate_count": len(candidates),
            "request_content_chars": len(messages[-1]["content"]),
            "max_tokens": max(1200, len(candidates) * 30),
            "model": result.get("model"),
            "finish_reason": choice.get("finish_reason"),
            "message_keys": sorted(message.keys()),
            "content_chars": len(content) if isinstance(content, str) else None,
            "usage": {
                key: usage[key]
                for key in ("prompt_tokens", "completion_tokens", "total_tokens")
                if key in usage
            },
        }
        log_solar_json_error(
            "앱 유사도 계산 진단",
            json.dumps(diagnostic, ensure_ascii=False),
        )
        raise
    ranked_items = analysis.get("results")
    if not isinstance(ranked_items, list):
        detail = "일치율 분석 결과의 results 항목이 배열이 아닙니다."
        logged = log_solar_json_error("앱 유사도 계산", detail)
        log_notice = "자세한 내용은 log.txt를 확인해 주세요." if logged else "log.txt에 오류를 기록하지 못했습니다."
        raise SolarJSONParseError(f"{detail} {log_notice}")

    score_by_id = {}
    for item in ranked_items:
        if not isinstance(item, dict):
            continue
        track_id = str(item.get("track_id", ""))
        score = item.get("similarity")
        if track_id and isinstance(score, (int, float)) and not isinstance(score, bool):
            score_by_id[track_id] = max(0, min(100, round(score)))

    candidate_ids = {candidate["track_id"] for candidate in candidates}
    missing_score_count = len(candidate_ids - score_by_id.keys())
    if missing_score_count:
        choices = result.get("choices") if isinstance(result, dict) else None
        choice = choices[0] if isinstance(choices, list) and choices else {}
        usage = result.get("usage") if isinstance(result, dict) else {}
        usage = usage if isinstance(usage, dict) else {}
        diagnostic = {
            "candidate_count": len(candidates),
            "returned_items_count": len(ranked_items),
            "valid_score_count": len(score_by_id),
            "missing_score_count": missing_score_count,
            "max_tokens": max(1200, len(candidates) * 30),
            "finish_reason": choice.get("finish_reason") if isinstance(choice, dict) else None,
            "usage": {
                key: usage[key]
                for key in ("prompt_tokens", "completion_tokens", "total_tokens")
                if key in usage
            },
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
    description = str(app.get("description", "")).strip()
    if not description:
        return None
    messages = [
        {
            "role": "system",
            "content": (
                "너는 앱 기획 비교 분석가다. 제공된 사용자 아이디어와 한국 애플 앱스토어의 앱 설명만 근거로 분석한다. "
                "앱 설명에 없는 기능, 사실, 장점은 추측하지 않는다. 확인할 수 없으면 해당 배열을 비우고 reason에 이유를 쓴다. "
                "각 배열 항목은 짧은 한국어 문장으로 작성하고, 공통점과 차이점을 구체적으로 비교한다. "
                '반드시 JSON 객체 하나만 반환한다. 형식: {"key_features":["주요 기능"],"common_points":["공통점"],"differences":["차이점"],"reason":""}'
            ),
        },
        {
            "role": "user",
            "content": json.dumps(
                {
                    "idea": idea,
                    "app": {
                        "name": app.get("trackName", ""),
                        "description": description[:5000],
                    },
                },
                ensure_ascii=False,
            ),
        },
    ]
    result = chat(messages, model=MODEL, temperature=0.2, max_tokens=700)
    analysis = parse_ai_json(
        result, "앱 주요 기능·공통점·차이점 분석",
        ("key_features", "common_points", "differences"),
    )
    for key in ("key_features", "common_points", "differences"):
        values = analysis.get(key)
        if not isinstance(values, list):
            raise ValueError("비교 분석 결과 형식이 올바르지 않습니다")
        analysis[key] = [value.strip() for value in values if isinstance(value, str) and value.strip()][:4]
    reason = analysis.get("reason", "")
    analysis["reason"] = reason.strip() if isinstance(reason, str) else ""
    return analysis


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
