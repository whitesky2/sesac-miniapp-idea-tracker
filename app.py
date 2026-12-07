# 미니 앱: Streamlit 화면 하나에 Solar 호출을 이은 앱입니다.
# 실행: uv run streamlit run app.py
# "바꿀 자리" 주석 세 곳을 내 주제에 맞게 바꿉니다.
import base64
import html
import json
import os
from pathlib import Path

import requests
import streamlit as st
from dotenv import load_dotenv

from solar import chat

# 바꿀 자리: SYSTEM_PROMPT 와 생성 파라미터
SYSTEM_PROMPT = (
    "너는 앱 아이디어 검색을 준비하는 도우미다. 입력이 앱 또는 서비스 아이디어인지 판별한다. "
    "아이디어라면 입력에 실제로 담긴 개념에서 한국어 검색 키워드를 1~3개 뽑는다. "
    "아이디어가 아니면 is_app_idea 를 false로 하고 keywords 는 빈 배열로 둔다. "
    '반드시 JSON 객체 하나만 반환한다. 형식: {"is_app_idea": true, "keywords": ["키워드"]}. '
    "입력에 없는 기능이나 사실은 추가하지 않는다."
)
MODEL = "solar-mini-4-5"
TEMPERATURE = 0.3  # 낮을수록 같은 입력에 비슷한 답이 나옵니다
MAX_TOKENS = 300  # 답 길이의 상한(토큰 수). 작으면 답이 중간에 잘립니다
APP_STORE_SEARCH_URL = "https://itunes.apple.com/search"

KEY_HELP = ".env 파일에 UPSTAGE_API_KEY=키 한 줄을 적고 저장합니다. 배포한 앱은 Streamlit Secrets 에 같은 이름으로 넣습니다."


# 바꿀 자리: 기능 함수 두 자리. 기능 1 은 예시입니다. 기능 2 는 같은 모양으로 이 아래에 만듭니다
def feature_1(text):
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": text},
    ]
    result = chat(messages, model=MODEL, temperature=TEMPERATURE, max_tokens=MAX_TOKENS)
    content = result["choices"][0]["message"]["content"]
    if not isinstance(content, str):
        raise ValueError("응답 형식이 올바르지 않습니다")
    content = content.strip()
    json_start = content.find("{")
    json_end = content.rfind("}")
    if json_start < 0 or json_end < json_start:
        raise ValueError("응답에 오류가 있습니다.")

    analysis = json.loads(content[json_start : json_end + 1])
    if not isinstance(analysis, dict) or not isinstance(analysis.get("is_app_idea"), bool):
        raise ValueError("응답 형식이 올바르지 않습니다")

    keywords = analysis.get("keywords")
    if not isinstance(keywords, list):
        raise ValueError("응답에 검색 키워드가 없습니다")
    analysis["keywords"] = list(
        dict.fromkeys(
            keyword.strip()
            for keyword in keywords
            if isinstance(keyword, str) and keyword.strip()
        )
    )[:3]
    return analysis


def search_app_store(keywords):
    response = requests.get(
        APP_STORE_SEARCH_URL,
        params={
            "term": " ".join(keywords),
            "entity": "software",
            "country": "kr",
            "limit": 20,
        },
        timeout=15,
    )
    response.raise_for_status()
    payload = response.json()
    if not isinstance(payload, dict) or not isinstance(payload.get("results", []), list):
        raise ValueError("앱스토어 응답 형식이 올바르지 않습니다")
    results = payload.get("results", [])
    # 스토어가 반환한 검색 순서를 유지하고, 실제 이름과 상세 링크가 있는 항목만 씁니다.
    return [
        app for app in results
        if isinstance(app, dict) and app.get("trackName") and app.get("trackViewUrl")
    ]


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


