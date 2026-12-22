"""
서울 상권 위험 신호 대시보드: 시계열 선행지표 기반 상권 쇠퇴 조기 경보(EWS)
디자인 구성:
  - 딥 세이지 미니멀 BI 헤더 + 미니 링 게이지 KPI + 컬러 상태 배지 + 진행바
  - 결론 최우선 배치(2025Q4 위험 TOP 5 vs 1:1 근접 안전 대안 + 실제 좌표 기반 서울시 위험 지도)
  - 원클릭 A vs B 1:1 직관 비교기(나란히 도넛 게이지 + 5년 추이 겹쳐보기)
데이터 출처: 서울열린데이터광장 「서울시 상권분석서비스」 (서울특별시, 2021Q1~2025Q4)
"""
import json
from pathlib import Path
import altair as alt
import numpy as np
import pandas as pd
import pydeck as pdk
import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(
    page_title="서울 상권 위험 신호 대시보드",
    page_icon="🚨",
    layout="wide",
    initial_sidebar_state="collapsed",
)

ROOT = Path(__file__).resolve().parent
PROC_DIR = ROOT / "data" / "processed"
INTERIM_DIR = ROOT / "data" / "interim"

# ── Unified Crisp Korean Font & Even Letter-Spacing Theme for ALL Altair Charts ──
KR_FONT = "Pretendard, 'Apple SD Gothic Neo', 'Noto Sans KR', 'Malgun Gothic', sans-serif"


@alt.theme.register("clean_kr", enable=True)
def _clean_kr_theme():
    return {
        "config": {
            "font": KR_FONT,
            "axis": {"labelFont": KR_FONT, "titleFont": KR_FONT, "labelPadding": 7, "titlePadding": 8},
            "legend": {"labelFont": KR_FONT, "titleFont": KR_FONT},
            "header": {"labelFont": KR_FONT, "titleFont": KR_FONT},
            "title": {"font": KR_FONT, "subtitleFont": KR_FONT},
            "mark": {"font": KR_FONT},
            "text": {"font": KR_FONT},
        }
    }


# ── Bright White & Sage Green Minimal SaaS BI CSS ──
st.markdown(
    """
    <link rel="stylesheet" as="style" crossorigin href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/static/pretendard.min.css" />
    <style>
    :root {
        --font: 'Pretendard', 'Apple SD Gothic Neo', 'Noto Sans KR', 'Malgun Gothic', sans-serif;
    }
    html, body, .stApp,
    .stApp div, .stApp p, .stApp h1, .stApp h2, .stApp h3, .stApp h4,
    .stApp button, .stApp input, .stApp textarea, .stApp label,
    .stApp td, .stApp th, .stApp li, .stApp a, .stApp strong,
    .stApp span:not([data-testid="stIconMaterial"]):not([class*="material"]) {
        font-family: 'Pretendard', 'Apple SD Gothic Neo', 'Noto Sans KR', 'Malgun Gothic', sans-serif !important;
    }
    html, body, .stApp {
        letter-spacing: -0.2px;
    }
    .stApp { background-color: #F5F8F6; }
    .block-container { padding-top: 3.2rem; padding-bottom: 2rem; max-width: 1380px; }
    .nav-hero {
        background: #FFFFFF;
        color: #1B3328;
        border: 1.5px solid #D4E2DA;
        border-radius: 14px;
        padding: 36px 36px 32px 36px;
        margin: 0 !important;
        box-shadow: 0 3px 12px rgba(46, 90, 68, 0.06);
    }
    /* ── Architectural Spatial Grid (16px Outer Gutter / 20px Card Padding / 12px Internal Rhythm) ── */
    div[data-testid="stHorizontalBlock"] {
        gap: 16px !important;
    }
    div[data-testid="stColumn"] > div[data-testid="stVerticalBlock"],
    div[class*="st-key-tab_panel_"] {
        gap: 16px !important;
    }
    div[class*="st-key-card_"] {
        background-color: #FFFFFF !important;
        border: 1px solid #D4E2DA !important;
        border-radius: 14px !important;
        padding: 20px !important;
        gap: 12px !important;
        box-sizing: border-box !important;
        box-shadow: 0 2px 8px rgba(27, 51, 40, 0.04) !important;
        overflow: hidden !important;
    }
    div[class*="st-key-card_top5"] {
        overflow-y: auto !important;
    }
    .mob-mini-ring { display: none; }
    .mob-only-gu-top3 { display: none !important; }
    @media (min-width: 769px) {
        div[class*="st-key-card_kpi_"] {
            min-height: 166px !important;
            display: flex !important;
            flex-direction: column !important;
            justify-content: center !important;
        }
        div[class*="st-key-card_top5"] { min-height: 712px !important; }
        div[class*="st-key-card_map"] { min-height: 792px !important; }
        div[class*="st-key-card_gu_top7"],
        div[class*="st-key-card_dong_top7"] { min-height: 388px !important; }
        div[class*="st-key-card_ind_top7"],
        div[class*="st-key-card_shap"] { min-height: 448px !important; }
        div[class*="st-key-card_cmp_a"],
        div[class*="st-key-card_cmp_b"] { min-height: 320px !important; }
        div[class*="st-key-card_trend_sales"],
        div[class*="st-key-card_trend_close"] { min-height: 364px !important; }
        div[class*="st-key-card_ind_a"],
        div[class*="st-key-card_ind_b"] { min-height: 462px !important; }
    }
    div[class*="st-key-card_"] .stElementContainer,
    div[class*="st-key-card_"] div[data-testid="stMarkdownContainer"],
    div[class*="st-key-card_"] div[data-testid="stMarkdownContainer"] > p,
    div[class*="st-key-card_"] div[data-testid="stVegaLiteChart"],
    div[class*="st-key-card_"] div[data-testid="stDeckGlJsonChart"] {
        margin: 0 !important;
        padding-bottom: 0 !important;
    }
    div[data-testid="stMarkdownContainer"] {
        margin-bottom: 0 !important;
    }
    /* Hide ONLY an unmounting tab panel (prevents Tab 1 -> Tab 2 ghosting without flashing the active tab) */
    div[class*="st-key-tab_panel_"][data-stale="true"] {
        display: none !important;
    }
    /* Keep active-tab map, charts, and cards solid (no white flash or dim flicker) during intra-tab clicks */
    div[class*="st-key-tab_panel_"]:not([data-stale="true"]) [data-stale="true"] {
        opacity: 1 !important;
        transition: none !important;
    }
    /* Larger, crisp typography for Tab 2 selectboxes */
    div[class*="st-key-tab_panel_1"] label p {
        font-size: 15px !important;
        font-weight: 800 !important;
        color: #1B3328 !important;
    }
    div[class*="st-key-tab_panel_1"] div[data-baseweb="select"] {
        font-size: 15px !important;
    }
    /* Light, Editorial Accordion Expanders in Tab 3 */
    div[class*="st-key-tab_panel_2"] div[data-testid="stExpander"] {
        background: #FFFFFF !important;
        border: 1px solid #D8E4DD !important;
        border-radius: 13px !important;
        box-shadow: 0 2px 6px rgba(27, 51, 40, 0.04) !important;
        overflow: hidden !important;
        transition: box-shadow 0.15s ease, border-color 0.15s ease !important;
    }
    div[class*="st-key-tab_panel_2"] div[data-testid="stExpander"]:hover {
        border-color: #2E5A44 !important;
        box-shadow: 0 4px 12px rgba(46, 90, 68, 0.09) !important;
    }
    div[class*="st-key-tab_panel_2"] div[data-testid="stExpander"] summary {
        padding: 16px 24px !important;
        background: #FFFFFF !important;
        transition: background 0.15s ease !important;
    }
    div[class*="st-key-tab_panel_2"] div[data-testid="stExpander"] summary:hover {
        background: #F4F8F6 !important;
    }
    div[class*="st-key-tab_panel_2"] div[data-testid="stExpander"] summary p {
        font-size: 16.5px !important;
        font-weight: 800 !important;
        color: #1B3328 !important;
        letter-spacing: -0.25px !important;
        margin: 0 !important;
    }
    div[class*="st-key-tab_panel_2"] div[data-testid="stExpanderDetails"] {
        padding: 20px 26px 24px 26px !important;
        border-top: 1px solid #E8F0EC !important;
    }
    .nav-row-top {
        display: flex;
        justify-content: space-between;
        align-items: center;
        flex-wrap: wrap;
        gap: 12px 16px;
        margin-bottom: 18px;
    }
    .nav-row-bot {
        display: flex;
        justify-content: space-between;
        align-items: baseline;
        flex-wrap: wrap;
        gap: 8px 16px;
        padding-top: 18px;
        border-top: 1px solid #EAF0EC;
    }
    .nav-title { font-size: 36px; font-weight: 900; color: #1B3328; letter-spacing: -0.6px; margin: 0; line-height: 1.2; word-break: keep-all; }
    .nav-sub { font-size: 16.5px; font-weight: 600; color: #2B4538; margin: 0; line-height: 1.48; word-break: keep-all; }
    .nav-meta { font-size: 12.2px; font-weight: 700; color: #6B8276; white-space: nowrap; flex-shrink: 0; }
    .nav-pill {
        background: #EAF2EE; color: #2E5A44; font-weight: 800;
        border: 1px solid #C2D8CC;
        font-size: 12.5px; padding: 6px 14px; border-radius: 999px;
        white-space: nowrap;
        flex-shrink: 0;
    }
    /* Crisp White & Deep Sage Buttons (100% Reliable across Streamlit versions) */
    div[data-testid="stButton"] > button[kind="primary"],
    button[data-testid="stBaseButton-primary"] {
        background: linear-gradient(135deg, #2E5A44 0%, #3A6F55 100%) !important;
        color: #FFFFFF !important;
        border: 1.8px solid #2E5A44 !important;
        border-radius: 10px !important;
        min-height: 40px !important;
        height: 42px !important;
        padding: 5px 14px !important;
        box-shadow: 0 4px 12px rgba(46, 90, 68, 0.20) !important;
        transition: all 0.15s ease !important;
    }
    div[data-testid="stButton"] > button[kind="primary"] p,
    button[data-testid="stBaseButton-primary"] p {
        color: #FFFFFF !important;
        font-size: 15px !important;
        font-weight: 800 !important;
        margin: 0 !important;
        line-height: 1.2 !important;
    }
    div[data-testid="stButton"] > button[kind="secondary"],
    button[data-testid="stBaseButton-secondary"] {
        background: #FFFFFF !important;
        color: #2E5A44 !important;
        border: 1.5px solid #D0DFD6 !important;
        border-radius: 10px !important;
        min-height: 40px !important;
        height: 42px !important;
        padding: 5px 14px !important;
        box-shadow: 0 2px 5px rgba(46, 90, 68, 0.05) !important;
        transition: all 0.15s ease !important;
    }
    div[data-testid="stButton"] > button[kind="secondary"] p,
    button[data-testid="stBaseButton-secondary"] p {
        color: #2B4538 !important;
        font-size: 14.5px !important;
        font-weight: 700 !important;
        margin: 0 !important;
        line-height: 1.2 !important;
    }
    div[data-testid="stButton"] > button[kind="secondary"]:hover,
    button[data-testid="stBaseButton-secondary"]:hover {
        background: #EAF2EE !important;
        border-color: #2E5A44 !important;
        transform: translateY(-1px) !important;
        box-shadow: 0 4px 12px rgba(46, 90, 68, 0.14) !important;
    }
    /* 2-line Preset Comparison Buttons in Tab 2 (Topic on Line 1, Regions on Line 2) */
    div[class*="st-key-preset_cmp_"] div[data-testid="stButton"] > button[kind="secondary"],
    div[class*="st-key-preset_cmp_"] button[data-testid="stBaseButton-secondary"] {
        height: 74px !important;
        min-height: 74px !important;
        padding: 12px 16px !important;
        border-radius: 12px !important;
    }
    div[class*="st-key-preset_cmp_"] div[data-testid="stButton"] > button[kind="secondary"] p,
    div[class*="st-key-preset_cmp_"] button[data-testid="stBaseButton-secondary"] p {
        font-size: 14px !important;
        line-height: 1.55 !important;
        font-weight: 700 !important;
        color: #4A6357 !important;
        margin: 0 !important;
    }
    div[class*="st-key-preset_cmp_"] button p strong {
        font-size: 16px !important;
        font-weight: 900 !important;
        color: #1B3328 !important;
    }
    .kpi-wrap {
        display: flex; justify-content: space-between; align-items: center;
        gap: 8px;
        width: 100%;
        height: 102px;
        min-height: 102px;
        padding: 0;
        box-sizing: border-box;
    }
    .kpi-wrap > div:first-child { min-width: 0; flex: 1; }
    .kpi-wrap > svg { flex-shrink: 0; margin-left: auto; }
    .kpi-k { font-size: 13.6px; font-weight: 800; color: #4A6357; letter-spacing: -0.45px; white-space: nowrap; }
    .kpi-v { font-size: 32px; font-weight: 900; color: #1B3328; line-height: 1.15; margin: 5px 0; letter-spacing: -0.5px; }
    .kpi-s { font-size: 12.6px; color: #4A6357; font-weight: 500; letter-spacing: -0.35px; white-space: nowrap; }
    .sec-head {
        font-size: 16.5px; font-weight: 900; color: #1B3328;
        display: flex; justify-content: space-between; align-items: center;
        gap: 8px; word-break: keep-all;
        border-bottom: 1.5px solid #E3ECE7;
        padding-bottom: 10px;
        margin: 0 !important;
        height: 36px;
        box-sizing: border-box;
        letter-spacing: -0.3px;
    }
    .card-note {
        font-size: 13.5px;
        color: #3E574B;
        background: #F5F8F6;
        border: 1px solid #DCE7E1;
        border-radius: 10px;
        padding: 10px 14px;
        line-height: 1.52;
        word-break: keep-all;
        box-sizing: border-box;
        margin: 0;
    }
    .card-note-eq {
        height: 64px;
        display: flex;
        align-items: center;
    }
    .sec-tag {
        font-size: 12.2px; font-weight: 700; color: #2E5A44;
        background: #EAF2EE; padding: 3px 10px; border-radius: 999px;
        white-space: nowrap;
    }
    .cmp-tbl { width: 100%; border-collapse: collapse; font-size: 15.5px; }
    .cmp-tbl th {
        text-align: left; font-size: 13.8px; color: #4A6357; font-weight: 800;
        border-bottom: 2px solid #DCE7E1; padding: 9px 9px;
    }
    .cmp-tbl td { padding: 10px 9px; border-bottom: 1px solid #EEF3F0; vertical-align: middle; }
    .bar-bg {
        width: 100%; height: 9px; background: #E3ECE7; border-radius: 999px; overflow: hidden; margin-top: 6px;
    }
    .bar-fill-red { height: 100%; background: #DC2626; border-radius: 999px; }
    .bar-fill-green { height: 100%; background: #059669; border-radius: 999px; }
    .pill {
        display: inline-block; padding: 3px 10px; border-radius: 999px;
        font-weight: 800; font-size: 13px;
    }
    .p-위험 { background: #FEE2E2; color: #991B1B; }
    .p-경계 { background: #FFEDD5; color: #9A3412; }
    .p-주의 { background: #FEF3C7; color: #92400E; }
    .p-안정 { background: #D1FAE5; color: #059669; }
    .ind-tbl { width: 100%; border-collapse: collapse; font-size: 14.5px; table-layout: fixed; }
    .ind-tbl th {
        text-align: left; font-size: 13px; color: #4A6357; font-weight: 800;
        background: #F5F8F6; border-bottom: 1.5px solid #DCE7E1;
        padding: 9px 10px; white-space: nowrap;
    }
    .ind-tbl th.num, .ind-tbl td.num { text-align: right; }
    .ind-tbl th.ctr, .ind-tbl td.ctr { text-align: center; }
    .ind-tbl td {
        padding: 8px 10px; border-bottom: 1px solid #EEF3F0;
        color: #1B3328; font-weight: 600; vertical-align: middle;
        white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
    }
    .ind-tbl tr:last-child td { border-bottom: none; }
    .mini-tbl { width: 100%; border-collapse: collapse; font-size: 15px; word-break: keep-all; }
    .mini-tbl td { padding: 8px 4px; border-bottom: 1px solid #EEF3F0; }
    .mini-tbl td.k { color: #4A6357; font-weight: 600; white-space: nowrap; }
    .mini-tbl td.v { text-align: right; font-weight: 800; color: #1B3328; }
    .vs-txt { text-align: center; font-size: 20px; font-weight: 900; color: #4A6357; padding-top: 76px; }
    /* Per-tier semantic colors for multiselect '등급 표시' tags (Streamlit 1.50+ [data-tag] & legacy [data-baseweb="tag"]) */
    [data-tag],
    span[data-baseweb="tag"] {
        font-weight: 800 !important;
        border-radius: 7px !important;
    }
    [data-tag][aria-label="안정"],
    span[data-baseweb="tag"]:has([title="안정"]),
    span[data-baseweb="tag"]:has([aria-label*="안정"]) {
        background-color: #10B981 !important;
        color: #FFFFFF !important;
        border: 1px solid #059669 !important;
    }
    [data-tag][aria-label="안정"] *,
    span[data-baseweb="tag"]:has([title="안정"]) *,
    span[data-baseweb="tag"]:has([aria-label*="안정"]) * {
        color: #FFFFFF !important;
        fill: #FFFFFF !important;
    }
    [data-tag][aria-label="주의"],
    span[data-baseweb="tag"]:has([title="주의"]),
    span[data-baseweb="tag"]:has([aria-label*="주의"]) {
        background-color: #F59E0B !important;
        color: #FFFFFF !important;
        border: 1px solid #D97706 !important;
    }
    [data-tag][aria-label="주의"] *,
    span[data-baseweb="tag"]:has([title="주의"]) *,
    span[data-baseweb="tag"]:has([aria-label*="주의"]) * {
        color: #FFFFFF !important;
        fill: #FFFFFF !important;
    }
    [data-tag][aria-label="경계"],
    span[data-baseweb="tag"]:has([title="경계"]),
    span[data-baseweb="tag"]:has([aria-label*="경계"]) {
        background-color: #F97316 !important;
        color: #FFFFFF !important;
        border: 1px solid #EA580C !important;
    }
    [data-tag][aria-label="경계"] *,
    span[data-baseweb="tag"]:has([title="경계"]) *,
    span[data-baseweb="tag"]:has([aria-label*="경계"]) * {
        color: #FFFFFF !important;
        fill: #FFFFFF !important;
    }
    [data-tag][aria-label="위험"],
    span[data-baseweb="tag"]:has([title="위험"]),
    span[data-baseweb="tag"]:has([aria-label*="위험"]) {
        background-color: #DC2626 !important;
        color: #FFFFFF !important;
        border: 1px solid #B91C1C !important;
    }
    [data-tag][aria-label="위험"] *,
    span[data-baseweb="tag"]:has([title="위험"]) *,
    span[data-baseweb="tag"]:has([aria-label*="위험"]) * {
        color: #FFFFFF !important;
        fill: #FFFFFF !important;
    }
    .mob-scroll-hint {
        display: none;
        font-size: 11.8px;
        font-weight: 700;
        color: #5B7468;
        margin-bottom: 6px;
        text-align: right;
    }
    .tbl-scroll {
        width: 100%;
        overflow-x: auto;
        -webkit-overflow-scrolling: touch;
    }
    /* ── Mobile & Tablet Responsive Layout (<= 768px) ── */
    @media (max-width: 768px) {
        .block-container {
            padding-top: 4.0rem !important;
            padding-left: 0.75rem !important;
            padding-right: 0.75rem !important;
            padding-bottom: 2.2rem !important;
        }
        .nav-hero {
            padding: 18px 16px 16px 16px !important;
            border-radius: 12px !important;
        }
        .nav-row-top, .nav-row-bot {
            flex-direction: column !important;
            align-items: flex-start !important;
            gap: 9px !important;
        }
        .nav-row-top { margin-bottom: 12px !important; }
        .nav-row-bot { padding-top: 12px !important; }
        .nav-title {
            font-size: 21px !important;
            line-height: 1.28 !important;
            word-break: keep-all !important;
        }
        .nav-sub {
            font-size: 13.5px !important;
            line-height: 1.5 !important;
            word-break: keep-all !important;
        }
        .nav-pill {
            white-space: normal !important;
            font-size: 11.6px !important;
            line-height: 1.4 !important;
            padding: 6px 12px !important;
            max-width: 100% !important;
        }
        .nav-meta {
            white-space: normal !important;
            font-size: 11.4px !important;
        }
        div[data-testid="stHorizontalBlock"] {
            gap: 10px !important;
        }
        div[class*="st-key-card_"] {
            height: auto !important;
            min-height: 0 !important;
            max-height: none !important;
            padding: 14px !important;
            overflow: hidden !important;
        }
        div[class*="st-key-card_"] > div,
        div[class*="st-key-card_"] div[data-testid="stVerticalBlockBorderWrapper"],
        div[class*="st-key-card_"] div[data-testid="stVerticalBlock"],
        div[class*="st-key-card_"] div[data-testid="stLayoutWrapper"],
        div[data-testid="stVerticalBlockBorderWrapper"][style*="height"] {
            height: auto !important;
            min-height: 0 !important;
            max-height: none !important;
            overflow: visible !important;
        }
        div[class*="st-key-card_cmp_"] div[style*="height:232px"] {
            height: auto !important;
            min-height: 0 !important;
            display: block !important;
        }
        div[class*="st-key-card_cmp_"] div[data-testid="stColumn"]:last-child {
            display: none !important;
        }
        div[class*="st-key-card_cmp_"] .sec-head {
            flex-wrap: nowrap !important;
            align-items: center !important;
            justify-content: space-between !important;
            gap: 10px !important;
        }
        div[class*="st-key-card_cmp_"] .mob-mini-ring {
            display: inline-flex !important;
            align-items: center !important;
            gap: 6px !important;
            flex-shrink: 0 !important;
        }
        div[class*="st-key-card_cmp_"] .mob-mini-ring svg {
            width: 52px !important;
            height: 52px !important;
            margin: 0 !important;
        }
        .mob-only-gu-top3 { display: flex !important; }
        .desk-only-map-note { display: none !important; }
        .t3-kpi-div {
            border-left: none !important;
            padding-left: 0 !important;
            border-top: 1px solid #E8F0EC !important;
            padding-top: 10px !important;
        }
        .t3-ext-div {
            border-left: none !important;
            padding-left: 0 !important;
            border-top: 1px solid #E8F0EC !important;
            padding-top: 14px !important;
        }
        .tbl-scroll {
            width: 100% !important;
            max-width: 100% !important;
            overflow-x: auto !important;
            -webkit-overflow-scrolling: touch !important;
        }
        .mini-tbl { font-size: 13.5px !important; table-layout: auto !important; }
        .mini-tbl td { padding: 7px 4px !important; }
        .mini-tbl td.k { font-size: 13px !important; }
        .mini-tbl td.v { font-size: 13.2px !important; word-break: keep-all !important; }
        div[data-testid="stElementContainer"]:has(div[data-testid="stDeckGlJsonChart"]) {
            height: 360px !important;
            max-height: 360px !important;
            overflow: hidden !important;
            margin: 4px 0 !important;
        }
        div[data-testid="stDeckGlJsonChart"],
        div[data-testid="stDeckGlJsonChart"] > div {
            height: 360px !important;
            max-height: 360px !important;
        }
        div[data-testid="stDeckGlJsonChart"] .deck-tooltip {
            left: 50% !important;
            top: 8px !important;
            transform: translateX(-50%) !important;
            width: calc(100% - 16px) !important;
            max-width: 310px !important;
            pointer-events: none !important;
            z-index: 20 !important;
        }
        div[data-testid="stDeckGlJsonChart"] .ews-map-tip {
            transform: none !important;
            width: 100% !important;
            max-width: 100% !important;
            padding: 10px 12px !important;
            box-sizing: border-box !important;
        }
        div[data-testid="stDeckGlJsonChart"] .ews-map-tip > div:first-child {
            font-size: 15px !important;
        }
        div[data-testid="stDeckGlJsonChart"] .ews-map-tip > div {
            font-size: 11.8px !important;
        }
        div[data-testid="stButton"] > button[kind="primary"],
        button[data-testid="stBaseButton-primary"],
        div[data-testid="stButton"] > button[kind="secondary"],
        button[data-testid="stBaseButton-secondary"] {
            min-height: 38px !important;
            height: auto !important;
            padding: 8px 10px !important;
        }
        div[data-testid="stButton"] > button p,
        button[data-testid^="stBaseButton-"] p {
            font-size: 13.5px !important;
        }
        div[class*="st-key-preset_cmp_"] div[data-testid="stButton"] > button[kind="secondary"],
        div[class*="st-key-preset_cmp_"] button[data-testid="stBaseButton-secondary"] {
            height: auto !important;
            min-height: 58px !important;
            padding: 10px 12px !important;
        }
        div[class*="st-key-preset_cmp_"] button p strong {
            font-size: 14.5px !important;
        }
        .kpi-wrap {
            height: auto !important;
            min-height: auto !important;
            padding: 2px 0 !important;
        }
        .kpi-k, .kpi-s { white-space: normal !important; font-size: 12.2px !important; }
        .kpi-v { font-size: 25px !important; }
        .sec-head {
            height: auto !important;
            flex-wrap: wrap !important;
            gap: 6px !important;
            font-size: 14.8px !important;
            padding-bottom: 8px !important;
        }
        .sec-tag {
            white-space: normal !important;
            font-size: 11.2px !important;
        }
        .card-note, .card-note-eq {
            height: auto !important;
            min-height: 0 !important;
            font-size: 12.6px !important;
            padding: 10px 12px !important;
        }
        .vs-txt { padding-top: 4px !important; padding-bottom: 4px !important; }
        .mob-scroll-hint { display: block !important; }
        .cmp-tbl { min-width: 680px !important; font-size: 13px !important; }
        .cmp-tbl th { font-size: 12.2px !important; padding: 8px 7px !important; }
        .cmp-tbl td { padding: 9px 7px !important; }
        .ind-tbl { min-width: 410px !important; font-size: 12.8px !important; }
        .ind-tbl th, .ind-tbl td { padding: 7px 6px !important; }
        .mob-stack {
            grid-template-columns: 1fr !important;
            gap: 12px !important;
            text-align: left !important;
            padding: 14px 16px !important;
        }
        .mob-stack > * {
            grid-column: auto !important;
            text-align: left !important;
        }
        .mob-stack div[style*="font-size:23px"] {
            font-size: 18px !important;
        }
        .mob-stack span[style*="font-size:25px"] {
            font-size: 20px !important;
        }
        div[class*="st-key-tab_panel_2"] div[data-testid="stExpander"] summary {
            padding: 12px 14px !important;
        }
        div[class*="st-key-tab_panel_2"] div[data-testid="stExpander"] summary p {
            font-size: 14.2px !important;
            line-height: 1.4 !important;
        }
        div[class*="st-key-tab_panel_2"] div[data-testid="stExpanderDetails"] {
            padding: 12px 14px 16px 14px !important;
        }
    }
    </style>
    """,
    unsafe_allow_html=True,
)


