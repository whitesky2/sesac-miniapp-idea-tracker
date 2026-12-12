# 미니 앱: Streamlit 화면 하나에 Solar 호출을 이은 앱입니다.
# 실행: uv run streamlit run app.py
# "바꿀 자리" 주석 세 곳을 내 주제에 맞게 바꿉니다.
import base64
import html
import os
from pathlib import Path

import requests
import streamlit as st
from dotenv import load_dotenv

from features import (
    SolarJSONParseError,
    error_text,
    feature_1,
    feature_2,
    log_solar_json_error,
    rank_app_results,
    search_app_store,
)

# 바꿀 자리: SYSTEM_PROMPT 와 생성 파라미터는 features.py 에서 설정합니다
KEY_HELP = ".env 파일에 UPSTAGE_API_KEY=키 한 줄을 적고 저장합니다. 배포한 앱은 Streamlit Secrets 에 같은 이름으로 넣습니다."

# 바꿀 자리: 기능 함수는 features.py 에 추가합니다
def run_feature(feature, *inputs):
    # 키를 확인하고 기능 함수를 호출합니다. 실패하면 한글 안내를 보이고 None 을 돌려줍니다
    # inputs 에는 기능 함수에 넘길 입력이 차례로 들어갑니다(예: run_feature(feature_1, text))
    if not os.getenv("UPSTAGE_API_KEY"):
        st.warning("API 키가 없어 호출하지 않았습니다. " + KEY_HELP)
        return None
    try:
        with st.spinner("앱 서비스를 찾아보고 있습니다."):
            return feature(*inputs)
    except SolarJSONParseError as error:
        st.error(str(error))
    except (KeyError, IndexError, ValueError) as error:  # 답이 예상과 다른 모양일 때
        operation = getattr(feature, "__name__", "AI 기능")
        detail = f"{type(error).__name__}: {error}"
        log_solar_json_error(operation, detail)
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
    :root { color-scheme: dark; --idea-background-image:url("data:image/png;base64,__IDEA_BACKGROUND__"); }
    [data-testid="stAppViewContainer"] {
      color: #fff;
      background-color: #000;
    }
    [data-testid="stMain"] {
      position:relative;
      isolation:isolate;
      background-color: #000;
      background-image: linear-gradient(rgba(0,0,0,.18), rgba(0,0,0,.18));
      background-position: center top;
      background-size: cover;
      background-repeat: no-repeat;
      background-attachment: local;
    }
    .idea-background { position:absolute; top:-1rem; right:calc(50% - 50vw + 220px); z-index:-1; width:177.58vh; height:100vh; pointer-events:none; }
    .idea-background::after { content:""; position:absolute; inset:0; background:rgba(0,0,0,.18); pointer-events:none; }
    .idea-background-piece { position:absolute; inset:0; display:block; background-image:var(--idea-background-image); background-position:center; background-size:100% 100%; background-repeat:no-repeat; animation:idea-background-float 2s ease-in-out infinite; }
    .idea-background-phone { clip-path:inset(1% 81.3% 43.5% 0); --float-distance:-10px; animation-delay:-.35s; }
    .idea-background-tile-top { clip-path:inset(4.3% 72.1% 81.5% 20.1%); --float-distance:-13px; animation-delay:-1.1s; }
    .idea-background-search { clip-path:inset(0 0 61.4% 74.5%); --float-distance:-9px; animation-delay:-.7s; }
    .idea-background-receipt { clip-path:inset(38.4% 1.5% 35.8% 81.8%); --float-distance:-11px; animation-delay:-1.45s; }
    .idea-background-map { clip-path:inset(56.3% 80.4% 23.2% 5.4%); --float-distance:-14px; animation-delay:-.9s; }
    .idea-background-chat { clip-path:inset(79.6% 76.5% 0 10.5%); --float-distance:-8px; animation-delay:-.2s; }
    .idea-background-tile-middle { clip-path:inset(61.2% 20.5% 25.5% 70.2%); --float-distance:-12px; animation-delay:-1.3s; }
    .idea-background-cap { clip-path:inset(78.5% 5.3% 2.1% 83.3%); --float-distance:-9px; animation-delay:-.55s; }
    @keyframes idea-background-float { 0%,100% { transform:translateY(0); } 50% { transform:translateY(var(--float-distance,-10px)); } }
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
    .st-key-result_grid [data-testid="stHorizontalBlock"] { gap:32px; margin-bottom:32px; }
    .st-key-result_grid [class*="st-key-result_card_"] { box-sizing:border-box; min-height:12rem; padding:1.35rem; background:#fff; color:#111; border:2px solid #111; border-radius:16px; box-shadow:6px 6px 0 #2929ff; }
    .st-key-result_grid [class*="st-key-result_card_"] > div { height:100%; }
    .st-key-result_grid [class*="st-key-result_card_"] [data-testid="stHorizontalBlock"] { margin-top:auto; }
    .result-card-content { color:#111; display:flex; flex-direction:column; }
    .app-icon { display:block; width:72px; height:72px; object-fit:cover; border:1px solid #111; border-radius:16px; margin:0 0 1.2rem; }
    .result-card-content .result-title { display:block; min-width:0; max-width:100%; overflow:hidden; color:#111; font:700 1.2rem/1.2 Arial,sans-serif; letter-spacing:-.04em; margin:0 0 .7rem; white-space:nowrap; text-overflow:ellipsis; }
    .result-card-content p { color:#555; font:400 .88rem/1.45 Arial,sans-serif; margin:0 0 1.3rem; }
    .similarity { color:#111; font:700 .95rem/1.2 Arial,sans-serif; margin:0 0 .75rem; }
    .similarity-score { color:#2929ff; }
    .similarity-score::after { content:attr(data-final-score); }
    .similarity-score.is-in-view { counter-reset:comparison-percent var(--comparison-current,0); animation:comparison-score-count 500ms steps(var(--comparison-steps),end) both; }
    .similarity-score.is-in-view::after { content:counter(comparison-percent, decimal-leading-zero) "%"; }
    .store-link { display:flex; align-items:center; justify-content:center; min-height:2.65rem; box-sizing:border-box; color:#fff !important; background:#000; padding:.6rem .55rem; font:700 .75rem/1.1 Arial,sans-serif; text-decoration:none !important; text-align:center; }
    .st-key-result_grid .store-link { border-radius:16px; }
    .store-link:hover { background:#2929ff; }
    .st-key-result_grid [data-testid="stButton"] button { min-height:2.65rem; width:100%; color:#fff; background:#000; border:2px solid #000; border-radius:16px; font-size:.75rem; font-weight:700 !important; line-height:1.1; padding:.5rem .35rem; }
    .st-key-result_grid [data-testid="stButton"] button p { font-weight:700 !important; }
    .st-key-result_grid [data-testid="stButton"] button:hover { color:#fff; background:#2929ff; border-color:#2929ff; }
    .st-key-back_to_results [data-testid="stButton"] button { background:transparent !important; color:#fff !important; border:1px solid #fff !important; box-shadow:none !important; }
    .st-key-back_to_results [data-testid="stButton"] button p { color:#fff !important; }
    .st-key-back_to_results [data-testid="stButton"] button:hover { background:#2929ff !important; border:0 solid #2929ff !important; color:#fff !important; }
    .st-key-back_to_results [data-testid="stButton"] button:hover p { color:#fff !important; }
    .comparison-page { max-width:1240px; margin:0 auto; padding:1rem 0 3rem; }
    .comparison-page h1 { color:#fff; font:700 clamp(2.5rem,6vw,4rem)/1 Arial,sans-serif; letter-spacing:-.07em; margin:.75rem 0 .55rem; }
    .comparison-page h2 { color:#111; font:700 1.45rem/1.2 Arial,sans-serif; letter-spacing:-.04em; margin:0 0 1rem; }
    .comparison-kicker { color:#aaa; font:700 .8rem/1.2 Arial,sans-serif; margin:0 0 .75rem; }
    .comparison-subtitle { color:#aaa; font:400 .95rem/1.45 Arial,sans-serif; margin:0; }
    .comparison-layout { display:grid; grid-template-columns:minmax(250px,310px) minmax(0,1fr); gap:28px; align-items:start; margin-top:2rem; }
    .comparison-summary, .comparison-card { box-sizing:border-box; background:#fff; color:#111; border:2px solid #111; border-radius:16px; box-shadow:6px 6px 0 #2929ff; }
    .comparison-summary { position:sticky; top:1rem; padding:1.5rem; }
    .comparison-icon { display:block; width:100%; height:160px; object-fit:cover; background:#eee; border:1px solid #ddd; border-radius:16px; margin:0 0 1.25rem; }
    .comparison-icon-placeholder { width:100%; height:160px; display:flex; align-items:center; justify-content:center; background:#eee; border:1px solid #ddd; border-radius:16px; color:#555; font:600 .8rem/1.2 Arial,sans-serif; margin:0 0 1.25rem; }
    .comparison-app-name { color:#111; font:700 1.55rem/1.15 Arial,sans-serif; letter-spacing:-.05em; margin:0 0 .4rem; }
    .comparison-seller { color:#666; font:400 .82rem/1.4 Arial,sans-serif; margin:0; }
    .comparison-score-box { border-top:1px solid #ddd; margin:1.35rem 0 1.1rem; padding-top:1.15rem; }
    .comparison-score-label { color:#666; font:700 .8rem/1.2 Arial,sans-serif; }
    @property --comparison-current { syntax:"<integer>"; inherits:false; initial-value:0; }
    @keyframes comparison-score-count { from { --comparison-current:0; } to { --comparison-current:var(--comparison-target); } }
    @keyframes comparison-meter-fill { from { width:0%; } to { width:var(--comparison-target); } }
    .comparison-score { counter-reset:comparison-percent var(--comparison-current,0); animation:comparison-score-count 500ms steps(var(--comparison-steps),end) both; color:#2929ff; font:700 3.3rem/1 Arial,sans-serif; letter-spacing:-.06em; margin:.5rem 0 0; }
    .comparison-score::after { content:counter(comparison-percent, decimal-leading-zero) "%"; }
    .comparison-meter { height:8px; overflow:hidden; background:#e7e7e7; border-radius:999px; margin:.8rem 0 0; }
    .comparison-meter span { display:block; height:100%; width:0%; background:#2929ff; border-radius:999px; animation:comparison-meter-fill 500ms cubic-bezier(.2,.8,.2,1) both; }
    .comparison-store-link { display:flex; align-items:center; justify-content:center; min-height:2.8rem; width:100%; box-sizing:border-box; border-radius:16px; background:#000; color:#fff !important; font:700 .82rem/1.2 Arial,sans-serif; text-decoration:none !important; }
    .comparison-store-link:hover { background:#2929ff; }
    .comparison-details { display:grid; gap:20px; min-width:0; }
    .comparison-card { padding:1.5rem 1.7rem; }
    .comparison-section-label { color:#777; font:700 .75rem/1.2 Arial,sans-serif; margin:0 0 .65rem; }
    .comparison-feature-list { display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:12px; margin:0; padding:0; list-style:none; }
    .comparison-feature-list li { display:flex; align-items:flex-start; min-height:5rem; padding:1rem; background:#f3f3f3; border-radius:16px; color:#222; font:400 .9rem/1.45 Arial,sans-serif; }
    .comparison-pair { display:grid; grid-template-columns:1fr 1fr; gap:20px; }
    .comparison-list { margin:0; padding-left:1.15rem; color:#333; font:400 .9rem/1.65 Arial,sans-serif; }
    .comparison-list li+li { margin-top:.45rem; }
    .comparison-empty { color:#666; font:400 .9rem/1.5 Arial,sans-serif; margin:0; }
    .next-step { margin-top:4rem; padding:2rem; border:1px solid #454545; display:flex; justify-content:space-between; gap:2rem; align-items:flex-end; }
    .next-step h2 { color:#fff; font:700 clamp(1.8rem,3vw,3rem)/1 Arial,sans-serif; letter-spacing:-.06em; margin:.6rem 0 0; }
    .next-step p { color:#aaa; max-width:27rem; margin:0; line-height:1.5; }
    @media (max-width: 760px) {
      [data-testid="stMainBlockContainer"] { padding:1rem 1.2rem 3rem; }
      [data-testid="stMain"] { background-position:center top; background-size:cover; }
      .idea-background { top:-1rem; right:auto; left:calc(50% - 50vw); width:100vw; height:56.35vw; }
      .brandbar { margin-bottom:3.4rem; }
      .nav { display:none; }
      .hero { padding-bottom:3rem; }
      .search-panel { margin-top:1rem; padding:1.3rem; }
      .st-key-result_grid [data-testid="stHorizontalBlock"] { gap:1.5rem; margin-bottom:1.5rem; }
      .comparison-page { padding:0 0 2rem; }
      .comparison-layout { grid-template-columns:1fr; gap:1.5rem; margin-top:1.5rem; }
      .comparison-summary { position:static; }
      .comparison-icon, .comparison-icon-placeholder { height:140px; }
      .comparison-feature-list { grid-template-columns:1fr; }
      .comparison-feature-list li { min-height:auto; }
      .comparison-pair { grid-template-columns:1fr; gap:1rem; }
      .comparison-card { padding:1.25rem; }
      .next-step { display:block; }
      .next-step p { margin-top:1rem; }
    }
    @media (prefers-reduced-motion: reduce) {
      .idea-background-piece { animation:none; }
      .comparison-score { animation:none; }
      .comparison-score::after { content:attr(data-final-score); }
      .similarity-score.is-in-view { animation:none; }
      .similarity-score::after { content:attr(data-final-score); }
      .comparison-meter span { width:var(--comparison-target); animation:none; }
    }
    </style>
    <div class="idea-background" aria-hidden="true">
      <span class="idea-background-piece idea-background-phone"></span>
      <span class="idea-background-piece idea-background-tile-top"></span>
      <span class="idea-background-piece idea-background-search"></span>
      <span class="idea-background-piece idea-background-receipt"></span>
      <span class="idea-background-piece idea-background-map"></span>
      <span class="idea-background-piece idea-background-chat"></span>
      <span class="idea-background-piece idea-background-tile-middle"></span>
      <span class="idea-background-piece idea-background-cap"></span>
    </div>
    <header class="brandbar">
      <div class="brand">아이디어 트래커</div>
    </header>
    """.replace("__IDEA_BACKGROUND__", background_image)
st.markdown(style_markup, unsafe_allow_html=True)

def render_comparison_page():
    search_result = st.session_state.get("search_result")
    selected_id = st.session_state.get("selected_app_id")
    if not search_result:
        st.session_state["active_page"] = "search"
        st.rerun()
        return

    selected_app = next(
        (app for app in search_result["apps"] if str(app.get("trackId")) == selected_id),
        None,
    )
    if selected_app is None:
        st.session_state["active_page"] = "search"
        st.rerun()
        return

    if st.button("← 검색 결과로 돌아가기", key="back_to_results"):
        st.session_state["active_page"] = "search"
        st.rerun()

    app_name = html.escape(str(selected_app.get("trackName", "앱")))
    seller = html.escape(str(selected_app.get("sellerName") or "한국 앱스토어"))
    store_url = html.escape(str(selected_app.get("trackViewUrl", "")), quote=True)
    artwork_url = selected_app.get("artworkUrl512") or selected_app.get("artworkUrl100")
    if isinstance(artwork_url, str) and artwork_url.startswith("https://"):
        artwork_url = html.escape(artwork_url, quote=True)
        app_icon = f'<img class="comparison-icon" src="{artwork_url}" alt="{app_name} 앱 아이콘">'
    else:
        app_icon = '<div class="comparison-icon-placeholder">앱 아이콘 없음</div>'

    score = selected_app.get("similarity_score")
    cache = st.session_state.setdefault("comparison_cache", {})
    has_description = bool(str(selected_app.get("description", "")).strip())
    if has_description and selected_id not in cache:
        cache[selected_id] = run_feature(feature_2, search_result["idea"], selected_app)
    comparison = cache.get(selected_id) if has_description else None

    def render_points(points, list_class, empty_message):
        if points:
            items = "".join(f"<li>{html.escape(point)}</li>" for point in points)
            return f'<ul class="{list_class}">{items}</ul>'
        return f'<p class="comparison-empty">{html.escape(empty_message)}</p>'

    if score is not None:
        score_markup = (
            '<div class="comparison-score-box"><div class="comparison-score-label">내 아이디어와의 일치율</div>'
            f'<p class="comparison-score" data-final-score="{score}%" aria-label="일치율 {score}%" style="--comparison-target:{score};--comparison-steps:{max(1, score)}"></p>'
            f'<div class="comparison-meter"><span style="--comparison-target:{score}%"></span></div></div>'
        )
    else:
        score_markup = (
            '<div class="comparison-score-box"><div class="comparison-score-label">내 아이디어와의 일치율</div>'
            '<p class="comparison-empty">일치율을 계산하지 못했습니다.</p></div>'
        )

    if not has_description:
        empty_message = "앱스토어 설명이 없어 비교 내용을 확인할 수 없습니다."
    elif comparison is None:
        empty_message = "비교 결과를 불러오지 못했습니다. 검색 결과로 돌아가 다시 시도해 주세요."
    else:
        empty_message = comparison.get("reason") or "앱스토어 설명에서 확인할 수 있는 내용이 부족합니다."

    feature_points = comparison["key_features"] if comparison else []
    common_points = comparison["common_points"] if comparison else []
    difference_points = comparison["differences"] if comparison else []
    st.markdown(
        f'<div class="comparison-page"><p class="comparison-kicker">비교 결과 · 한국 애플 앱스토어</p>'
        f'<h1>{app_name}</h1><p class="comparison-subtitle">앱 설명을 확인하고 내 아이디어와 비교했어요.</p>'
        '<div class="comparison-layout">'
        '<aside class="comparison-summary">'
        f'{app_icon}<h2 class="comparison-app-name">{app_name}</h2><p class="comparison-seller">{seller}</p>'
        f'{score_markup}<a class="comparison-store-link" href="{store_url}" target="_blank" rel="noopener noreferrer">앱스토어에서 보기</a>'
        '</aside><div class="comparison-details">'
        '<section class="comparison-card"><p class="comparison-section-label">앱스토어 설명</p><h2>주요 기능</h2>'
        f'{render_points(feature_points, "comparison-feature-list", empty_message)}</section>'
        '<div class="comparison-pair">'
        '<section class="comparison-card"><p class="comparison-section-label">공통점</p><h2>내 아이디어와 겹치는 점</h2>'
        f'{render_points(common_points, "comparison-list", empty_message)}</section>'
        '<section class="comparison-card"><p class="comparison-section-label">차이점</p><h2>더 확인할 부분</h2>'
        f'{render_points(difference_points, "comparison-list", empty_message)}</section>'
        '</div></div></div></div>',
        unsafe_allow_html=True,
    )


def render_search_results(search_result):
    apps = search_result["apps"]
    analysis = search_result["analysis"]
    keywords = analysis.get("keywords", [])
    keyword_html = "".join(
        f'<span class="keyword">{html.escape(keyword)}</span>' for keyword in keywords
    )
    st.markdown(
        f'<p class="section-kicker">추출한 검색어</p><div class="keyword-row">{keyword_html}</div>'
        '<p class="section-kicker">한국 애플 앱스토어 · 일치율 높은 순</p>'
        '<div class="section-title" role="heading" aria-level="2">이미 있는 앱</div>',
        unsafe_allow_html=True,
    )
    if not apps:
        st.info("앱스토어에서 관련 앱을 찾지 못했습니다. 다른 키워드로 다시 시도해 주세요.")
        return

    with st.container(key="result_grid"):
        for row_start in range(0, len(apps), 3):
            columns = st.columns(3, gap="large")
            for offset, app in enumerate(apps[row_start : row_start + 3]):
                app_index = row_start + offset
                track_id = str(app.get("trackId", app_index))
                with columns[offset]:
                    with st.container(key=f"result_card_{app_index}_{track_id}"):
                        name = html.escape(str(app.get("trackName", "이름 없는 앱")))
                        seller = html.escape(str(app.get("sellerName") or "한국 앱스토어"))
                        artwork_url = app.get("artworkUrl512") or app.get("artworkUrl100")
                        icon = ""
                        if isinstance(artwork_url, str) and artwork_url.startswith("https://"):
                            icon_url = html.escape(artwork_url, quote=True)
                            icon = f'<img class="app-icon" src="{icon_url}" alt="{name} 앱 아이콘">'
                        score = app.get("similarity_score")
                        similarity = (
                            f'일치율: <span class="similarity-score" data-final-score="{score}%" '
                            f'aria-label="일치율 {score}%" style="--comparison-target:{score};'
                            f'--comparison-steps:{max(1, score)}"></span>'
                            if score is not None
                            else "일치율: 분석 불가"
                        )
                        url = html.escape(str(app.get("trackViewUrl", "")), quote=True)
                        st.markdown(
                                f'<div class="result-card-content">{icon}<p class="similarity">{similarity}</p>'
                            f'<div class="result-title" role="heading" aria-level="3">{name}</div>'
                            f'<p>{seller}<br>한국 애플 앱스토어</p></div>',
                            unsafe_allow_html=True,
                        )
                        store_column, compare_column = st.columns(2, gap="small")
                        with store_column:
                            st.markdown(
                                f'<a class="store-link" href="{url}" target="_blank" rel="noopener noreferrer">앱스토어에서 보기</a>',
                                unsafe_allow_html=True,
                            )
                        with compare_column:
                            if st.button(
                                "비교결과 보기",
                                key=f"compare_app_{app_index}_{track_id}",
                                use_container_width=True,
                            ):
                                st.session_state["selected_app_id"] = track_id
                                st.session_state["active_page"] = "comparison"
                                st.session_state.setdefault("comparison_cache", {}).pop(track_id, None)
                                st.rerun()

    st.html(
        """
        <script>
        (() => {
          window.__ideaTrackerScoreObserver?.disconnect();
          window.__ideaTrackerScoreMutationObserver?.disconnect();

          const observer = new IntersectionObserver((entries) => {
            for (const entry of entries) {
              entry.target.classList.toggle("is-in-view", entry.isIntersecting);
            }
          }, { threshold: 0.25 });

          const observeScores = () => {
            document.querySelectorAll(".similarity-score").forEach((score) => observer.observe(score));
          };

          observeScores();
          const mutationObserver = new MutationObserver(observeScores);
          mutationObserver.observe(document.body, { childList: true, subtree: true });
          window.__ideaTrackerScoreObserver = observer;
          window.__ideaTrackerScoreMutationObserver = mutationObserver;
        })();
        </script>
        """,
        unsafe_allow_javascript=True,
    )


if not os.getenv("UPSTAGE_API_KEY"):
    st.warning("API 키가 없습니다. " + KEY_HELP)

if st.session_state.get("active_page") == "comparison":
    render_comparison_page()
else:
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
                text = st.text_area(
                    "앱 또는 서비스 아이디어",
                    height=150,
                    key="idea_input",
                    placeholder="예: 영수증을 찍으면 지출을 분류하고 예산을 알려주는 가계부 앱",
                )
                submitted = st.form_submit_button("비슷한 앱 검색하기")

    if submitted:
        st.session_state.pop("search_result", None)
        st.session_state.pop("selected_app_id", None)
        st.session_state.pop("comparison_cache", None)
        st.session_state["active_page"] = "search"
        if not text.strip():
            st.info("입력 칸이 비어 있습니다. 내용을 적은 뒤 다시 누릅니다.")
        else:
            analysis = run_feature(feature_1, text)
            if analysis:
                if not analysis["is_app_idea"]:
                    st.info("앱 또는 서비스 아이디어를 입력해 주세요. 입력 내용을 앱 아이디어로 판단하지 못했습니다.")
                elif not analysis["keywords"]:
                    st.info("검색할 키워드를 찾지 못했습니다. 아이디어를 조금 더 구체적으로 적어 주세요.")
                else:
                    try:
                        with st.spinner("한국 앱스토어에서 검색하고 있습니다"):
                            apps = search_app_store(analysis["keywords"])
                    except requests.RequestException:
                        st.error("애플 앱스토어에 연결하지 못했습니다. 잠시 뒤 다시 검색해 주세요.")
                        apps = None
                    except ValueError:
                        st.error("애플 앱스토어가 예상과 다른 응답을 돌려줬습니다. 잠시 뒤 다시 검색해 주세요.")
                        apps = None

                    if apps is not None:
                        ranked_apps = run_feature(rank_app_results, text, apps) if apps else []
                        if ranked_apps is None:
                            ranked_apps = [{**app, "similarity_score": None} for app in apps]
                        st.session_state["search_result"] = {
                            "idea": text,
                            "analysis": analysis,
                            "apps": ranked_apps,
                        }

    search_result = st.session_state.get("search_result")
    if search_result:
        render_search_results(search_result)