def run_feature(feature, *inputs):
    # 키를 확인하고 기능 함수를 호출합니다. 실패하면 한글 안내를 보이고 None 을 돌려줍니다
    # inputs 에는 기능 함수에 넘길 입력이 차례로 들어갑니다(예: run_feature(feature_1, text))
    if not os.getenv("UPSTAGE_API_KEY"):
        st.warning("API 키가 없어 호출하지 않았습니다. " + KEY_HELP)
        return None
    try:
        with st.spinner("앱 서비스를 찾아보고 있습니다."):
            return feature(*inputs)
    except (KeyError, IndexError, ValueError):  # 답이 예상과 다른 모양일 때
        st.error("답변에 오류가 있습니다. 잠시 뒤 다시 누릅니다.")
    except requests.RequestException as error:
        st.error(error_text(error))
    return None


load_dotenv(".env", override=True)  # 화면을 다시 그릴 때마다 .env 를 다시 읽습니다
background_image = base64.b64encode(
    (Path(__file__).parent / "assets" / "idea-discovery-background-cutout.png").read_bytes()
).decode("ascii")

# 바꿀 자리: 화면 글(탭 제목, 제목, 설명, 입력 칸 이름, 버튼 글자, 안내 문장)
st.set_page_config(page_title="아이디어 트래커", page_icon="●", layout="wide")
style_markup = """
    <style>
    body { background-color: black;}
    :root { color-scheme: dark; }
    [data-testid="stAppViewContainer"] {
      color: #fff;
      background-color: #000;
    }
    [data-testid="stMain"] {
      background-color: #000;
      background-image: linear-gradient(rgba(0,0,0,.18), rgba(0,0,0,.18)), url("data:image/png;base64,__IDEA_BACKGROUND__");
      background-position: center top, calc(100% - 220px) top;
      background-size: cover, auto 100vh;
      background-repeat: no-repeat, no-repeat;
      background-attachment: local, local;
    }
    [data-testid="stHeader"] { background: #000; }
    [data-testid="stHeader"] { visibility: hidden; height: 0; }
    [data-testid="stToolbar"], #MainMenu, footer { visibility: hidden; }
    [data-testid="stMainBlockContainer"] { max-width: 1500px; padding: 1rem 4.5vw 5rem; }
    [data-testid="stVerticalBlock"] { gap: 1.1rem; }
    .brandbar { display:flex; align-items:center; justify-content:space-between; gap:1rem; margin:0 0 5rem; }
    .brand { color:#fff; font:700 1.05rem/1.1 Arial,sans-serif; letter-spacing:-.04em; }
    .nav { display:flex; gap:.4rem; padding:.4rem; border:1px solid #343434; border-radius:999px; }
    .nav span, .region { color:#eee; font:500 .78rem/1 Arial,sans-serif; }
    .nav span { padding:.7rem 1rem; border-radius:999px; }
    .nav span:first-child { background:#fff; color:#000; }
    .region { background:#fff; color:#000; padding:.85rem 1.1rem; border-radius:999px; }
    .hero { padding:0 0 4.5rem; }
    .eyebrow { color:#aaa; font:600 .75rem/1.2 Arial,sans-serif; letter-spacing:.02em; margin:0 0 1.5rem; }
    .hero h1 { color:#fff; font:700 clamp(4rem,9vw,9rem)/.88 Arial,sans-serif; line-height:calc(.88em + 8px); letter-spacing:-.085em; margin:0; }
    .hero h1 span { color:#fff; }
    .hero h1 span span { color:#2929ff; }
    .hero-copy { color:#c5c5c5; font:400 clamp(1rem,1.45vw,1.3rem)/1.5 Arial,sans-serif; max-width:29rem; margin-top:2rem; }
    .search-panel { background:#fff; color:#111; padding:1.8rem 2rem; border:2px solid #fff; box-shadow:8px 8px 0 #2929ff; }
    .st-key-search_panel { background:#fff; color:#111; padding:1.8rem 2rem; border:2px solid #fff; border-radius:16px; box-shadow:8px 8px 0 #2929ff; }
    .search-panel h2 { color:#111; font:700 1.35rem/1.2 Arial,sans-serif; letter-spacing:-.04em; margin:0 0 .35rem; }
    .search-panel p { color:#555; font:400 .9rem/1.45 Arial,sans-serif; margin:0 0 1rem; }
    [data-testid="stForm"] { background:transparent; border:0; padding:0; }
    [data-testid="stTextArea"] label { color:#111 !important; font-weight:600; }
    [data-testid="stTextArea"] textarea { color:#111 !important; background:#f3f3f3 !important; border:1px solid #d4d4d4 !important; border-radius:0 !important; }
    [data-testid="stTextArea"] textarea:focus { border-color:#2929ff !important; box-shadow:0 0 0 1px #2929ff !important; }
    [data-testid="stFormSubmitButton"] button { width:100%; min-height:3.1rem; background:#000; color:#fff; border:2px solid #000; border-radius:0; font-weight:700; }
    [data-testid="stFormSubmitButton"] button:hover { background:#2929ff; color:#fff; border-color:#2929ff; }
    [data-testid="stAlert"] { border-radius:0; }
    .section-kicker { color:#aaa; font:600 .78rem/1.2 Arial,sans-serif; margin:2.5rem 0 .75rem; }
    .section-title { color:#fff; font:700 clamp(2.5rem,5vw,5rem)/.95 Arial,sans-serif; letter-spacing:-.075em; margin:0 0 1.5rem; }
    .keyword-row { display:flex; flex-wrap:wrap; gap:.5rem; margin:.4rem 0 1.5rem; }
    .keyword { background:#2929ff; color:#fff; padding:.55rem .85rem; font:600 .85rem/1 Arial,sans-serif; }
    .app-results-grid { display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); column-gap:32px; row-gap:32px; align-items:stretch; }
    .result-card { box-sizing:border-box; min-height:12rem; padding:1.35rem; background:#fff; color:#111; border:2px solid #111; border-radius:16px; box-shadow:6px 6px 0 #2929ff; display:flex; flex-direction:column; }
    .app-icon { display:block; width:72px; height:72px; object-fit:cover; border:1px solid #111; margin:0 0 1.2rem; }
    .result-card .result-title { display:block; min-width:0; max-width:100%; overflow:hidden; color:#111; font:700 1.2rem/1.2 Arial,sans-serif; letter-spacing:-.04em; margin:0 0 .7rem; white-space:nowrap; text-overflow:ellipsis; }
    .result-card p { color:#555; font:400 .88rem/1.45 Arial,sans-serif; margin:0 0 1.3rem; }
    .result-card a { display:inline-block; align-self:flex-start; margin-top:auto; color:#fff; background:#000; padding:.7rem .9rem; font:700 .8rem/1 Arial,sans-serif; text-decoration:none; }
    .result-card a:hover { background:#2929ff; }
    .next-step { margin-top:4rem; padding:2rem; border:1px solid #454545; display:flex; justify-content:space-between; gap:2rem; align-items:flex-end; }
    .next-step h2 { color:#fff; font:700 clamp(1.8rem,3vw,3rem)/1 Arial,sans-serif; letter-spacing:-.06em; margin:.6rem 0 0; }
    .next-step p { color:#aaa; max-width:27rem; margin:0; line-height:1.5; }
    @media (max-width: 760px) {
      [data-testid="stMainBlockContainer"] { padding:1rem 1.2rem 3rem; }
      [data-testid="stMain"] { background-position:center top, center top; background-size:cover, 100vw auto; }
      .brandbar { margin-bottom:3.4rem; }
      .nav { display:none; }
      .hero { padding-bottom:3rem; }
      .search-panel { margin-top:1rem; padding:1.3rem; }
      .app-results-grid { grid-template-columns:1fr; }
      .next-step { display:block; }
      .next-step p { margin-top:1rem; }
    }
    </style>
    <header class="brandbar">
      <div class="brand">아이디어 트래커</div>
    </header>
    """.replace("__IDEA_BACKGROUND__", background_image)