def _calc_tip_shift(lon: float, lat: float) -> str:
    """3-zone horizontal + 2-zone vertical tooltip placement so the card stays inside the map."""
    if lon < 126.92:
        tx = "12px"
    elif lon > 127.05:
        tx = "-106%"
    else:
        tx = "-50%"
    ty = "-112%" if lat < 37.51 else "18px"
    return f"translate({tx}, {ty})"


@st.cache_data(show_spinner=False)
def load_data(cache_v: str = "v3.1"):
    sc = pd.read_parquet(PROC_DIR / "ews_2025q4_scorecard.parquet")
    coords = pd.read_parquet(PROC_DIR / "ews_dashboard_coords.parquet")
    sc = sc.merge(coords, on="상권_코드", how="left")
    ind = pd.read_parquet(PROC_DIR / "ews_2025q4_industry_scores.parquet")
    hist = pd.read_parquet(PROC_DIR / "ews_dashboard_history.parquet")
    summary = json.loads((INTERIM_DIR / "modeling_summary.json").read_text(encoding="utf-8"))

    hist["분기라벨"] = hist["기준_년분기_코드"].astype(str).str[2:4] + "년 " + hist["기준_년분기_코드"].astype(str).str[4:] + "분기"
    ind["위험확률_%"] = ind["ews_prob"] * 100.0
    ind["아파트시가_억"] = ind["아파트_평균_시가"] / 1e8

    # Top culprit per district for map hover tooltip
    top_ind = (
        ind.sort_values("위험확률_%", ascending=False)
        .groupby("상권_코드", as_index=False)
        .first()[["상권_코드", "서비스_업종_코드_명", "SHAP_주요원인"]]
        .rename(columns={"서비스_업종_코드_명": "주범업종", "SHAP_주요원인": "핵심원인"})
    )
    sc = sc.merge(top_ind, on="상권_코드", how="left")
    sc["주범업종"] = sc["주범업종"].fillna("-")
    sc["핵심원인"] = sc["핵심원인"].fillna("-")

    # Unified reliable district pool (same rule as TOP 5: 점포≥50, 업종≥3, 커버리지≥30%)
    # and district-level 60/80/95% tiers so Left TOP 5 table, KPI #1, and Seoul Map match 100%
    sc_elig = sc[
        (sc["전체점포수"] >= 50)
        & (sc["분석업종수"] >= 3)
        & (sc["분석점포커버리지_%"] >= 30.0)
    ].copy()
    dq60, dq80, dq95 = np.quantile(sc_elig["종합위험확률_%"], [0.60, 0.80, 0.95])
    sc_elig["지도_위험등급"] = pd.cut(
        sc_elig["종합위험확률_%"],
        bins=[-1, dq60, dq80, dq95, 101],
        labels=["안정", "주의", "경계", "위험"],
    ).astype(str)

    # Load Seoul 25-gu GeoJSON (check both data/processed/ and project root) -> DataFrame for pydeck PolygonLayer
    gu_geo_path = PROC_DIR / "seoul_gu_boundaries.geojson"
    if not gu_geo_path.exists():
        gu_geo_path = ROOT / "seoul_gu_boundaries.geojson"
    gu_polys = []
    if gu_geo_path.exists():
        gu_geo = json.loads(gu_geo_path.read_text(encoding="utf-8"))
        gu_stats = (
            sc_elig.groupby("자치구_명", as_index=False)
            .agg(
                평균위험=("종합위험확률_%", "mean"),
                위험상권수=("지도_위험등급", lambda s: int((s == "위험").sum())),
                상권수=("상권_코드", "count"),
            )
            .set_index("자치구_명")
        )
        gu_stats["위험비율"] = gu_stats["위험상권수"] / gu_stats["상권수"] * 100.0
        r_min = float(gu_stats["위험비율"].min())
        r_max = float(gu_stats["위험비율"].max())
        for feat in gu_geo["features"]:
            gname = feat["properties"].get("name", "")
            geom = feat["geometry"]
            rings = [geom["coordinates"][0]] if geom["type"] == "Polygon" else [p[0] for p in geom["coordinates"]]
            if gname in gu_stats.index:
                avg_r = float(gu_stats.loc[gname, "평균위험"])
                ratio_r = float(gu_stats.loc[gname, "위험비율"])
                cnt_r = int(gu_stats.loc[gname, "위험상권수"])
                cnt_tot = int(gu_stats.loc[gname, "상권수"])
                t = (ratio_r - r_min) / max(r_max - r_min, 1e-6)
                red = int(round(60 + t * (220 - 60)))
                grn = int(round(150 + t * (85 - 150)))
                blu = int(round(115 + t * (75 - 115)))
                alpha = int(round(22 + t * 22))
                fill_c = [red, grn, blu, alpha]
                tip_sub = f"서울 자치구 · 주요 상권 {cnt_tot}곳"
                tip_l1 = f"위험 등급 상권 비율: {ratio_r:.1f}% ({cnt_r}/{cnt_tot}곳) · 구 평균 {avg_r:.1f}점"
                tip_l2 = "원(점) 위에 커서를 올리면 개별 상권 정보가 표시됩니다"
            else:
                fill_c = [148, 163, 184, 38]
                tip_sub = "서울 자치구"
                tip_l1 = "-"
                tip_l2 = ""
            for ring in rings:
                c_lon = float(np.mean([pt[0] for pt in ring]))
                c_lat = float(np.mean([pt[1] for pt in ring]))
                gu_polys.append({
                    "gu_name": gname,
                    "polygon": ring,
                    "fill_color": fill_c,
                    "tip_bg": "#FFFFFF",
                    "tip_bd": "#2E5A44",
                    "tip_title_c": "#1B3328",
                    "tip_shift": _calc_tip_shift(c_lon, c_lat),
                    "tip_title": gname,
                    "tip_sub": tip_sub,
                    "tip_line1": tip_l1,
                    "tip_line2": tip_l2,
                })
    gu_poly_df = pd.DataFrame(gu_polys) if gu_polys else pd.DataFrame()
    return sc, sc_elig, ind, hist, summary, gu_poly_df


sc, sc_elig, ind, hist, summary, gu_poly_df = load_data()


def render_html(s: str):
    """Render raw HTML without Markdown 4-space code-block interference."""
    clean = " ".join(line.strip() for line in s.splitlines() if line.strip())
    st.markdown(clean, unsafe_allow_html=True)