st.markdown(style_markup, unsafe_allow_html=True)

left, right = st.columns([1.12, 0.88], gap="large", vertical_alignment="center")
with left:
    st.markdown(
        """
        <section class="hero">
          <p class="eyebrow">앱 아이디어를 위한 첫 번째 걸음</p>
          <h1>이미 나온<br><span>앱</span>이<br>있을까?</h1>
          <p class="hero-copy">아이디어를 적으면 비슷한 앱 또는 서비스를 찾아드려요.</p>
        </section>
        """,
        unsafe_allow_html=True,
    )

with right:
    with st.container(key="search_panel"):
        st.markdown(
            '<h2 style="color:#111;font:700 1.35rem/1.2 Arial,sans-serif;letter-spacing:-.04em;margin:0 0 .35rem">아이디어 검색</h2><p style="color:#555;font:400 .9rem/1.45 Arial,sans-serif;margin:0 0 1rem">만들고 싶은 앱이나 서비스를 설명해 주세요.</p>',
            unsafe_allow_html=True,
        )
        with st.form("idea_search_form"):
            text = st.text_area("앱 또는 서비스 아이디어", height=150, placeholder="예: 영수증을 찍으면 지출을 분류하고 예산을 알려주는 가계부 앱")
            submitted = st.form_submit_button("비슷한 앱 검색하기")

if not os.getenv("UPSTAGE_API_KEY"):
    st.warning("API 키가 없습니다. " + KEY_HELP)

if submitted:
    if not text.strip():
        st.info("입력 칸이 비어 있습니다. 내용을 적은 뒤 다시 누릅니다.")  # 빈 입력은 호출하지 않습니다
    else:
        analysis = run_feature(feature_1, text)
        if analysis:
            if not analysis["is_app_idea"]:
                st.info("앱 또는 서비스 아이디어를 입력해 주세요. 입력 내용을 앱 아이디어로 판단하지 못했습니다.")
            elif not analysis["keywords"]:
                st.info("검색할 키워드를 찾지 못했습니다. 아이디어를 조금 더 구체적으로 적어 주세요.")
            else:
                keyword_html = "".join(
                    f'<span class="keyword">{html.escape(keyword)}</span>'
                    for keyword in analysis["keywords"]
                )
                st.markdown(
                    f'<p class="section-kicker">추출한 검색어</p><div class="keyword-row">{keyword_html}</div>',
                    unsafe_allow_html=True,
                )
                try:
                    with st.spinner("한국 앱스토어에서 검색하고 있습니다"):
                        apps = search_app_store(analysis["keywords"])
                except requests.RequestException:
                    st.error("애플 앱스토어에 연결하지 못했습니다. 잠시 뒤 다시 검색해 주세요.")
                    apps = None
                except ValueError:
                    st.error("애플 앱스토어가 예상과 다른 응답을 돌려줬습니다. 잠시 뒤 다시 검색해 주세요.")
                    apps = None

                if apps:
                    st.markdown(
                        '<p class="section-kicker">한국 애플 앱스토어 검색 결과</p><div class="section-title" role="heading" aria-level="2">이미 있는 앱</div>',
                        unsafe_allow_html=True,
                    )
                    result_cards = []
                    for app in apps:
                        name = html.escape(str(app["trackName"]))
                        seller = html.escape(str(app.get("sellerName") or "한국 앱스토어"))
                        url = html.escape(str(app["trackViewUrl"]), quote=True)
                        artwork_url = app.get("artworkUrl512") or app.get("artworkUrl100")
                        icon = ""
                        if isinstance(artwork_url, str) and artwork_url.startswith("https://"):
                            icon_url = html.escape(artwork_url, quote=True)
                            icon = f'<img class="app-icon" src="{icon_url}" alt="{name} 앱 아이콘">'
                        result_cards.append(
                            f'<article class="result-card">{icon}<div class="result-title" role="heading" aria-level="3">{name}</div><p>{seller}<br>한국 애플 앱스토어</p><a href="{url}" target="_blank" rel="noopener noreferrer">앱스토어에서 보기</a></article>'
                        )
                    st.markdown(
                        f'<div class="app-results-grid">{"".join(result_cards)}</div>',
                        unsafe_allow_html=True,
                    )
                elif apps == []:
                    st.info("앱스토어에서 관련 앱을 찾지 못했습니다. 다른 키워드로 다시 시도해 주세요.")