def svg_ring(pct: float, color: str, text_override: str | None = None, size: int = 58) -> str:
    """Crisp inline SVG mini ring gauge (VERDANT style)."""
    val = float(np.clip(pct, 0, 100))
    r = 22
    c = 2 * np.pi * r
    dash = c * (val / 100.0)
    lbl = text_override if text_override else f"{val:.0f}%"
    return (
        f'<svg width="{size}" height="{size}" viewBox="0 0 56 56" style="flex-shrink:0">'
        f'<circle cx="28" cy="28" r="{r}" fill="none" stroke="#E2E8F0" stroke-width="5.5"/>'
        f'<circle cx="28" cy="28" r="{r}" fill="none" stroke="{color}" stroke-width="5.5" '
        f'stroke-dasharray="{dash:.1f} {c:.1f}" stroke-linecap="round" transform="rotate(-90 28 28)"/>'
        f'<text x="28" y="32" text-anchor="middle" font-size="11.5" font-weight="800" fill="{color}">{lbl}</text>'
        f'</svg>'
    )


def format_culprit_signal(cr: pd.Series) -> str:
    """Concise 1-line real metric summary for a district's top culprit industry."""
    cl_v = float(cr["초과_실효폐업률"])
    c3_v = int(cr["폐업초과_3분기누적"])
    sy_v = float(cr["초과_점포당매출_yoy"])
    vy_v = float(cr["초과_점포당건수_yoy"])
    if c3_v >= 3:
        return f"3분기 누적 폐업({cl_v:+.1f}%p) · 매출 {sy_v:+.1f}%p"
    if abs(vy_v) >= 15.0 and cl_v >= 2.0:
        return f"폐업 {cl_v:+.1f}%p · 결제 건수 {vy_v:+.1f}%p"
    if c3_v >= 2:
        return f"폐업 {cl_v:+.1f}%p({c3_v}분기) · 매출 {sy_v:+.1f}%p"
    return f"폐업 {cl_v:+.1f}%p · 매출 {sy_v:+.1f}%p"


# ── Bright White & Sage Minimal Header (Crisp 2-Row Balanced Layout) ──
render_html(
    """
    <div class="nav-hero">
      <div class="nav-row-top">
        <div class="nav-title">서울 상권 위험 신호 대시보드</div>
        <div class="nav-pill">✓ 최종 테스트(24Q4~25Q2) · 안정 대비 28.5배 (매출 버티던 곳 31.4배)</div>
      </div>
      <div class="nav-row-bot">
        <div class="nav-sub">외형 매출은 유지되지만 <strong>최근 3분기(9개월) 누적 초과 폐업과 결제 건수 감소</strong>가 먼저 나타나는 상권을 3~6개월 전에 포착합니다.<br><span style="font-size:13.8px;color:#4A6357;">(최종 테스트 24Q4~25Q2: 위험 상위 20% 경보로 실제 쇠퇴의 68.9% 사전 포착)</span></div>
        <div class="nav-meta">2025년 4분기 기준 예측 (실제 결과 미확인)</div>
      </div>
      <div style="margin-top:8px;padding-top:8px;border-top:1px solid #E5ECE8;font-size:12.8px;color:#5B7468;">※ <strong>'쇠퇴' 기준:</strong> 향후 1~2분기(3~6개월) 내 ① 2분기 연속 동종업종 평균 초과 폐업 + ② 점포당 매출 평균 대비 -15%p 이상 동시 하락</div>
    </div>
    """
)

# ── Top 3-Tab Chunky Sage Navigation Buttons (100% Guaranteed Styling) ──
NAV_TABS = [
    "🎯 1. 위험 상권 TOP 5 & 서울 지도",
    "⚡ 2. 두 상권 1:1 나란히 비교하기",
    "✅ 3. 모델 검증 결과 & 실전 활용법",
]
if "nav_mode" not in st.session_state:
    st.session_state.nav_mode = NAV_TABS[0]

def _set_nav_mode(target: str) -> None:
    st.session_state.nav_mode = target


render_html(
    '<div style="font-size:13px;font-weight:800;color:#4A6357;margin:4px 0 0 2px;">👇 보고 싶은 화면을 골라 눌러 보세요</div>'
)
nav_cols = st.columns(3)
for idx, label in enumerate(NAV_TABS):
    is_active = st.session_state.nav_mode == label
    nav_cols[idx].button(
        label,
        key=f"nav_tab_{idx}",
        type="primary" if is_active else "secondary",
        width="stretch",
        on_click=_set_nav_mode,
        args=(label,),
    )
mode = st.session_state.nav_mode
active_tab_idx = NAV_TABS.index(mode) if mode in NAV_TABS else 0


# ==============================================================================
# MODE 1: Conclusion-First Executive Dashboard + Live Seoul Risk Map
# ==============================================================================
with st.container(key=f"tab_panel_{active_tab_idx}"):
    if mode == "🎯 1. 위험 상권 TOP 5 & 서울 지도":
        n_tot = len(sc_elig)
        n_risk_d = int((sc_elig["지도_위험등급"] == "위험").sum())
        n_warn_plus = int(sc_elig["지도_위험등급"].isin(["경계", "위험"]).sum())
        pct_risk_d = n_risk_d / n_tot * 100.0
        risk_cut_95 = float(np.quantile(sc_elig["종합위험확률_%"], 0.95))

        # ── ROW 1: Left (1/4) = 4 Vertical KPI Stack | Right (3/4) = Full-Width Large-Font TOP 5 Table ──
        r1_l, r1_r = st.columns([1, 3])

        with r1_l:
            with st.container(border=True, key="card_kpi_1"):
                render_html(
                    f"""<div class="kpi-wrap" title="2025년 4분기 기준(실제 결과 미확인): 주요 {n_tot:,}곳 중 위험(상위 5%, {risk_cut_95:.1f}점↑) {n_risk_d}곳, 경계+위험(상위 20%) {n_warn_plus}곳">
                      <div>
                        <div class="kpi-k">2025Q4 위험 등급 (상위 5%)</div>
                        <div class="kpi-v" style="color:#DC2626">{n_risk_d}곳</div>
                        <div class="kpi-s">주요 {n_tot:,}곳 중 · 상위 20%는 <strong>{n_warn_plus}곳</strong></div>
                      </div>
                      {svg_ring(pct_risk_d, "#DC2626", f"{pct_risk_d:.0f}%", size=64)}
                    </div>"""
                )
            with st.container(border=True, key="card_kpi_2"):
                render_html(
                    f"""<div class="kpi-wrap" title="전체 TOP 5 중 3위(64.9점)이나, 외형 매출이 플러스(+)로 유지되는 상권 중에서는 위험 1위">
                      <div>
                        <div class="kpi-k">매출 버티는 곳 중 위험 1위</div>
                        <div class="kpi-v" style="color:#EA580C;font-size:27px;">발산역(마곡)</div>
                        <div class="kpi-s">전체 3위 · 매출 <strong>+0.9%p</strong> · 64.9점</div>
                      </div>
                      {svg_ring(64.9, "#EA580C", "64.9", size=64)}
                    </div>"""
                )
            with st.container(border=True, key="card_kpi_3"):
                render_html(
                    f"""<div class="kpi-wrap" title="최종 테스트(2024Q4~2025Q2, 상위 20% 경보 기준): 실제 쇠퇴의 68.9% 사전 포착 · 경보 적중률(정밀도) 13.1%(평균 3.8%의 3.4배)">
                      <div>
                        <div class="kpi-k">상위 20% 경보 사전 포착률</div>
                        <div class="kpi-v" style="color:#0D9488">68.9%</div>
                        <div class="kpi-s">적중률(정밀도) <strong>13.1%</strong> · 평균의 3.4배</div>
                      </div>
                      {svg_ring(68.9, "#0D9488", "68.9%", size=64)}
                    </div>"""
                )
            with st.container(border=True, key="card_kpi_4"):
                render_html(
                    f"""<div class="kpi-wrap" title="최종 테스트(2024Q4~2025Q2): 위험 등급 실제 쇠퇴율 29.04% vs 안정 등급 1.02%(28.5배), 매출 버티던 곳은 29.66% vs 0.95%(31.4배)">
                      <div>
                        <div class="kpi-k">위험 등급, 안정보다 더 많이 쇠퇴</div>
                        <div class="kpi-v" style="color:#059669">28.5배</div>
                        <div class="kpi-s">위험 <strong>29.0%</strong> vs 안정 <strong>1.0%</strong> · 버팀 31.4배</div>
                      </div>
                      {svg_ring(100.0, "#059669", "28.5배", size=64)}
                    </div>"""
                )

        with r1_r:
            with st.container(border=True, key="card_top5"):
                st.markdown(
                    '<div class="sec-head" style="font-size:19.5px;">🚨 위험 신호가 큰 상권 TOP 5 &amp; 위험 점수가 낮은 대안 <span class="sec-tag" style="font-size:13px;">2025Q4 기준 · 근거리·동일업종 안정 매칭</span></div>',
                    unsafe_allow_html=True,
                )
                top5 = summary.get("top5_2025q4") or summary.get("top5_2026h1") or []
                rows_html = []
                for i, r in enumerate(top5, start=1):
                    p_risk = float(r.get("종합위험지수", r.get("종합위험확률_%", 0.0)))
                    cname = r["상권_코드_명"]
                    p_alt = float(r.get("대체상권_위험지수", r.get("대체상권_위험확률_%", 0.0)))
                    alt_raw = r.get("추천_안정대체상권", "-")
                    alt_short = alt_raw.split(" (")[0]
                    alt_meta = alt_raw.split(" (")[1].rstrip(")") if " (" in alt_raw else ""
                    # Compute exact culprit metrics from 2025Q4 industry scores (guaranteed 1-line concise format)
                    c_sub = ind[ind["상권_코드_명"] == cname].sort_values("위험확률_%", ascending=False)
                    if len(c_sub):
                        cr = c_sub.iloc[0]
                        culprit_lbl = f"{cr['서비스_업종_코드_명']}({cr['위험확률_%']:.1f}점)"
                        reason_txt = format_culprit_signal(cr)
                    else:
                        culprit_raw = r.get("최고위험업종(위험지수)", r.get("주범업종(위험확률)", "-"))
                        culprit_lbl = culprit_raw.split(",")[0]
                        reason_txt = r.get("SHAP_핵심원인", "-").split(",")[0]
                    star = ' <span class="pill p-경계" style="font-size:10px;padding:1px 5px;vertical-align:middle;line-height:1.2;" title="외형 매출이 유지되는 상권 중 위험 1위">★</span>' if "발산역" in cname else ""
                    rows_html.append(
                        f"""
                        <tr>
                          <td style="width:27%">
                            <strong style="font-size:17.2px;font-weight:900;color:#1B3328">{i}. {cname}</strong>{star}<br>
                            <span style="font-size:12.8px;font-weight:500;color:#4A6357;letter-spacing:-0.25px;white-space:nowrap;">{r['자치구_명']} · {r['상권_구분_코드_명']} · 아파트 {r['아파트시가_억']:.1f}억</span>
                          </td>
                          <td style="width:17%;white-space:nowrap;">
                            <strong style="color:#DC2626;font-size:17.2px;font-weight:900;white-space:nowrap;">{p_risk:.1f}점</strong> <span class="pill p-위험" style="font-size:12px;padding:2px 8px;">위험</span>
                            <div class="bar-bg"><div class="bar-fill-red" style="width:{min(100, p_risk):.0f}%"></div></div>
                          </td>
                          <td style="width:28%;color:#1E293B">
                            <strong style="font-size:16.2px;font-weight:800">{culprit_lbl}</strong><br>
                            <span style="font-size:12.8px;font-weight:500;color:#4A6357;letter-spacing:-0.25px;white-space:nowrap;">{reason_txt}</span>
                          </td>
                          <td style="width:28%">
                            <strong style="color:#059669;font-size:16.5px;font-weight:900">{alt_short}</strong> <span class="pill p-안정" style="font-size:12px;padding:2px 8px;">안정 {p_alt:.1f}점</span><br>
                            <span style="font-size:12.8px;font-weight:500;color:#4A6357;letter-spacing:-0.25px;white-space:nowrap;">{alt_meta}</span>
                            <div class="bar-bg"><div class="bar-fill-green" style="width:{min(100, p_alt):.0f}%"></div></div>
                          </td>
                        </tr>
                        """
                    )
                render_html(
                    f"""
                    <div class="mob-scroll-hint">← 좌우로 밀어 전체 표 보기 →</div>
                    <div class="tbl-scroll">
                    <table class="cmp-tbl">
                      <thead>
                        <tr>
                          <th>위험 신호가 큰 상권 (TOP 5)</th>
                          <th>위험 지수 (0~100점)</th>
                          <th>가장 위험한 업종(단독 점수) · 실제 신호</th>
                          <th>🌱 위험 점수가 낮은 대안 상권</th>
                        </tr>
                      </thead>
                      <tbody>{''.join(rows_html)}</tbody>
                    </table>
                    </div>
                    <div style="font-size:13px;color:#2B4538;margin-top:14px;line-height:1.58;background:#F5F8F6;border:1px solid #DCE7E1;border-radius:10px;padding:10px 14px;word-break:keep-all;">
                      <div><span class="pill p-경계" style="font-size:10px;padding:1px 5px;vertical-align:middle;line-height:1.2;">★</span> <strong>발산역(마곡)</strong>: 전체 3위(64.9점)이나 외형 매출이 유지되는(+0.9%p) 상권 중에서는 위험 1위</div>
                      <div style="margin-top:4px;color:#4A6357;font-size:12.5px;">※ <strong>점수 관계:</strong> 상권 점수는 상권 내 전체 분석 업종의 가중평균(상위 5%인 <strong>{risk_cut_95:.1f}점 이상 '위험'</strong>), 괄호 점수는 해당 업종 단독 점수입니다.</div>
                      <div style="margin-top:3px;color:#4A6357;font-size:12.5px;">※ <strong>2025년 4분기 기준 예측(2026년 실제 결과 미확인)</strong> · 대안 5곳은 동일 유형·근접 거리·동일 업종 안정 기준 수동 검토(발산역→노량진역은 근접 예외로 동일 유형·유사 집값 우선)이며, 도심 상업지구는 현장 상가 월세를 꼭 확인하세요.</div>
                    </div>
                    """
                )

        # ── ROW 2: Left (3/5) = Interactive Click-to-Zoom Seoul Map | Right (2/5) = Fixed Gu TOP 7 (Top) + Selected Gu Dong TOP 7 (Bottom) ──
        gu_list = ["서울 전체"] + sorted(sc_elig["자치구_명"].dropna().unique().tolist())
        if "map_gu" not in st.session_state:
            st.session_state["map_gu"] = "서울 전체"

        # Sync map click & TOP 7 lollipop chart click -> 자치구 filter BEFORE rendering selectbox
        map_sel = st.session_state.get("seoul_map")
        if map_sel and hasattr(map_sel, "selection") and map_sel.selection:
            objs = map_sel.selection.get("objects", {})
            clicked_gu = None
            for lid in ("gu-layer", "pts-layer"):
                items = objs.get(lid) or []
                if items and isinstance(items[0], dict) and items[0].get("gu_name"):
                    clicked_gu = items[0]["gu_name"]
                    break
            if clicked_gu and clicked_gu != st.session_state.get("_last_map_click_gu"):
                st.session_state["_last_map_click_gu"] = clicked_gu
                if clicked_gu in gu_list:
                    st.session_state["map_gu"] = clicked_gu

        chart_sel = st.session_state.get("gu_top7_chart")
        if chart_sel and hasattr(chart_sel, "selection") and chart_sel.selection:
            picked = chart_sel.selection.get("gu_pick")
            chart_gu = None
            if isinstance(picked, list) and picked and isinstance(picked[0], dict):
                chart_gu = picked[0].get("지역명")
            elif isinstance(picked, dict):
                vals = picked.get("지역명")
                if isinstance(vals, list) and vals:
                    chart_gu = vals[0]
                elif isinstance(vals, str):
                    chart_gu = vals
            if chart_gu and chart_gu != st.session_state.get("_last_chart_click_gu"):
                st.session_state["_last_chart_click_gu"] = chart_gu
                if chart_gu in gu_list:
                    st.session_state["map_gu"] = chart_gu

        r2_l, r2_r = st.columns([3, 2])

        with r2_l:
            with st.container(border=True, key="card_map"):
                st.markdown(
                    f'<div class="sec-head">🗺️ 서울 주요 상권 {len(sc_elig):,}개 위험 지도 <span class="sec-tag">자치구 클릭 시 위험 상권 비교</span></div>',
                    unsafe_allow_html=True,
                )
                mf1, mf2, mf3 = st.columns([0.92, 0.85, 2.03])
                m_gu = mf1.selectbox("자치구", gu_list, key="map_gu")
                if m_gu == "서울 전체":
                    st.session_state["_last_map_click_gu"] = None
                    st.session_state["_last_chart_click_gu"] = None
                m_type = mf2.selectbox("상권 유형", ["전체", "골목상권", "발달상권", "전통시장", "관광특구"], index=0, key="map_type")
                m_tiers = mf3.multiselect("등급 표시", ["안정", "주의", "경계", "위험"], default=["안정", "주의", "경계", "위험"], key="map_tiers")
                _q60, _q80, _q95 = np.quantile(sc_elig["종합위험확률_%"], [0.60, 0.80, 0.95])
                render_html(
                    f"""
                    <div style="position:relative;z-index:2;display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:6px 12px;background:#F5F8F6;border:1px solid #DCE7E1;border-radius:8px;padding:8px 12px;font-size:12.5px;color:#2B4538;margin-bottom:4px;">
                      <span style="font-weight:800;color:#1B3328;">등급 범례 (상권 위험 지수)</span>
                      <span style="display:flex;gap:12px;flex-wrap:wrap;align-items:center;">
                        <span><span style="display:inline-block;width:10px;height:10px;border-radius:50%;background:#10B981;margin-right:4px;"></span><strong>안정</strong> &lt;{_q60:.1f}점</span>
                        <span><span style="display:inline-block;width:10px;height:10px;border-radius:50%;background:#F59E0B;margin-right:4px;"></span><strong>주의</strong> {_q60:.1f}~{_q80:.1f}점</span>
                        <span><span style="display:inline-block;width:10px;height:10px;border-radius:50%;background:#F97316;margin-right:4px;"></span><strong>경계</strong> {_q80:.1f}~{_q95:.1f}점</span>
                        <span><span style="display:inline-block;width:10px;height:10px;border-radius:50%;background:#DC2626;margin-right:4px;"></span><strong>위험</strong> {_q95:.1f}점↑</span>
                      </span>
                    </div>
                    """
                )

                mdf = sc_elig.dropna(subset=["lat", "lon"]).copy()
                if m_type != "전체":
                    mdf = mdf[mdf["상권_구분_코드_명"] == m_type]
                if m_tiers:
                    mdf = mdf[mdf["지도_위험등급"].isin(m_tiers)]

                color_map = {
                    "안정": [16, 185, 129, 235],
                    "주의": [245, 158, 11, 240],
                    "경계": [249, 115, 22, 248],
                    "위험": [220, 38, 38, 255],
                }
                rad_map = {"안정": 115, "주의": 145, "경계": 185, "위험": 265}
                mdf["color"] = [color_map.get(str(x), [100, 116, 139, 160]) for x in mdf["지도_위험등급"]]
                mdf["radius"] = [rad_map.get(str(x), 120) for x in mdf["지도_위험등급"]]
                tip_bg_map = {"위험": "#FEF2F2", "경계": "#FFF7ED", "주의": "#FEFCE8", "안정": "#ECFDF5"}
                tip_bd_map = {"위험": "#DC2626", "경계": "#EA580C", "주의": "#CA8A04", "안정": "#059669"}
                tip_tc_map = {"위험": "#991B1B", "경계": "#9A3412", "주의": "#854D0E", "안정": "#065F46"}
                mdf["tip_bg"] = [tip_bg_map.get(str(x), "#FFFFFF") for x in mdf["지도_위험등급"]]
                mdf["tip_bd"] = [tip_bd_map.get(str(x), "#2E5A44") for x in mdf["지도_위험등급"]]
                mdf["tip_title_c"] = [tip_tc_map.get(str(x), "#1B3328") for x in mdf["지도_위험등급"]]
                mdf["tip_shift"] = [
                    _calc_tip_shift(lon, lat)
                    for lon, lat in zip(mdf["lon"], mdf["lat"])
                ]
                mdf["gu_name"] = mdf["자치구_명"].astype(str)
                mdf["tip_title"] = mdf["상권_코드_명"].astype(str)
                mdf["tip_sub"] = mdf["자치구_명"].astype(str) + " " + mdf["행정동_명"].astype(str) + " · " + mdf["상권_구분_코드_명"].astype(str)
                mdf["tip_line1"] = (
                    "위험 등급: " + mdf["지도_위험등급"].astype(str) + " (위험 지수 "
                    + mdf["종합위험확률_%"].map(lambda x: f"{x:.1f}점") + ")"
                )
                mdf["tip_line2"] = (
                    "업종 평균 대비 매출: "
                    + mdf["가중_초과점포당매출_yoy"].map(lambda x: f"{x:+.1f}%p" if pd.notna(x) else "-")
                    + " | 가장 위험한 업종: " + mdf["주범업종"].astype(str)
                )

                if len(mdf) > 0:
                    # Keep steady initial Seoul view (user controls zoom/pan manually via scroll)
                    center_lat, center_lon, zoom_lv = 37.564, 126.985, 9.8

                    layers_list = []
                    if len(gu_poly_df) > 0:
                        poly_disp = gu_poly_df.copy()
                        # Clean airy tint for all 25 districts; crisp bright yellow for the selected district
                        poly_disp["disp_fill"] = [
                            [250, 204, 21, 130] if g == m_gu else [163, 198, 178, 24]
                            for g in poly_disp["gu_name"]
                        ]
                        poly_disp["disp_line"] = [
                            [202, 138, 4, 225] if g == m_gu else [72, 98, 84, 145]
                            for g in poly_disp["gu_name"]
                        ]
                        gu_layer = pdk.Layer(
                            "PolygonLayer",
                            id="gu-layer",
                            data=poly_disp,
                            get_polygon="polygon",
                            stroked=True,
                            filled=True,
                            extruded=False,
                            get_fill_color="disp_fill",
                            get_line_color="disp_line",
                            get_line_width=22,
                            line_width_min_pixels=0.9,
                            line_width_max_pixels=1.4,
                            pickable=True,
                            auto_highlight=True,
                            highlight_color=[254, 240, 138, 135],
                        )
                        layers_list.append(gu_layer)

                    pts_layer = pdk.Layer(
                        "ScatterplotLayer",
                        id="pts-layer",
                        data=mdf[["gu_name", "tip_bg", "tip_bd", "tip_title_c", "tip_shift", "tip_title", "tip_sub", "tip_line1", "tip_line2", "lat", "lon", "color", "radius"]],
                        get_position="[lon, lat]",
                        get_fill_color="color",
                        get_radius="radius",
                        stroked=True,
                        get_line_color=[255, 255, 255, 235],
                        get_line_width=18,
                        line_width_min_pixels=1.2,
                        pickable=True,
                        radius_min_pixels=4.5,
                        radius_max_pixels=17,
                    )
                    layers_list.append(pts_layer)

                    view = pdk.ViewState(
                        latitude=center_lat,
                        longitude=center_lon,
                        zoom=zoom_lv,
                        min_zoom=8.8,
                        max_zoom=13.5,
                        pitch=0,
                    )
                    deck = pdk.Deck(
                        layers=layers_list,
                        initial_view_state=view,
                        map_style="https://basemaps.cartocdn.com/gl/voyager-gl-style/style.json",
                        tooltip={
                            "html": (
                                "<div class='ews-map-tip' style='transform:{tip_shift};background:{tip_bg};border:1.8px solid {tip_bd};border-radius:12px;padding:13px 16px;width:260px;max-width:260px;white-space:normal;word-break:keep-all;box-shadow:0 10px 26px rgba(27,51,40,0.22);font-family:Pretendard,Apple SD Gothic Neo,Noto Sans KR,sans-serif;'>"
                                "<div style='font-size:18.5px;font-weight:900;color:{tip_title_c};margin-bottom:3px;letter-spacing:-0.3px;'>{tip_title}</div>"
                                "<div style='font-size:12.5px;font-weight:700;color:{tip_bd};margin-bottom:8px;padding-bottom:7px;border-bottom:1px solid rgba(0,0,0,0.08);'>{tip_sub}</div>"
                                "<div style='font-size:13.8px;font-weight:700;color:#1E293B;margin-bottom:4px;'>{tip_line1}</div>"
                                "<div style='font-size:12.5px;color:#475569;line-height:1.45;'>{tip_line2}</div>"
                                "</div>"
                            ),
                            "style": {
                                "backgroundColor": "transparent",
                                "padding": "0",
                                "boxShadow": "none",
                            },
                        },
                    )
                    st.pydeck_chart(
                        deck,
                        height=472,
                        selection_mode="single-object",
                        on_select="rerun",
                        key="seoul_map",
                    )
                    _tour_df = sc_elig[sc_elig["상권_구분_코드_명"] == "관광특구"]
                    _tour_n = len(_tour_df)
                    _tour_r = int((_tour_df["지도_위험등급"] == "위험").sum())
                    _tour_pct = (_tour_r / _tour_n * 100.0) if _tour_n else 0.0
                    _tour_avg = float(_tour_df["종합위험확률_%"].mean()) if _tour_n else 0.0
                    type_guide = {
                        "전체": (
                            "<strong>📌 상권 유형별 위험 등급 비율 (총 955곳):</strong> "
                            "<strong>발달상권</strong> 7.3%(233) · "
                            "<strong>골목상권</strong> 5.1%(534) · "
                            "<strong>전통시장</strong> 2.2%(182) · "
                            f"<strong>관광특구</strong> {_tour_pct:.1f}%({_tour_n})"
                        ),
                        "발달상권": (
                            "<strong>📌 발달상권 (233곳):</strong> "
                            "위험 등급 비율 <strong>7.3%</strong>(17곳) · 평균 위험 지수 <strong>34.4점</strong>으로 상권 유형 중 가장 높습니다."
                        ),
                        "골목상권": (
                            "<strong>📌 골목상권 (534곳):</strong> "
                            "위험 등급 비율 <strong>5.1%</strong>(27곳) · 평균 위험 지수 <strong>30.3점</strong>이며 서울 전체 주요 상권의 55.9%를 차지합니다."
                        ),
                        "전통시장": (
                            "<strong>📌 전통시장 (182곳):</strong> "
                            "위험 등급 비율 <strong>2.2%</strong>(4곳) · 평균 위험 지수 <strong>24.0점</strong>으로 주요 3유형 중 가장 낮습니다."
                        ),
                        "관광특구": (
                            f"<strong>📌 관광특구 ({_tour_n}곳):</strong> "
                            f"위험 등급 비율 <strong>{_tour_pct:.1f}%</strong>({_tour_r}곳) · 평균 위험 지수 <strong>{_tour_avg:.1f}점</strong>입니다(소수 특수 상권)."
                        ),
                    }[m_type]
                    if m_gu != "서울 전체":
                        _gu_df = sc_elig[sc_elig["자치구_명"] == m_gu].sort_values("종합위험확률_%", ascending=False)
                        _gu_n = len(_gu_df)
                        _gu_r = int((_gu_df["지도_위험등급"] == "위험").sum())
                        _gu_rpct = (_gu_r / _gu_n * 100.0) if _gu_n else 0.0
                        _gu_avg_v = float(_gu_df["종합위험확률_%"].mean()) if _gu_n else 0.0
                        _top3_items = []
                        for _idx, (_, _gr) in enumerate(_gu_df.head(3).iterrows(), start=1):
                            _gt = str(_gr["지도_위험등급"])
                            _gp = float(_gr["종합위험확률_%"])
                            _gcol = {"위험": "#DC2626", "경계": "#EA580C", "주의": "#CA8A04", "안정": "#059669"}.get(_gt, "#334155")
                            _top3_items.append(
                                f"<div style='background:#FFFFFF;border:1px solid #DCE7E1;border-radius:8px;padding:6px 10px;display:flex;align-items:center;justify-content:space-between;gap:8px;flex:1;min-width:145px;'>"
                                f"<span style='font-weight:800;color:#1B3328;font-size:12.8px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;'>{_idx}. {_gr['상권_코드_명']}</span>"
                                f"<span style='display:flex;align-items:center;gap:4px;flex-shrink:0;'><strong style='color:{_gcol};font-size:12.8px;'>{_gp:.1f}점</strong><span class='pill p-{_gt}' style='font-size:10.5px;padding:1px 6px;'>{_gt}</span></span>"
                                f"</div>"
                            )
                        render_html(
                            f"""
                            <div class="card-note mob-only-gu-top3" style="min-height:96px;flex-direction:column;justify-content:center;gap:8px;background:#F2F7F4;border-color:#C7DCD0;">
                              <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:6px;">
                                <strong style="color:#1B3328;font-size:13.6px;">📍 {m_gu} 위험 상권 TOP 3</strong>
                                <span style="font-size:12.2px;color:#4A6357;font-weight:700;">주요 {_gu_n}곳 · 위험 <strong style="color:#DC2626;">{_gu_r}곳({_gu_rpct:.1f}%)</strong> · 평균 {_gu_avg_v:.1f}점</span>
                              </div>
                              <div style="display:flex;flex-wrap:wrap;gap:6px;">{''.join(_top3_items)}</div>
                            </div>
                            <div class="card-note desk-only-map-note" style="min-height:74px;padding:10px 14px;display:flex;flex-direction:column;justify-content:center;">
                              <div style="margin-bottom:4px;font-size:12.5px;letter-spacing:-0.35px;">{type_guide}</div>
                              <div style="color:#5B7468;font-size:12.2px;letter-spacing:-0.2px;">💡 자치구를 클릭하면 노란색으로 강조되며 오른쪽 아래에 해당 구의 위험 점수 상위 7곳이 표시됩니다. (확대·축소는 마우스 스크롤)</div>
                            </div>
                            """
                        )
                    else:
                        render_html(
                            f"""
                            <div class="card-note" style="min-height:74px;padding:10px 14px;display:flex;flex-direction:column;justify-content:center;">
                              <div style="margin-bottom:4px;font-size:12.5px;letter-spacing:-0.35px;">{type_guide}</div>
                              <div style="color:#5B7468;font-size:12.2px;letter-spacing:-0.2px;">💡 자치구를 클릭하면 노란색으로 강조되며 오른쪽 아래에 해당 구의 위험 점수 상위 7곳이 표시됩니다. (확대·축소는 마우스 스크롤)</div>
                            </div>
                            """
                        )
                else:
                    st.info("표시할 상권이 없습니다.")

        def build_lollipop(
            df_rank: pd.DataFrame,
            ref_avg: float,
            x_title: str,
            entity_label: str,
            height: int = 232,
            use_tier_color: bool = False,
            show_delta: bool = False,
        ) -> alt.Chart:
            top_n = df_rank.head(7).copy()
            top_n["기준평균"] = ref_avg
            top_n["평균대비"] = top_n["평균위험"] - ref_avg
            if show_delta:
                top_n["점수라벨"] = top_n.apply(lambda r: f"{r['평균위험']:.1f}점 ({r['평균대비']:+.1f})", axis=1)
            else:
                top_n["점수라벨"] = top_n["평균위험"].map(lambda v: f"{v:.1f}점")

            min_val = min(ref_avg, float(top_n["평균위험"].min()))
            max_val = max(ref_avg, float(top_n["평균위험"].max()))
            span = max(max_val - min_val, 3.0)
            x_min = max(0.0, round(min_val - span * 0.12, 1))
            x_max = round(max_val + span * (0.46 if show_delta else 0.28), 1)
            step = 1 if span <= 7 else (2 if span <= 16 else 5)
            t_start = int(np.ceil(x_min / step) * step)
            t_end = int(np.floor((max_val + span * 0.08) / step) * step)
            x_ticks = list(range(t_start, t_end + 1, step))

            y_enc = alt.Y(
                "지역명:N",
                sort=top_n["지역명"].tolist(),
                title=None,
                axis=alt.Axis(labelFontSize=12.8, labelFontWeight="bold", labelColor="#1B3328", labelPadding=7, labelLimit=145),
            )
            x_scale = alt.Scale(domain=[x_min, x_max], zero=False, nice=False)
            x_axis = alt.Axis(values=x_ticks, format="d", title=x_title, titleFontSize=11.5, titlePadding=6)
            if use_tier_color:
                dot_color = alt.Color(
                    "등급:N",
                    scale=alt.Scale(domain=["안정", "주의", "경계", "위험"], range=["#10B981", "#F59E0B", "#F97316", "#DC2626"]),
                    legend=None,
                )
                dot_tooltip = [
                    alt.Tooltip("지역명:N", title="상권명"),
                    alt.Tooltip("행정동:N", title="행정동"),
                    alt.Tooltip("등급:N", title="위험 등급"),
                    alt.Tooltip("평균위험:Q", format=".1f", title="위험 지수(점)"),
                    alt.Tooltip("평균대비:Q", format="+.1f", title="구 평균 대비(점)"),
                    alt.Tooltip("초과매출:Q", format="+.1f", title="업종 평균 대비 매출(%p)"),
                    alt.Tooltip("주범업종:N", title="가장 위험한 업종"),
                ]
            else:
                # Neutral deep-sage gradient
                dot_color = alt.Color(
                    "평균위험:Q",
                    scale=alt.Scale(range=["#86B49B", "#1B4332"]),
                    legend=None,
                )
                dot_tooltip = [
                    alt.Tooltip("지역명:N", title=entity_label),
                    alt.Tooltip("평균위험:Q", format=".1f", title="평균 위험 지수(점)"),
                    alt.Tooltip("평균대비:Q", format="+.1f", title="기준 평균 대비(점)"),
                    alt.Tooltip("상권수:Q", title="주요 상권 수"),
                    alt.Tooltip("위험상권수:Q", title="위험 등급 상권 수"),
                    alt.Tooltip("초과매출:Q", format="+.1f", title="업종 평균 대비 매출(%p)"),
                ]
            stem_col = "#E2B8A6" if use_tier_color else "#A7C4B5"
            stems = (
                alt.Chart(top_n)
                .mark_rule(strokeWidth=3.5, color=stem_col, opacity=0.9)
                .encode(
                    y=y_enc,
                    x=alt.X("기준평균:Q", scale=x_scale, axis=x_axis),
                    x2="평균위험:Q",
                    tooltip=dot_tooltip,
                )
            )
            avg_rule = (
                alt.Chart(pd.DataFrame({"avg": [ref_avg]}))
                .mark_rule(color="#2E5A44", strokeDash=[5, 4], strokeWidth=1.8)
                .encode(x=alt.X("avg:Q", scale=x_scale), tooltip=alt.value(None))
            )
            dots = (
                alt.Chart(top_n)
                .mark_circle(size=220, opacity=1.0, stroke="#FFFFFF", strokeWidth=1.8)
                .encode(y=y_enc, x=alt.X("평균위험:Q", scale=x_scale), color=dot_color, tooltip=dot_tooltip)
            )
            labels = (
                alt.Chart(top_n)
                .mark_text(align="left", dx=10, fontSize=12.6, fontWeight="bold", color="#1B3328")
                .encode(y=y_enc, x=alt.X("평균위험:Q", scale=x_scale), text="점수라벨:N", tooltip=dot_tooltip)
            )
            return (
                (avg_rule + stems + dots + labels)
                .properties(
                    height=height,
                    autosize=alt.AutoSizeParams(type="fit", contains="padding"),
                    padding={"left": 8, "right": 14, "top": 6, "bottom": 4},
                )
                .configure_view(strokeWidth=0)
            )

        with r2_r:
            # Top Card (ALWAYS FIXED): Seoul 25-Gu TOP 7
            with st.container(border=True, key="card_gu_top7"):
                gu_rank = (
                    sc_elig.groupby("자치구_명", as_index=False)
                    .agg(
                        평균위험=("종합위험확률_%", "mean"),
                        위험상권수=("지도_위험등급", lambda s: int((s == "위험").sum())),
                        상권수=("상권_코드", "count"),
                    )
                    .rename(columns={"자치구_명": "지역명"})
                )
                gu_rank["위험비율"] = gu_rank["위험상권수"] / gu_rank["상권수"] * 100.0
                gu_rank = gu_rank.sort_values(["위험비율", "위험상권수"], ascending=False)
                seoul_ratio = float((sc_elig["지도_위험등급"] == "위험").mean() * 100.0)
                st.markdown(
                    f'<div class="sec-head" style="font-size:15.5px;">📍 자치구별 위험 상권 비율 TOP 7 <span class="sec-tag">점 클릭 시 지도 연동 · 평균 {seoul_ratio:.1f}%</span></div>',
                    unsafe_allow_html=True,
                )
                g7 = gu_rank.head(7).copy()
                g7["기준"] = 0.0
                g7["평균배수"] = g7["위험비율"] / seoul_ratio
                g7["라벨"] = g7.apply(lambda r: f"{r['위험비율']:.1f}% ({int(r['위험상권수'])}/{int(r['상권수'])}곳)", axis=1)
                g7["선택여부"] = g7["지역명"].eq(m_gu)
                g_x_max = float(np.ceil(g7["위험비율"].max() * 1.42))
                g_y = alt.Y(
                    "지역명:N",
                    sort=g7["지역명"].tolist(),
                    title=None,
                    axis=alt.Axis(labelFontSize=12.8, labelFontWeight="bold", labelColor="#1B3328", labelPadding=7),
                )
                g_xs = alt.Scale(domain=[0, g_x_max], nice=False)
                g_tip = [
                    alt.Tooltip("지역명:N", title="자치구"),
                    alt.Tooltip("위험비율:Q", format=".1f", title="위험 등급 상권 비율(%)"),
                    alt.Tooltip("위험상권수:Q", title="위험 등급 상권 수"),
                    alt.Tooltip("상권수:Q", title="주요 상권 수"),
                    alt.Tooltip("평균배수:Q", format=".1f", title="서울 평균 대비(배)"),
                    alt.Tooltip("평균위험:Q", format=".1f", title="구 평균 위험 지수(점)"),
                ]
                gu_pick = alt.selection_point(name="gu_pick", fields=["지역명"], on="click", clear=False)
                g_stems = alt.Chart(g7).mark_rule(strokeWidth=3.5, color="#A7C4B5", opacity=0.9).encode(
                    y=g_y,
                    x=alt.X("기준:Q", scale=g_xs, axis=alt.Axis(values=list(range(0, int(g_x_max) + 1, 2)), format="d", title=f"구 내 '위험' 등급 상권 비율 (%) · 점선 = 서울 평균 {seoul_ratio:.1f}%", titleFontSize=11.5, titlePadding=6)),
                    x2="위험비율:Q",
                    tooltip=g_tip,
                )
                g_avg = alt.Chart(pd.DataFrame({"avg": [seoul_ratio]})).mark_rule(color="#2E5A44", strokeDash=[5, 4], strokeWidth=1.8).encode(
                    x=alt.X("avg:Q", scale=g_xs), tooltip=alt.value(None)
                )
                g_dots = (
                    alt.Chart(g7)
                    .mark_circle(opacity=1.0, cursor="pointer")
                    .encode(
                        y=g_y,
                        x=alt.X("위험비율:Q", scale=g_xs),
                        color=alt.Color("위험비율:Q", scale=alt.Scale(range=["#86B49B", "#1B4332"]), legend=None),
                        size=alt.condition(alt.datum["선택여부"], alt.value(300), alt.value(220)),
                        stroke=alt.condition(alt.datum["선택여부"], alt.value("#CA8A04"), alt.value("#FFFFFF")),
                        strokeWidth=alt.condition(alt.datum["선택여부"], alt.value(3.0), alt.value(1.8)),
                        tooltip=g_tip,
                    )
                    .add_params(gu_pick)
                )
                g_lbls = (
                    alt.Chart(g7)
                    .mark_text(align="left", dx=11, fontSize=12.6, fontWeight="bold", color="#1B3328")
                    .encode(y=g_y, x=alt.X("위험비율:Q", scale=g_xs), text="라벨:N", tooltip=g_tip)
                )
                st.altair_chart(
                    (g_avg + g_stems + g_dots + g_lbls)
                    .properties(
                        height=298,
                        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
                        padding={"left": 8, "right": 14, "top": 6, "bottom": 4},
                    )
                    .configure_view(strokeWidth=0),
                    width="stretch",
                    on_select="rerun",
                    selection_mode="gu_pick",
                    key="gu_top7_chart",
                )

            # Bottom Card (DYNAMIC): Selected Gu -> Top 7 Districts by Risk Score
            with st.container(border=True, key="card_dong_top7"):
                if m_gu == "서울 전체":
                    st.markdown(
                        '<div class="sec-head" style="font-size:15.5px;">🚨 선택 자치구 위험 점수 상위 7곳 <span class="sec-tag">지도 · 그래프 연동</span></div>',
                        unsafe_allow_html=True,
                    )
                    render_html(
                        """
                        <div style="height:298px;box-sizing:border-box;display:flex;flex-direction:column;justify-content:center;align-items:center;text-align:center;background:#F5F8F6;border:1.5px dashed #C2D8CC;border-radius:12px;padding:18px;">
                          <div style="font-size:28px;margin-bottom:10px;">👈</div>
                          <div style="font-size:15.5px;font-weight:800;color:#1B3328;margin-bottom:6px;">왼쪽 지도나 위 TOP 7 그래프에서 자치구를 클릭해 보세요</div>
                          <div style="font-size:13.5px;color:#4A6357;line-height:1.55;">원하는 구나 동그라미 점을 클릭하면 지도가 함께 강조되고,<br>해당 구의 <strong>위험 점수 상위 7곳</strong>이 여기에 표시됩니다.</div>
                        </div>
                        """
                    )
                else:
                    gu_sub = sc_elig[sc_elig["자치구_명"] == m_gu].copy()
                    trd_rank = (
                        gu_sub[["상권_코드_명", "행정동_명", "지도_위험등급", "종합위험확률_%", "가중_초과점포당매출_yoy", "주범업종"]]
                        .rename(columns={
                            "상권_코드_명": "지역명",
                            "행정동_명": "행정동",
                            "지도_위험등급": "등급",
                            "종합위험확률_%": "평균위험",
                            "가중_초과점포당매출_yoy": "초과매출",
                        })
                        .sort_values("평균위험", ascending=False)
                    )
                    gu_avg = float(gu_sub["종합위험확률_%"].mean()) if len(gu_sub) else 30.0
                    st.markdown(
                        f'<div class="sec-head" style="font-size:15.5px;">🚨 {m_gu} 위험 점수 상위 {min(7, len(trd_rank))}곳 <span class="sec-tag">{m_gu} 평균 {gu_avg:.1f}점 대비</span></div>',
                        unsafe_allow_html=True,
                    )
                    st.altair_chart(
                        build_lollipop(trd_rank, gu_avg, f"{m_gu} 상권 위험 지수 (점 · 색상은 지도 등급과 동일)", "상권명", height=298, use_tier_color=True),
                        width="stretch",
                    )

        # ── ROW 3: Remaining 2 Summary Cards Side-by-Side (1/2 + 1/2) ──
        b2, b3 = st.columns([1, 1])

        with b2:
            with st.container(border=True, key="card_ind_top7"):
                ind_agg = (
                    ind.groupby("서비스_업종_코드_명", as_index=False)
                    .agg(
                        상권수=("상권_코드", "count"),
                        평균위험=("위험확률_%", "mean"),
                        위험상권수=("위험등급", lambda s: int((s == "위험").sum())),
                        위험비율=("위험등급", lambda s: float((s == "위험").mean() * 100.0)),
                    )
                )
                ind_top = ind_agg[ind_agg["상권수"] >= 100].sort_values("평균위험", ascending=False).head(7).copy()

                st.markdown(
                    '<div class="sec-head">🔥 평균 위험 점수 상위 7개 업종 <span class="sec-tag">100개↑ 상권 · 원 크기 = 상권 수</span></div>',
                    unsafe_allow_html=True,
                )
                bx_scale = alt.Scale(domain=[33.6, 42.2], zero=False)
                by_scale = alt.Scale(domain=[3.2, 13.0], zero=False)
                ind_tooltip = [
                    alt.Tooltip("서비스_업종_코드_명:N", title="업종"),
                    alt.Tooltip("평균위험:Q", format=".1f", title="평균 위험 지수(점)"),
                    alt.Tooltip("위험비율:Q", format=".1f", title="위험 등급 상권 비율(%)"),
                    alt.Tooltip("위험상권수:Q", title="위험 등급 상권 수"),
                    alt.Tooltip("상권수:Q", title="서울 분석 상권 수"),
                ]
                bubbles = (
                    alt.Chart(ind_top)
                    .mark_circle(opacity=0.82, stroke="#FFFFFF", strokeWidth=2)
                    .encode(
                        x=alt.X(
                            "평균위험:Q",
                            scale=bx_scale,
                            title="업종 평균 위험 지수 (점)",
                            axis=alt.Axis(values=[34, 35, 36, 37, 38, 39, 40, 41, 42], format="d"),
                        ),
                        y=alt.Y("위험비율:Q", scale=by_scale, title="위험 등급 상권 비율 (%)"),
                        size=alt.Size("상권수:Q", scale=alt.Scale(range=[260, 1450]), legend=None),
                        color=alt.Color("평균위험:Q", scale=alt.Scale(range=["#86B49B", "#1B4332"]), legend=None),
                        tooltip=ind_tooltip,
                    )
                )
                b_lbls = (
                    alt.Chart(ind_top)
                    .mark_text(dy=-18, fontSize=12.5, fontWeight="bold", color="#1B3328")
                    .encode(
                        x=alt.X("평균위험:Q", scale=bx_scale),
                        y=alt.Y("위험비율:Q", scale=by_scale),
                        text="서비스_업종_코드_명:N",
                        tooltip=ind_tooltip,
                    )
                )
                st.altair_chart(
                    (bubbles + b_lbls).properties(
                        height=282,
                        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
                    ),
                    width="stretch",
                )
                render_html(
                    '<div class="card-note card-note-eq">'
                    '<span>※ 오른쪽 위일수록 평균 점수와 위험 상권 비율이 모두 높고, 원이 클수록 서울 내 분석 상권이 많은 업종입니다 (100개↑ 상권 보유).</span>'
                    '</div>'
                )

        with b3:
            with st.container(border=True, key="card_shap"):
                st.markdown(
                    '<div class="sec-head">🔍 위험 판단 핵심 기준 TOP 4 <span class="sec-tag" title="테스트 42,155건 중 5,000건 무작위 표본 SHAP 절댓값 평균 기준, 1위=100 상대 지수">테스트 5,000건 무작위 표본</span></div>',
                    unsafe_allow_html=True,
                )
                render_html(
                    """
                    <div style="display:flex;flex-direction:column;justify-content:space-between;height:282px;padding:4px 0;box-sizing:border-box;">
                      <div style="font-size:13.5px;color:#536B60;margin:0;">
                        테스트 표본(5,000건 무작위 추출)에서 위험·안정을 가를 때 가장 크게 참고하는 영향 요인입니다. (1위=100 상대 크기)
                      </div>
                      <div title="SHAP 절댓값 평균: 0.650">
                        <div style="display:flex;justify-content:space-between;font-size:14.2px;"><span><strong>1. [이번 분기 폐업]</strong> 동일 업종 평균보다 폐업이 많음</span><strong style="color:#1B3328">100 (기준)</strong></div>
                        <div class="bar-bg" style="height:10px"><div class="bar-fill-red" style="width:100%;background:#2E5A44"></div></div>
                      </div>
                      <div title="SHAP 절댓값 평균: 0.295">
                        <div style="display:flex;justify-content:space-between;font-size:14.2px;"><span><strong>2. [최근 3분기(9개월) 누적]</strong> 평균 초과 폐업 반복</span><strong style="color:#2B4538">45</strong></div>
                        <div class="bar-bg" style="height:10px"><div class="bar-fill-red" style="width:45%;background:#4A745E"></div></div>
                      </div>
                      <div title="SHAP 절댓값 평균: 0.270">
                        <div style="display:flex;justify-content:space-between;font-size:14.2px;"><span><strong>3. [전년 대비 매출]</strong> 동일 업종 평균보다 매출이 빨리 꺾임</span><strong style="color:#2B4538">42</strong></div>
                        <div class="bar-bg" style="height:10px"><div class="bar-fill-red" style="width:42%;background:#668E79"></div></div>
                      </div>
                      <div title="SHAP 절댓값 평균: 0.178">
                        <div style="display:flex;justify-content:space-between;font-size:14.2px;"><span><strong>4. [2분기(6개월) 전 매출]</strong> 반년 전부터 이미 매출 부진</span><strong style="color:#4A6357">27</strong></div>
                        <div class="bar-bg" style="height:10px"><div class="bar-fill-red" style="width:27%;background:#84A795"></div></div>
                      </div>
                    </div>
                    """
                )
                render_html(
                    """
                    <div class="card-note card-note-eq">
                      <span>💡 전체 표본(TOP 4)이 아니라 <strong>'실제 쇠퇴가 발생한 표본'</strong>만 따로 집계하면 <strong>'결제 건수 감소'</strong>가 영향 요인 3위로 올라옵니다.</span>
                    </div>
                    """
                )


    # ==============================================================================
    # MODE 2: Instant A vs B Side-by-Side Comparison
    # ==============================================================================
    elif mode == "⚡ 2. 두 상권 1:1 나란히 비교하기":
        render_html('<div style="font-size:21px;font-weight:900;color:#1B3328;margin:0;">⚡ 대표 사례 바로 비교하기 <span style="font-size:15px;font-weight:600;color:#4A6357;">(버튼을 누르면 두 상권을 바로 나란히 보여드립니다)</span></div>')
        p1, p2, p3 = st.columns(3)
        if "cmp_a" not in st.session_state:
            st.session_state.cmp_a = "발산역(마곡)"
            st.session_state.cmp_b = "노량진역(노량진)"
        if p1.button("🔥 매출 버티는 곳 중 위험 1위  \n**발산역(마곡) vs 노량진역**", key="preset_cmp_1", width="stretch"):
            st.session_state.cmp_a, st.session_state.cmp_b = "발산역(마곡)", "노량진역(노량진)"
        if p2.button("🚨 2025Q4 종합 위험 1위 · 동일업종 대안  \n**용산전자상가 vs 서울시청**", key="preset_cmp_2", width="stretch"):
            st.session_state.cmp_a, st.session_state.cmp_b = "용산전자상가(용산역)", "서울시청"
        if p3.button("🏘️ 같은 강서구 골목상권 대표 비교  \n**개화산역 1번 vs 송정역 3번**", key="preset_cmp_3", width="stretch"):
            st.session_state.cmp_a, st.session_state.cmp_b = "개화산역 1번", "송정역 3번"

        # Build rank lookup for eligible districts (1위~20위 위험 태그 표시)
        elig_ranked = sc_elig.sort_values("종합위험확률_%", ascending=False).reset_index(drop=True)
        rank_map = {r["상권_코드_명"]: idx + 1 for idx, r in elig_ranked.iterrows()}
        prob_map = dict(zip(sc["상권_코드_명"], sc["종합위험확률_%"]))
        gu_map = dict(zip(sc["상권_코드_명"], sc["자치구_명"]))
        elig_tier_map = dict(zip(sc_elig["상권_코드_명"], sc_elig["지도_위험등급"]))

        # Order dropdown A & B: unified reliable districts (955) so tier standard is 100% consistent
        top20_names = elig_ranked["상권_코드_명"].head(20).tolist()
        rest_names = sorted([n for n in sc_elig["상권_코드_명"].dropna().unique().tolist() if n not in top20_names])
        trds_a_ordered = top20_names + rest_names
        trds_b_ordered = sorted(sc_elig["상권_코드_명"].dropna().unique().tolist())

        def fmt_trd(name: str) -> str:
            rk = rank_map.get(name)
            pr = prob_map.get(name, 0.0)
            gu = gu_map.get(name, "")
            if rk is not None and rk <= 20:
                return f"🚨 [위험 {rk}위] {name} ({gu} · 위험 지수 {pr:.1f}점)"
            return f"{name} ({gu} · 위험 지수 {pr:.1f}점)"

        sel_col1, sel_col2 = st.columns(2)
        idx_a = trds_a_ordered.index(st.session_state.cmp_a) if st.session_state.cmp_a in trds_a_ordered else 0
        idx_b = trds_b_ordered.index(st.session_state.cmp_b) if st.session_state.cmp_b in trds_b_ordered else 1
        trd_a = sel_col1.selectbox("🔴 비교 상권 A (위험 1~20위가 맨 위에 표시)", trds_a_ordered, index=idx_a, format_func=fmt_trd)
        trd_b = sel_col2.selectbox("🟢 비교 상권 B (비교할 안전·대안 상권)", trds_b_ordered, index=idx_b, format_func=fmt_trd)
        st.session_state.cmp_a, st.session_state.cmp_b = trd_a, trd_b

        row_a = sc_elig[sc_elig["상권_코드_명"] == trd_a].iloc[0]
        row_b = sc_elig[sc_elig["상권_코드_명"] == trd_b].iloc[0]
        sub_a = ind[ind["상권_코드"] == row_a["상권_코드"]].sort_values("위험확률_%", ascending=False)
        sub_b = ind[ind["상권_코드"] == row_b["상권_코드"]].sort_values("위험확률_%", ascending=False)

        culprit_a = f"{sub_a.iloc[0]['서비스_업종_코드_명']} ({sub_a.iloc[0]['위험확률_%']:.1f}점)" if len(sub_a) else "-"
        reason_a = format_culprit_signal(sub_a.iloc[0]) if len(sub_a) else "-"
        culprit_b = f"{sub_b.iloc[0]['서비스_업종_코드_명']} ({sub_b.iloc[0]['위험확률_%']:.1f}점)" if len(sub_b) else "-"
        reason_b = format_culprit_signal(sub_b.iloc[0]) if len(sub_b) else "-"

        diff_p = row_a["종합위험확률_%"] - row_b["종합위험확률_%"]
        diff_txt = f"A가 B보다 위험 지수 {abs(diff_p):.1f}점 높음" if diff_p >= 0 else f"B가 A보다 위험 지수 {abs(diff_p):.1f}점 높음"
        render_html(
            f"""
            <div class="mob-stack" style="background:linear-gradient(90deg, #FEF2F2 0%, #FFFFFF 35%, #FFFFFF 65%, #ECFDF5 100%);border:1px solid #D4E2DA;border-radius:14px;padding:18px 24px;margin:0;display:grid;grid-template-columns:1fr auto 1fr;align-items:center;gap:16px;">
              <div style="font-size:23px;font-weight:900;color:#DC2626;">🔴 {trd_a} <span style="font-size:25px;">{row_a['종합위험확률_%']:.1f}점</span></div>
              <div style="text-align:center;">
                <div style="display:inline-block;background:#2E5A44;color:#FFFFFF;font-size:22px;font-weight:900;padding:4px 22px;border-radius:999px;letter-spacing:1.5px;">VS</div>
                <div style="font-size:14.8px;font-weight:800;color:#334155;margin-top:5px;">{diff_txt}</div>
              </div>
              <div style="font-size:23px;font-weight:900;color:#059669;text-align:right;">🟢 {trd_b} <span style="font-size:25px;">{row_b['종합위험확률_%']:.1f}점</span></div>
            </div>
            """
        )

        def svg_big_donut(pct: float, color: str, subtitle: str = "위험 지수", size: int = 186) -> str:
            val = float(np.clip(pct, 0, 100))
            r = 72
            c = 2 * np.pi * r
            dash = c * (val / 100.0)
            return (
                f'<div style="height:232px;display:flex;align-items:center;justify-content:center;">'
                f'<svg width="{size}" height="{size}" viewBox="0 0 180 180" style="display:block;">'
                f'<circle cx="90" cy="90" r="{r}" fill="none" stroke="#E6EEE9" stroke-width="16"/>'
                f'<circle cx="90" cy="90" r="{r}" fill="none" stroke="{color}" stroke-width="16" '
                f'stroke-dasharray="{dash:.1f} {c:.1f}" stroke-linecap="round" transform="rotate(-90 90 90)"/>'
                f'<text x="90" y="88" text-anchor="middle" font-size="29" font-weight="900" fill="{color}">{val:.1f}점</text>'
                f'<text x="90" y="112" text-anchor="middle" font-size="13.5" font-weight="700" fill="#64748B">{subtitle}</text>'
                f'</svg></div>'
            )

        c_a, c_b = st.columns(2)
        with c_a:
            with st.container(border=True, key="card_cmp_a"):
                ta = str(row_a["지도_위험등급"])
                rk_a_tag = f" · 위험 {rank_map[trd_a]}위" if trd_a in rank_map and rank_map[trd_a] <= 20 else ""
                _ring_a = svg_ring(row_a["종합위험확률_%"], "#DC2626", f"{row_a['종합위험확률_%']:.1f}", size=52)
                st.markdown(
                    f'<div class="sec-head" style="font-size:18px;">'
                    f'<span style="line-height:1.35;">🔴 A. {trd_a} ({row_a["자치구_명"]} · {row_a["상권_구분_코드_명"]}{rk_a_tag}) <span class="pill p-{ta}" style="font-size:13px;">{ta}</span></span>'
                    f'<span class="mob-mini-ring">{_ring_a}</span>'
                    f'</div>',
                    unsafe_allow_html=True,
                )
                x1, x2 = st.columns([1.65, 1])
                with x1:
                    render_html(
                        f"""<div style="height:232px;display:flex;align-items:center;">
                        <table class="mini-tbl">
                          <tr><td class="k">업종 평균 대비 매출</td><td class="v">{row_a['가중_초과점포당매출_yoy']:+.1f}%p</td></tr>
                          <tr><td class="k">업종 평균 대비 폐업률</td><td class="v">{row_a['가중_초과실효폐업률']:+.2f}%p</td></tr>
                          <tr><td class="k">전체 점포 수 / 주변 집값</td><td class="v">{int(row_a['전체점포수']):,}개 / {row_a['아파트시가_억']:.1f}억</td></tr>
                          <tr><td class="k">가장 위험한 업종</td><td class="v" style="color:#DC2626">{culprit_a}</td></tr>
                          <tr><td class="k">주요 판단 근거</td><td class="v" style="font-size:13.6px">{reason_a}</td></tr>
                        </table></div>"""
                    )
                with x2:
                    render_html(svg_big_donut(row_a["종합위험확률_%"], "#DC2626", "위험 지수", size=186))

        with c_b:
            with st.container(border=True, key="card_cmp_b"):
                tb = str(row_b["지도_위험등급"])
                rk_b_tag = f" · 위험 {rank_map[trd_b]}위" if trd_b in rank_map and rank_map[trd_b] <= 20 else ""
                _ring_b = svg_ring(row_b["종합위험확률_%"], "#059669", f"{row_b['종합위험확률_%']:.1f}", size=52)
                st.markdown(
                    f'<div class="sec-head" style="font-size:18px;">'
                    f'<span style="line-height:1.35;">🟢 B. {trd_b} ({row_b["자치구_명"]} · {row_b["상권_구분_코드_명"]}{rk_b_tag}) <span class="pill p-{tb}" style="font-size:13px;">{tb}</span></span>'
                    f'<span class="mob-mini-ring">{_ring_b}</span>'
                    f'</div>',
                    unsafe_allow_html=True,
                )
                x1, x2 = st.columns([1.65, 1])
                with x1:
                    render_html(
                        f"""<div style="height:232px;display:flex;align-items:center;">
                        <table class="mini-tbl">
                          <tr><td class="k">업종 평균 대비 매출</td><td class="v">{row_b['가중_초과점포당매출_yoy']:+.1f}%p</td></tr>
                          <tr><td class="k">업종 평균 대비 폐업률</td><td class="v">{row_b['가중_초과실효폐업률']:+.2f}%p</td></tr>
                          <tr><td class="k">전체 점포 수 / 주변 집값</td><td class="v">{int(row_b['전체점포수']):,}개 / {row_b['아파트시가_억']:.1f}억</td></tr>
                          <tr><td class="k">가장 위험한 업종</td><td class="v" style="color:#059669">{culprit_b}</td></tr>
                          <tr><td class="k">주요 판단 근거</td><td class="v" style="font-size:13.6px">{reason_b}</td></tr>
                        </table></div>"""
                    )
                with x2:
                    render_html(svg_big_donut(row_b["종합위험확률_%"], "#059669", "위험 지수", size=186))

        # Overlaid 5-Year Trajectory Comparison
        ha = hist[hist["상권_코드"] == row_a["상권_코드"]].groupby(["기준_년분기_코드", "분기라벨"], as_index=False).agg(매출=("점포당매출_만원", "median"), 폐업률=("실효폐업률", "mean"))
        ha["상권"] = f"A. {trd_a}"
        hb = hist[hist["상권_코드"] == row_b["상권_코드"]].groupby(["기준_년분기_코드", "분기라벨"], as_index=False).agg(매출=("점포당매출_만원", "median"), 폐업률=("실효폐업률", "mean"))
        hb["상권"] = f"B. {trd_b}"
        hab = pd.concat([ha, hb], ignore_index=True).sort_values("기준_년분기_코드")
        q_ord_ab = (
            hab[["기준_년분기_코드", "분기라벨"]]
            .drop_duplicates()
            .sort_values("기준_년분기_코드")["분기라벨"]
            .tolist()
        )
        q_ticks_ab = [q for q in q_ord_ab if q.endswith("1분기")]
        if q_ord_ab and q_ord_ab[-1] not in q_ticks_ab:
            q_ticks_ab.append(q_ord_ab[-1])
        col_scale_ab = alt.Scale(domain=[f"A. {trd_a}", f"B. {trd_b}"], range=["#DC2626", "#059669"])

        ov1, ov2 = st.columns(2)
        with ov1:
            with st.container(border=True, key="card_trend_sales"):
                st.markdown('<div class="sec-head" style="font-size:17.5px;">📈 최근 5년 가게 1곳당 매출 비교 (만원) <span class="sec-tag" style="font-size:13px;">두 상권 겹쳐보기</span></div>', unsafe_allow_html=True)
                ch_s = (
                    alt.Chart(hab).mark_line(point=True, strokeWidth=2.8).encode(
                        x=alt.X("분기라벨:N", sort=q_ord_ab, title=None, axis=alt.Axis(values=q_ticks_ab, labelAngle=0, labelFontSize=12)),
                        y=alt.Y("매출:Q", title="가게 1곳당 분기 매출 (만원)", axis=alt.Axis(labelFontSize=12, titleFontSize=13)),
                        color=alt.Color("상권:N", scale=col_scale_ab, legend=alt.Legend(orient="top", title=None, labelFontSize=13.5)),
                        tooltip=[alt.Tooltip("분기라벨:N", title="시기"), "상권", alt.Tooltip("매출:Q", format=",.0f", title="매출(만원)")],
                    ).properties(height=274, autosize=alt.AutoSizeParams(type="fit", contains="padding"))
                )
                st.altair_chart(ch_s, width="stretch")
        with ov2:
            with st.container(border=True, key="card_trend_close"):
                st.markdown('<div class="sec-head" style="font-size:17.5px;">📉 최근 5년 폐업률 비교 (%) <span class="sec-tag" style="font-size:13px;">낮을수록 안전</span></div>', unsafe_allow_html=True)
                ch_c = (
                    alt.Chart(hab).mark_line(point=True, strokeWidth=2.8).encode(
                        x=alt.X("분기라벨:N", sort=q_ord_ab, title=None, axis=alt.Axis(values=q_ticks_ab, labelAngle=0, labelFontSize=12)),
                        y=alt.Y("폐업률:Q", title="분기별 폐업률 (%)", axis=alt.Axis(labelFontSize=12, titleFontSize=13)),
                        color=alt.Color("상권:N", scale=col_scale_ab, legend=alt.Legend(orient="top", title=None, labelFontSize=13.5)),
                        tooltip=[alt.Tooltip("분기라벨:N", title="시기"), "상권", alt.Tooltip("폐업률:Q", format=".1f", title="폐업률(%)")],
                    ).properties(height=274, autosize=alt.AutoSizeParams(type="fit", contains="padding"))
                )
                st.altair_chart(ch_c, width="stretch")

        def render_ind_table(df_sub: pd.DataFrame) -> str:
            rows = []
            for _, rr in df_sub.head(8).iterrows():
                tier = str(rr["위험등급"])
                prob = float(rr["위험확률_%"])
                sales = float(rr["초과_점포당매출_yoy"]) if pd.notna(rr["초과_점포당매출_yoy"]) else 0.0
                c3 = int(rr["폐업초과_3분기누적"]) if pd.notna(rr["폐업초과_3분기누적"]) else 0
                s_col = "#DC2626" if sales < 0 else "#059669"
                rows.append(
                    f"<tr>"
                    f"<td title='{rr['서비스_업종_코드_명']}' style='font-weight:800;'>{rr['서비스_업종_코드_명']}</td>"
                    f"<td class='ctr'><span class='pill p-{tier}' style='font-size:12px;padding:2px 8px;'>{tier}</span></td>"
                    f"<td class='num' style='font-weight:800;'>{prob:.1f}점</td>"
                    f"<td class='num' style='color:{s_col};font-weight:700;'>{sales:+.1f}%p</td>"
                    f"<td class='num'>{c3}분기</td>"
                    f"</tr>"
                )
            return (
                "<div class='mob-scroll-hint'>← 좌우로 밀어 전체 열 보기 →</div>"
                "<div class='tbl-scroll' style='border:1px solid #E3ECE7;border-radius:10px;'>"
                "<table class='ind-tbl'>"
                "<colgroup>"
                "<col style='width:34%;'><col style='width:14%;'><col style='width:17%;'><col style='width:20%;'><col style='width:15%;'>"
                "</colgroup>"
                "<thead><tr>"
                "<th>업종</th><th class='ctr'>등급</th><th class='num'>위험 지수</th><th class='num'>업종 대비 매출</th><th class='num'>누적 폐업</th>"
                "</tr></thead>"
                f"<tbody>{''.join(rows)}</tbody>"
                "</table></div>"
            )

        sub_b_safe = sub_b.sort_values("위험확률_%", ascending=True)
        n_a = min(8, len(sub_a))
        n_b = min(8, len(sub_b_safe))

        ic1, ic2 = st.columns(2)
        with ic1:
            with st.container(border=True, key="card_ind_a"):
                st.markdown(f'<div class="sec-head" style="font-size:17.5px;">🔴 {trd_a} 안에서 가장 위험한 업종 TOP {n_a}</div>', unsafe_allow_html=True)
                render_html(render_ind_table(sub_a))
        with ic2:
            with st.container(border=True, key="card_ind_b"):
                st.markdown(f'<div class="sec-head" style="font-size:17.5px;">🟢 {trd_b} 안에서 가장 안정적인 업종 TOP {n_b}</div>', unsafe_allow_html=True)
                render_html(render_ind_table(sub_b_safe))


    # ==============================================================================
    # MODE 3: Executive Summary Hero + 4 Editorial Accordions
    # ==============================================================================
    else:
        if "t3_expand_all" not in st.session_state:
            st.session_state.t3_expand_all = False

        def _toggle_t3_all() -> None:
            st.session_state.t3_expand_all = not st.session_state.t3_expand_all
            if st.session_state.t3_expand_all:
                st.session_state["_t3_scroll_to_01"] = True

        exp_all = bool(st.session_state.t3_expand_all)

        # Top Fixed Executive Hero Banner (replaces STEP 1 accordion + floating toolbar)
        with st.container(border=True, key="card_t3_hero"):
            h_l, h_r = st.columns([3.4, 1.0], vertical_alignment="center")
            with h_l:
                render_html(
                    """
                    <div style="word-break:keep-all;">
                      <div style="font-size:12.5px;font-weight:800;color:#2E5A44;letter-spacing:0.4px;margin-bottom:6px;">최종 테스트(2024Q4~2025Q2) 42,155건 1회 검증 결론</div>
                      <div style="font-size:21px;font-weight:900;color:#1B3328;line-height:1.38;">
                        '위험' 등급은 '안정'보다 6개월 내 실제 쇠퇴 비율이 <span style="color:#DC2626">28.5배</span> 높았습니다.
                      </div>
                    </div>
                    """
                )
            with h_r:
                st.button(
                    "📁 4단계 모두 접기" if exp_all else "📂 4단계 전체 펼치기",
                    key="t3_toggle_all_btn",
                    type="secondary",
                    width="stretch",
                    on_click=_toggle_t3_all,
                )
            render_html(
                """
                <div class="mob-stack" style="display:grid;grid-template-columns:repeat(3, 1fr);gap:20px;margin-top:12px;padding-top:14px;border-top:1px solid #E8F0EC;word-break:keep-all;">
                  <div>
                    <div style="font-size:12.5px;font-weight:700;color:#5B7468;">위험 vs 안정 실제 쇠퇴 배수</div>
                    <div style="font-size:24px;font-weight:900;color:#DC2626;margin:2px 0;">28.5배</div>
                    <div style="font-size:13px;color:#4A6357;">위험 29.0% vs 안정 1.0%</div>
                  </div>
                  <div class="t3-kpi-div" style="border-left:1px solid #E8F0EC;padding-left:20px;">
                    <div style="font-size:12.5px;font-weight:700;color:#5B7468;">당시 매출 유지 구간만 채점</div>
                    <div style="font-size:24px;font-weight:900;color:#1B3328;margin:2px 0;">31.4배</div>
                    <div style="font-size:13px;color:#4A6357;">매출이 버티던 28,261건 분리 검증</div>
                  </div>
                  <div class="t3-kpi-div" style="border-left:1px solid #E8F0EC;padding-left:20px;">
                    <div style="font-size:12.5px;font-weight:700;color:#5B7468;">상위 20% 경보 사전 포착률</div>
                    <div style="font-size:24px;font-weight:900;color:#2E5A44;margin:2px 0;">68.9%</div>
                    <div style="font-size:13px;color:#4A6357;">점검 효율 3.4배 · PR-AUC 0.213 (기준선 대비 5.6배)</div>
                  </div>
                </div>
                """
            )

        with st.container(key=f"t3_acc_wrap_{int(exp_all)}"):
            st.markdown('<div id="t3-step-01-anchor" style="height:0;margin:0;padding:0;scroll-margin-top:76px;"></div>', unsafe_allow_html=True)
            # 01: 실제 성적표
            with st.expander("📊 01 · 실제 성적표: 안정 1.0% vs 위험 29.0%", expanded=exp_all):
                v1, v2 = st.columns([1.05, 1.05], gap="large")
                with v1:
                    st.markdown(
                        '<div class="sec-head" style="font-size:16.5px;margin-bottom:10px !important;">최종 테스트(24Q4~25Q2) 등급별 실제 쇠퇴율 <span class="sec-tag" style="font-size:12px;">안정 1.0% → 위험 29.0%</span></div>',
                        unsafe_allow_html=True,
                    )
                    cal_df = pd.DataFrame(summary["scorecard_calibration"])
                    cal_long = cal_df[["위험등급", "실제쇠퇴율_pct", "신규쇠퇴율_pct"]].rename(
                        columns={"실제쇠퇴율_pct": "최종 테스트 전체 (28.5배)", "신규쇠퇴율_pct": "매출 유지 구간 (31.4배)"}
                    ).melt("위험등급", var_name="구간", value_name="쇠퇴율")
                    base_c = alt.Chart(cal_long).encode(
                        x=alt.X("위험등급:N", sort=["안정", "주의", "경계", "위험"], title=None, axis=alt.Axis(labelAngle=0, labelFontSize=13.5, labelFontWeight="bold")),
                        y=alt.Y("쇠퇴율:Q", title="1~2분기 뒤 실제 쇠퇴율 (%)", scale=alt.Scale(domain=[0, 35]), axis=alt.Axis(labelFontSize=12.5, titleFontSize=13)),
                        xOffset="구간:N",
                    )
                    cal_tooltip = ["위험등급", "구간", alt.Tooltip("쇠퇴율:Q", format=".2f", title="실제 쇠퇴율(%)")]
                    bars_c = base_c.mark_bar(cornerRadiusTopLeft=5, cornerRadiusTopRight=5).encode(
                        color=alt.Color(
                            "구간:N",
                            scale=alt.Scale(domain=["최종 테스트 전체 (28.5배)", "매출 유지 구간 (31.4배)"], range=["#2E5A44", "#DC2626"]),
                            legend=alt.Legend(orient="top", title=None, labelFontSize=13),
                        ),
                        tooltip=cal_tooltip,
                    )
                    txt_c = base_c.mark_text(dy=-8, fontSize=12.5, fontWeight="bold", color="#1B3328").encode(
                        text=alt.Text("쇠퇴율:Q", format=".1f"),
                        tooltip=cal_tooltip,
                    )
                    st.altair_chart(
                        (bars_c + txt_c).properties(height=280, autosize=alt.AutoSizeParams(type="fit", contains="padding")),
                        width="stretch",
                    )
                    render_html(
                        """
                        <div style="border-left:3px solid #2E5A44;padding:3px 0 3px 12px;margin-top:4px;font-size:13.8px;color:#2B4538;line-height:1.58;word-break:keep-all;">
                          등급이 올라갈수록 실제 쇠퇴율이 계단식으로 급증했습니다. <strong>매출이 유지되던 곳만 봐도 31.4배</strong> 차이입니다.
                        </div>
                        """
                    )

                with v2:
                    st.markdown(
                        '<div class="sec-head" style="font-size:16.5px;margin-bottom:10px !important;">지표 선별에 따른 정확도 개선 <span class="sec-tag" style="font-size:12px;">검증 24Q1~Q2 기준</span></div>',
                        unsafe_allow_html=True,
                    )
                    render_html(
                        """
                        <div style="display:flex;flex-direction:column;gap:14px;padding-top:4px;">
                          <div style="font-size:12.8px;color:#5B7468;line-height:1.45;word-break:keep-all;">
                            ※ 상위 20% 경보 포착률 · 위험 선별 정확도(테스트 0.213, 무작위 대비 5.6배)
                          </div>
                          <div style="padding:8px 0;border-bottom:1px solid #EEF3F0;">
                            <div style="display:flex;justify-content:space-between;align-items:baseline;gap:8px;font-size:14.2px;">
                              <span><strong>1단계</strong> · 핵심 선행 지표 6개</span>
                              <span style="color:#64748B;font-weight:700;white-space:nowrap;">62.8% · 0.199</span>
                            </div>
                            <div class="bar-bg" style="height:8px;margin-top:8px;"><div class="bar-fill-red" style="width:62.8%;background:#94A3B8"></div></div>
                          </div>
                          <div style="padding:8px 0;border-bottom:1px solid #EEF3F0;">
                            <div style="display:flex;justify-content:space-between;align-items:baseline;gap:8px;font-size:14.2px;">
                              <span><strong>2단계</strong> · 후보 확장 후 무관 변수 제외 (21개)</span>
                              <span style="color:#334155;font-weight:700;white-space:nowrap;">66.4% · 0.195</span>
                            </div>
                            <div class="bar-bg" style="height:8px;margin-top:8px;"><div class="bar-fill-red" style="width:66.4%;background:#5B7B69"></div></div>
                          </div>
                          <div style="padding:11px 14px;background:#F2F7F4;border-left:4px solid #2E5A44;border-radius:0 8px 8px 0;">
                            <div style="display:flex;justify-content:space-between;align-items:baseline;gap:8px;font-size:14.2px;">
                              <span style="color:#1B3328;"><strong>3단계 · 누적 폐업·결제 건수·타 업종 동반 하락 추가 (31개)</strong></span>
                              <span style="color:#2E5A44;font-weight:900;white-space:nowrap;">66.4% · 0.201 (테스트 0.213)</span>
                            </div>
                            <div class="bar-bg" style="height:8px;margin-top:8px;"><div class="bar-fill-green" style="width:66.4%"></div></div>
                          </div>
                          <div style="border-left:3px solid #2E5A44;padding:3px 0 3px 12px;margin-top:4px;font-size:13.8px;color:#2B4538;line-height:1.58;word-break:keep-all;">
                            유동인구 총수보다 <strong>1명당 매출(소비 전환)</strong>이, 객단가보다 <strong>점포당 결제 건수·3분기 누적 폐업</strong>이 핵심 신호였습니다.
                          </div>
                        </div>
                        """
                    )

            # 02: 핵심 발견
            with st.expander("💡 02 · 핵심 발견: 발달상권 3.3배 · 6개월 전 대응 시점", expanded=exp_all):
                i1, i2 = st.columns([1.05, 1.0], gap="large")
                with i1:
                    st.markdown(
                        '<div class="sec-head" style="font-size:16.5px;margin-bottom:14px !important;">발달상권의 위험 비율이 가장 높았다 <span class="sec-tag" style="font-size:12px;">전통시장의 3.3배</span></div>',
                        unsafe_allow_html=True,
                    )
                    render_html(
                        """
                        <div style="display:flex;flex-direction:column;gap:16px;padding-top:2px;">
                          <div>
                            <div style="display:flex;justify-content:space-between;font-size:15px;margin-bottom:6px;"><span><strong>발달상권</strong> <span style="color:#5B7468;font-size:13px;">(233곳)</span></span><strong style="color:#DC2626">위험 7.3% (1위)</strong></div>
                            <div class="bar-bg" style="height:11px;"><div class="bar-fill-red" style="width:100%;background:#DC2626"></div></div>
                          </div>
                          <div>
                            <div style="display:flex;justify-content:space-between;font-size:15px;margin-bottom:6px;"><span><strong>골목상권</strong> <span style="color:#5B7468;font-size:13px;">(534곳)</span></span><strong style="color:#EA580C">위험 5.1%</strong></div>
                            <div class="bar-bg" style="height:11px;"><div class="bar-fill-red" style="width:70%;background:#F97316"></div></div>
                          </div>
                          <div>
                            <div style="display:flex;justify-content:space-between;font-size:15px;margin-bottom:6px;"><span><strong>전통시장</strong> <span style="color:#5B7468;font-size:13px;">(182곳)</span></span><strong style="color:#059669">위험 2.2% (최저)</strong></div>
                            <div class="bar-bg" style="height:11px;"><div class="bar-fill-green" style="width:30%;background:#059669"></div></div>
                          </div>
                          <div style="border-left:3px solid #2E5A44;padding:3px 0 3px 12px;margin-top:4px;font-size:13.8px;color:#2B4538;line-height:1.58;word-break:keep-all;">
                            <strong>발달상권</strong>이 평균 위험 지수(<strong>34.4점</strong>)·위험 비율(<strong>7.3%</strong>) 모두 가장 높고, <strong>전통시장</strong>이 가장 낮았습니다(<strong>24.0점 · 2.2%</strong>). <span style="font-size:12.5px;color:#5B7468;">(관광특구 6곳·위험 0.0% 제외)</span>
                          </div>
                        </div>
                        """
                    )
                with i2:
                    st.markdown(
                        '<div class="sec-head" style="font-size:16.5px;margin-bottom:14px !important;">모델 구조(3분기 누적·1~2분기 선행) 기준 대응 예시 <span class="sec-tag" style="font-size:12px;">6개월 전 대응 시점</span></div>',
                        unsafe_allow_html=True,
                    )
                    render_html(
                        """
                        <div style="display:flex;flex-direction:column;gap:9px;border-left:2px solid #D4E2DA;padding-left:18px;margin-left:4px;">
                          <div style="padding:3px 0;">
                            <div style="font-size:14.5px;color:#1B3328;"><strong style="color:#4A6357;margin-right:10px;">D-9개월</strong>초과 폐업 첫 발생 <span style="font-size:13px;color:#5B7468;">(외형 매출은 정상)</span></div>
                          </div>
                          <div style="background:#ECFDF5;border-left:4px solid #16A34A;border-radius:0 8px 8px 0;padding:10px 14px;margin-left:-18px;padding-left:16px;">
                            <div style="font-size:14.8px;color:#14532D;"><strong style="color:#15803D;margin-right:10px;">D-6개월</strong><strong>[대응 시점]</strong> 누적 폐업 + 결제 건수 감소</div>
                            <div style="font-size:13.2px;color:#15803D;font-weight:800;margin-top:2px;">→ 창업 보류 · 대안 이동 / 선제 지원</div>
                          </div>
                          <div style="padding:3px 0;">
                            <div style="font-size:14.5px;color:#1B3328;"><strong style="color:#C2410C;margin-right:10px;">D-3개월</strong><strong>'경계·위험' 조기 경보 발령</strong> <span style="font-size:13px;color:#9A3412;">(매출 유지 막바지)</span></div>
                          </div>
                          <div style="padding:3px 0;">
                            <div style="font-size:14.5px;color:#1B3328;"><strong style="color:#DC2626;margin-right:10px;">D-Day</strong>점포당 매출 <strong>-15%p 급락 + 연쇄 폐업</strong></div>
                          </div>
                        </div>
                        """
                    )

                render_html(
                    """
                    <div class="mob-stack" style="display:grid;grid-template-columns:1fr 1fr;gap:14px;margin-top:20px;">
                      <div style="background:#F7FAF8;border:1px solid #E2EAE5;border-radius:10px;padding:14px 16px;font-size:13.4px;color:#2B4538;line-height:1.6;word-break:keep-all;">
                        <div style="display:flex;align-items:center;gap:8px;margin-bottom:5px;">
                          <span style="background:#FEE2E2;color:#B91C1C;font-size:11px;font-weight:800;padding:2px 8px;border-radius:999px;">추가 반전</span>
                          <strong style="font-size:14.2px;color:#1B3328;">프랜차이즈 유입의 함정(H3)</strong>
                        </div>
                        비중 변화가 없는 곳(<strong>3.3%</strong>)보다 이탈(<strong style="color:#DC2626;">8.9%·7.3%</strong>)뿐 아니라 유입 확대(<strong style="color:#DC2626;">7.4%·6.9%</strong>)에서도 쇠퇴율이 2배 이상 높았습니다. 대형 브랜드 입점은 안전이 아니라 경쟁 과열 신호일 수 있습니다.
                      </div>
                      <div style="background:#F7FAF8;border:1px solid #E2EAE5;border-radius:10px;padding:14px 16px;font-size:13.4px;color:#2B4538;line-height:1.6;word-break:keep-all;">
                        <div style="display:flex;align-items:center;gap:8px;margin-bottom:5px;">
                          <span style="background:#EAF2EE;color:#2E5A44;font-size:11px;font-weight:800;padding:2px 8px;border-radius:999px;">평균의 함정</span>
                          <strong style="font-size:14.2px;color:#1B3328;">마포구 사례</strong>
                        </div>
                        위험 상권 비율 1위 마포구(<strong style="color:#DC2626;">13.3%</strong>, 6/45곳) 안에도 안정 상권이 <strong style="color:#2E5A44;">46.7%(21곳)</strong> 있습니다. 자치구 평균만 보고 구 전체를 피하기보다 옆 블록의 안정 상권으로 이동해야 합니다.
                      </div>
                    </div>
                    <div style="margin-top:20px;padding-top:16px;border-top:1px solid #E8F0EC;">
                      <div class="sec-head" style="font-size:16px;border-bottom:none;padding-bottom:0;margin-bottom:12px !important;height:auto;">
                        <span>위험 TOP 5 사례별 특징과 대응 방향</span>
                        <span class="sec-tag" style="font-size:12px;">2025Q4 기준 (실제 결과 미확인)</span>
                      </div>
                      <div class="mob-stack" style="display:grid;grid-template-columns:repeat(2, 1fr);gap:12px 14px;">
                        <div style="background:#FFFFFF;border:1px solid #E2EAE5;border-radius:10px;padding:13px 16px;">
                          <div style="font-size:13.8px;font-weight:900;color:#1B3328;margin-bottom:4px;"><span style="color:#DC2626;margin-right:6px;">01</span>외형 유지·과밀형</div>
                          <div style="font-size:13.2px;color:#3E574B;line-height:1.55;word-break:keep-all;"><strong style="color:#1B3328;">발산역(마곡)</strong> · 매출 +0.9%p · 양식 폐업 누적 → <strong style="color:#2E5A44;">노량진역 검토</strong></div>
                        </div>
                        <div style="background:#FFFFFF;border:1px solid #E2EAE5;border-radius:10px;padding:13px 16px;">
                          <div style="font-size:13.8px;font-weight:900;color:#1B3328;margin-bottom:4px;"><span style="color:#DC2626;margin-right:6px;">02</span>전자·통신 쇠퇴형</div>
                          <div style="font-size:13.2px;color:#3E574B;line-height:1.55;word-break:keep-all;"><strong style="color:#1B3328;">용산전자상가</strong> · 71.4점(1위) · 핸드폰 -44.4%p → <strong style="color:#2E5A44;">업종 전환</strong></div>
                        </div>
                        <div style="background:#FFFFFF;border:1px solid #E2EAE5;border-radius:10px;padding:13px 16px;">
                          <div style="font-size:13.8px;font-weight:900;color:#1B3328;margin-bottom:4px;"><span style="color:#2E5A44;margin-right:6px;">03</span>생활밀착 누적형</div>
                          <div style="font-size:13.2px;color:#3E574B;line-height:1.55;word-break:keep-all;"><strong style="color:#1B3328;">개화산역·길음역</strong> · 호프·학원 폐업 누적 → <strong style="color:#2E5A44;">근접 대안 답사</strong></div>
                        </div>
                        <div style="background:#FFFFFF;border:1px solid #E2EAE5;border-radius:10px;padding:13px 16px;">
                          <div style="font-size:13.8px;font-weight:900;color:#1B3328;margin-bottom:4px;"><span style="color:#2E5A44;margin-right:6px;">04</span>전통시장 활력 저하형</div>
                          <div style="font-size:13.2px;color:#3E574B;line-height:1.55;word-break:keep-all;"><strong style="color:#1B3328;">유진상가</strong> · 청과상(70.9점) · 결제 -15.6%p → <strong style="color:#2E5A44;">인왕시장 비교</strong></div>
                        </div>
                      </div>
                    </div>
                    """
                )

            # 03: 실전 활용 가이드
            with st.expander("🏪 03 · 실전 활용 가이드: 예비 소자본 창업자 계약 전 점검 3단계", expanded=exp_all):
                act_main, act_ext = st.columns([1.65, 1.0], gap="large")
                with act_main:
                    st.markdown(
                        '<div class="sec-head" style="font-size:16.5px;color:#143827;margin-bottom:14px !important;">[1순위 · 메인] 예비 소자본 창업자 계약 전 점검 3단계 <span class="sec-tag" style="background:#2E5A44;color:#FFFFFF;font-size:12px;">경계+위험 16.7% 회피 시 쇠퇴 64.1% 차단</span></div>',
                        unsafe_allow_html=True,
                    )
                    render_html(
                        """
                        <div style="display:flex;flex-direction:column;gap:11px;">
                          <div style="background:#FEF2F2;border-left:4px solid #DC2626;border-radius:0 9px 9px 0;padding:12px 16px;font-size:14.5px;line-height:1.55;word-break:keep-all;">
                            <div style="margin-bottom:2px;"><strong style="color:#B91C1C;font-size:15.5px;">① 경계·위험 상권과 가장 위험한 업종 피하기</strong></div>
                            <div>1번 탭 '경계·위험' 상권과 가장 위험한 업종은 외형 매출이 유지돼도 <strong>창업 보류</strong>하세요. 경계+위험(<strong>16.7%</strong>)만 피해도 실제 쇠퇴의 <strong>64.1%</strong>를 차단할 수 있습니다.</div>
                          </div>
                          <div style="background:#ECFDF5;border-left:4px solid #059669;border-radius:0 9px 9px 0;padding:12px 16px;font-size:14.5px;line-height:1.55;word-break:keep-all;">
                            <div style="margin-bottom:2px;"><strong style="color:#047857;font-size:15.5px;">② 같은 예산의 '안정' 대안 상권 검토</strong> <span style="font-size:13px;color:#047857;font-weight:700;">(위험 29.0% vs 안정 1.0% · 28.5배 차이)</span></div>
                            <div>2번 탭에서 비슷한 규모와 아파트 시가의 <strong>'안정' 대안 상권</strong>부터 답사하세요. 최종 테스트(24Q4~25Q2) 기준 안정 등급의 99.0%가 쇠퇴 없이 유지되었습니다.</div>
                          </div>
                          <div style="background:#F2F7F4;border-left:4px solid #2E5A44;border-radius:0 9px 9px 0;padding:12px 16px;font-size:14.5px;line-height:1.55;word-break:keep-all;">
                            <div style="margin-bottom:2px;"><strong style="color:#1B4332;font-size:15.5px;">③ 계약 전 현장 3대 체크리스트</strong></div>
                            <div>공공데이터에 없는 <strong>① 실제 임대료·권리금 ② 배달·현금 매출 비중 ③ 반경 500m 돌발 변수(재개발·대형 집객 시설)</strong>는 반드시 현장 발품으로 확인하세요.</div>
                          </div>
                        </div>
                        """
                    )
                with act_ext:
                    st.markdown(
                        '<div class="sec-head" style="font-size:16.5px;color:#52655B;margin-bottom:14px !important;">[2~3순위 · 확장] 지자체 · 프랜차이즈 <span class="sec-tag" style="background:#F1F5F3;color:#52655B;font-size:12px;">예산 효율 3.4~5.1배</span></div>',
                        unsafe_allow_html=True,
                    )
                    render_html(
                        """
                        <div class="t3-ext-div" style="display:flex;flex-direction:column;gap:16px;border-left:1px solid #E8F0EC;padding-left:20px;padding-top:4px;">
                          <div style="padding-bottom:14px;border-bottom:1px solid #EEF3F0;font-size:14px;color:#3E5248;line-height:1.65;word-break:keep-all;">
                            <div style="margin-bottom:6px;"><strong style="color:#2D3F36;font-size:15.2px;">2순위 · 지자체·소상공인 지원기관</strong></div>
                            <div>• <strong>1단계 긴급(상위 10%)</strong>: 실제 쇠퇴 <strong>51.2%</strong> 포착 <strong style="color:#B45309;">(5.1배 효율)</strong></div>
                            <div>• <strong>2단계 확대(상위 20%)</strong>: 실제 쇠퇴 <strong>68.9%</strong> 포착 <strong style="color:#2E5A44;">(3.4배 효율)</strong></div>
                            <div style="font-size:12.8px;color:#52655B;font-weight:700;padding-left:11px;margin-top:2px;">적중률 3.8% → 13.1% · 지원 vs 미지원 2분기 뒤 폐업률 비교</div>
                          </div>
                          <div style="font-size:14px;color:#3E5248;line-height:1.65;word-break:keep-all;">
                            <div style="margin-bottom:6px;"><strong style="color:#2D3F36;font-size:15.2px;">3순위 · 프랜차이즈 본사·컨설턴트</strong></div>
                            <div>• 출점 심사표에 <strong>3분기 누적 초과 폐업·결제 건수</strong> 추가</div>
                            <div>• '경계' 진입 가맹점은 <strong>D-6개월</strong> 선제 지원</div>
                          </div>
                        </div>
                        """
                    )

            # 04: 데이터 한계와 해석 원칙
            with st.expander("⚠️ 04 · 데이터 한계와 해석 원칙 (5가지)", expanded=exp_all):
                render_html(
                    """
                    <div class="mob-stack" style="display:grid;grid-template-columns:1.35fr 1fr;gap:22px;padding:2px;word-break:keep-all;align-items:start;">
                      <div>
                        <div style="font-size:14.5px;font-weight:900;color:#1B3328;margin-bottom:10px;padding-bottom:8px;border-bottom:1.5px solid #DCE7E1;">해석 시 유의할 5가지 원칙</div>
                        <div style="display:flex;flex-direction:column;gap:10px;">
                          <div style="display:flex;gap:10px;align-items:flex-start;padding-bottom:10px;border-bottom:1px solid #EEF3F0;">
                            <span style="display:inline-flex;align-items:center;justify-content:center;width:22px;height:22px;border-radius:6px;background:#EAF2EE;color:#2E5A44;font-size:11px;font-weight:900;flex-shrink:0;margin-top:1px;">01</span>
                            <div>
                              <div style="font-size:14px;font-weight:800;color:#1B3328;margin-bottom:2px;">상관관계 ≠ 인과관계</div>
                              <div style="font-size:13.2px;line-height:1.55;color:#3E5248;">과거 데이터에서 먼저 나타난 <strong>선행 신호</strong>를 포착할 뿐, 특정 지표가 쇠퇴의 직접 원인이라고 단정하지 않습니다.</div>
                            </div>
                          </div>
                          <div style="display:flex;gap:10px;align-items:flex-start;padding-bottom:10px;border-bottom:1px solid #EEF3F0;">
                            <span style="display:inline-flex;align-items:center;justify-content:center;width:22px;height:22px;border-radius:6px;background:#EAF2EE;color:#2E5A44;font-size:11px;font-weight:900;flex-shrink:0;margin-top:1px;">02</span>
                            <div>
                              <div style="font-size:14px;font-weight:800;color:#1B3328;margin-bottom:2px;">현장 3대 체크 필수</div>
                              <div style="font-size:13.2px;line-height:1.55;color:#3E5248;"><strong>실제 월세 · 권리금 · 배달 앱 매출</strong>과 재개발·금리 변수는 공공데이터에 없으므로 현장 확인이 필수입니다.</div>
                            </div>
                          </div>
                          <div style="display:flex;gap:10px;align-items:flex-start;padding-bottom:10px;border-bottom:1px solid #EEF3F0;">
                            <span style="display:inline-flex;align-items:center;justify-content:center;width:22px;height:22px;border-radius:6px;background:#EAF2EE;color:#2E5A44;font-size:11px;font-weight:900;flex-shrink:0;margin-top:1px;">03</span>
                            <div>
                              <div style="font-size:14px;font-weight:800;color:#1B3328;margin-bottom:2px;">상권·업종 평균 진단</div>
                              <div style="font-size:13.2px;line-height:1.55;color:#3E5248;">해당 상권·업종의 <strong>평균 체력</strong>을 보여주므로, 경쟁력이 뚜렷한 개별 매장은 예외가 될 수 있습니다.</div>
                            </div>
                          </div>
                          <div style="display:flex;gap:10px;align-items:flex-start;padding-bottom:10px;border-bottom:1px solid #EEF3F0;">
                            <span style="display:inline-flex;align-items:center;justify-content:center;width:22px;height:22px;border-radius:6px;background:#EAF2EE;color:#2E5A44;font-size:11px;font-weight:900;flex-shrink:0;margin-top:1px;">04</span>
                            <div>
                              <div style="font-size:14px;font-weight:800;color:#1B3328;margin-bottom:2px;">위험 지수(0~100점) 해석 주의</div>
                              <div style="font-size:13.2px;line-height:1.55;color:#3E5248;">가중치를 보정한 <strong>상대 점수</strong>이며, 실제 6개월 쇠퇴율은 최종 테스트(24Q4~25Q2) 기준 <strong>안정 1.0% → 위험 29.0%</strong>로 해석합니다.</div>
                            </div>
                          </div>
                          <div style="display:flex;gap:10px;align-items:flex-start;">
                            <span style="display:inline-flex;align-items:center;justify-content:center;width:22px;height:22px;border-radius:6px;background:#EAF2EE;color:#2E5A44;font-size:11px;font-weight:900;flex-shrink:0;margin-top:1px;">05</span>
                            <div>
                              <div style="font-size:14px;font-weight:800;color:#1B3328;margin-bottom:2px;">등급 차이는 집단 관측률</div>
                              <div style="font-size:13.2px;line-height:1.55;color:#3E5248;">29.0% 대 1.0%는 등급별 관측 비율이며, 개별 창업자의 인과적 위험 감소를 보장하지 않습니다(상권 선택 편향 포함).</div>
                            </div>
                          </div>
                        </div>
                      </div>
                      <div class="t3-ext-div" style="border-left:1px solid #E8F0EC;padding-left:22px;display:flex;flex-direction:column;justify-content:space-between;height:100%;">
                        <div>
                          <div style="font-size:14.5px;font-weight:900;color:#1B3328;margin-bottom:10px;padding-bottom:8px;border-bottom:1.5px solid #DCE7E1;">다음 분석 과제 (후속 3가지)</div>
                          <div style="display:flex;flex-direction:column;gap:10px;">
                            <div style="background:#F7FAF8;border:1px solid #E2EAE5;border-radius:10px;padding:12px 14px;font-size:13.2px;color:#3E5248;line-height:1.55;">
                              <div style="font-weight:800;color:#1B3328;margin-bottom:3px;"><span style="color:#2E5A44;margin-right:6px;">01</span>2026 상반기 사후 검증</div>
                              실제 2026Q1~Q2 데이터 공개 시 TOP 5 예측 적중률을 검증하고 재학습
                            </div>
                            <div style="background:#F7FAF8;border:1px solid #E2EAE5;border-radius:10px;padding:12px 14px;font-size:13.2px;color:#3E5248;line-height:1.55;">
                              <div style="font-weight:800;color:#1B3328;margin-bottom:3px;"><span style="color:#2E5A44;margin-right:6px;">02</span>현장 외부 데이터 결합</div>
                              상가 실임대료·권리금 시세, 배달 앱 비중, 재개발 구역 정보를 추가 결합
                            </div>
                            <div style="background:#F7FAF8;border:1px solid #E2EAE5;border-radius:10px;padding:12px 14px;font-size:13.2px;color:#3E5248;line-height:1.55;">
                              <div style="font-weight:800;color:#1B3328;margin-bottom:3px;"><span style="color:#2E5A44;margin-right:6px;">03</span>적용 범위 확장</div>
                              점포 5개 미만 소규모 업종과 연도별 상권 경계 변경 이력까지 추적 확대
                            </div>
                          </div>
                        </div>
                        <div style="font-size:12px;color:#6B7F74;margin-top:14px;text-align:right;">출처: 서울열린데이터광장 「서울시 상권분석서비스」</div>
                      </div>
                    </div>
                    """
                )

            # STEP 아코디언 클릭 시 해당 카드가 화면 맨 위로 부드럽게 스크롤되도록 메인 DOM에 직접 바인딩
            _step_scroll_js = """
            <script>
            (function() {
              if (window.__ewsStepScrollBound) return;
              window.__ewsStepScrollBound = true;

              function findScrollContainer(el) {
                var cur = el ? el.parentElement : null;
                while (cur && cur !== document.body && cur !== document.documentElement) {
                  var st = window.getComputedStyle(cur);
                  var oy = st.overflowY;
                  if ((oy === 'auto' || oy === 'scroll') && cur.scrollHeight > cur.clientHeight + 10) {
                    return cur;
                  }
                  cur = cur.parentElement;
                }
                return document.scrollingElement || document.documentElement;
              }

              function scrollExpanderToTop(exp) {
                var scroller = findScrollContainer(exp);
                var expRect = exp.getBoundingClientRect();
                var hdr = document.querySelector('header[data-testid="stHeader"]');
                var topOffset = (hdr ? hdr.getBoundingClientRect().height : 0) + 12;
                if (scroller === document.documentElement || scroller === document.body) {
                  var targetY = window.scrollY + expRect.top - topOffset;
                  window.scrollTo({ top: Math.max(0, targetY), behavior: 'smooth' });
                } else {
                  var scRect = scroller.getBoundingClientRect();
                  var targetY = scroller.scrollTop + (expRect.top - scRect.top) - topOffset;
                  scroller.scrollTo({ top: Math.max(0, targetY), behavior: 'smooth' });
                }
              }

              document.addEventListener('click', function(e) {
                var target = e.target;
                var summary = target && target.closest ? target.closest('summary') : null;
                if (!summary) return;
                var details = summary.closest('details');
                if (!details) return;
                var exp = details.closest('[data-testid="stExpander"]') || details;
                var wasOpen = details.open;
                if (wasOpen) return;
                setTimeout(function() {
                  if (details.open) {
                    scrollExpanderToTop(exp);
                  }
                }, 180);
              }, true);
            })();
            </script>
            """
            try:
                st.html(_step_scroll_js, unsafe_allow_javascript=True)
            except TypeError:
                pass
            if st.session_state.pop("_t3_scroll_to_01", False):
                components.html(
                    """
                    <script>
                    setTimeout(function() {
                      const doc = window.parent ? window.parent.document : document;
                      const el = doc.getElementById("t3-step-01-anchor");
                      if (el) {
                        el.scrollIntoView({ behavior: "smooth", block: "start" });
                      }
                    }, 120);
                    </script>
                    """,
                    height=0,
                )

# ── Global Footer (Visible on ALL 3 Tabs) ──
render_html(
    """
    <div style="margin-top:4px;padding-top:12px;border-top:1px solid #CBD5E1;display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;font-size:12px;color:#64748B;">
      <span><strong>데이터 출처:</strong> 서울열린데이터광장 「서울시 상권분석서비스」 (서울특별시, 2021년 1분기~2025년 4분기)</span>
      <span>서울 상권 쇠퇴 조기 경보 대시보드 (2025년 4분기 기준)</span>
    </div>
    """
)
