import html
import math
import os
import streamlit as st
from main import get_plans, get_settings, make_data, get_top_plans

# --- הגדרות בסיס (ודא שה-GID תואמים למה שעבד אצלך) ---
SHEET_ID = "1Iaj5GevkeQOMoeIklB9CvxxBYJr7oeS2YTGbXen-utg"
PLANS_GID = "0"
SETTINGS_GID = "1874086190"

PLANS_SHEET_URL = f"https://docs.google.com/spreadsheets/d/{SHEET_ID}/export?format=csv&gid={PLANS_GID}"
SETTINGS_SHEET_URL = f"https://docs.google.com/spreadsheets/d/{SHEET_ID}/export?format=csv&gid={SETTINGS_GID}"

# --- עריכת "מה אפשר לקנות בחיסכון" ---
COFFEE_PRICE = 9  # מחיר כוס קפה בש"ח (לעיגול למעלה עד 300 ₪)

FLIGHT_DESTINATIONS = [
    (600, "קפריסין או אתונה ✈️🇬🇷"),
    (900, "בודפשט, בוקרשט או סופיה ✈️🇭🇺"),
    (1250, "רומא, וינה או פראג ✈️🇮🇹"),
    (1750, "ברצלונה, פריז או אמסטרדם ✈️🇪🇸"),
    (2500, "לונדון או ליסבון (או זוג כרטיסים לאתונה!) ✈️🇬🇧"),
    (4000, "ניו יורק או תאילנד ✈️🗽"),
    (float("inf"), "טוקיו, או חופשה זוגית באירופה ✈️🇯🇵"),
]

# --- סקאלות צבעים למפת החום (בהיר וכהה — צהוב זהוב כמקסימום בשתיהן) ---
HEATMAP_STOPS_LIGHT = [
    (0.00, (235, 245, 255)),  # תכלת קרח (צריכה נמוכה)
    (0.28, (147, 197, 253)),  # תכלת שמיים
    (0.55, (94, 234, 212)),   # טורקיז בהיר
    (0.80, (253, 224, 71)),   # צהוב לימון
    (1.00, (245, 184, 0)),    # צהוב זהוב (מקסימום)
]

HEATMAP_STOPS_DARK = [
    (0.00, (30, 41, 59)),     # צפחה כהה (צריכה נמוכה)
    (0.28, (29, 78, 216)),    # כחול עמוק
    (0.55, (20, 184, 166)),   # טורקיז
    (0.80, (250, 204, 21)),   # צהוב בהיר
    (1.00, (245, 184, 0)),    # צהוב זהוב (מקסימום)
]

GUIDE_STEPS = [
    {
        "title": "שלב 1: כניסה לאתר חברת החשמל",
        "image": "assets/Step_1.png",
        "text": "חפשו בגוגל 'חברת החשמל' והיכנסו לאתר הרשמי (iec.co.il).",
    },
    {
        "title": "שלב 2: כניסה לאזור האישי",
        "image": "assets/Step_2.png",
        "text": "לחצו על הכפתור הכתום 'לאזור האישי' בפינה השמאלית העליונה והתחברו לחשבון שלכם.",
    },
    {
        "title": "שלב 3: מעבר אל 'פעולות' ← 'מצב הפעילות במונה'",
        "image": "assets/Step_3.png",
        "text": "בתפריט העליון לחצו על 'פעולות', ומתחת ל'מונים וצריכה' בחרו ב'מצב הפעילות במונה'.",
    },
    {
        "title": "שלב 4: בחירת 'מצב צריכה עדכני'",
        "image": "assets/Step_4.png",
        "text": "לחצו על האפשרות 'מצב צריכה עדכני' (על בסיס נתונים שהתקבלו מהמונה שלך).",
    },
    {
        "title": "שלב 5: שליחת קובץ הצריכה למייל",
        "image": "assets/Step_5.png",
        "text": "גללו לתחתית הגרף ולחצו על 'למייל שלך' כדי לשלוח קובץ אקסל עם נתוני הצריכה מהשנתיים האחרונות.",
    },
    {
        "title": "שלב 6: הורדה מהמייל והעלאה לאתר",
        "image": "assets/Step_6.png",
        "text": "פתחו את המייל מחברת החשמל, הורידו את הקובץ המצורף למחשב והעלו אותו כאן לתיבת ההעלאה.",
    },
]

DAY_SHORT = {1: "א׳", 2: "ב׳", 3: "ג׳", 4: "ד׳", 5: "ה׳", 6: "ו׳", 7: "שבת"}
DAY_FULL = {
    1: "יום ראשון",
    2: "יום שני",
    3: "יום שלישי",
    4: "יום רביעי",
    5: "יום חמישי",
    6: "יום שישי",
    7: "שבת",
}

BOLT_SVG = '<svg viewBox="0 0 24 24"><path d="M13 2 4 14h6l-1 8 11-13h-6z"/></svg>'

st.set_page_config(page_title="מחשבון חיסכון בחשמל", page_icon="⚡", layout="wide")

# --- אתחול State ---
if "page" not in st.session_state:
    st.session_state.page = "home"
if "guide_step" not in st.session_state:
    st.session_state.guide_step = 0
if "show_all_results" not in st.session_state:
    st.session_state.show_all_results = False
if "dark_mode" not in st.session_state:
    st.session_state.dark_mode = False


def clean_html(raw: str) -> str:
    """מסיר רווחים בתחילת שורות כדי ש-Markdown לא יפרש HTML כבלוק קוד."""
    return "\n".join(line.strip() for line in raw.splitlines() if line.strip())


# --- הגדרת פלטת צבעים דינמית (Light / Dark) ---
IS_DARK = st.session_state.dark_mode

if IS_DARK:
    THEME = {
        "bg": "#0b1120",
        "bg_glow_1": "rgba(14, 165, 233, 0.16)",
        "bg_glow_2": "rgba(59, 130, 246, 0.14)",
        "text": "#f1f5f9",
        "text_body": "#cbd5e1",
        "text_muted": "#94a3b8",
        "surface": "#131f35",
        "surface_alpha": "rgba(19, 31, 53, 0.90)",
        "surface_soft": "#1b2a46",
        "border": "#263754",
        "border_strong": "#3b527a",
        "divider": "#263754",
        "btn_sec_bg": "#131f35",
        "btn_sec_hover": "#1b2a46",
        "btn_sec_border": "#334155",
        "guide_btn_bg": "rgba(56, 189, 248, 0.22)",
        "guide_btn_hover": "rgba(56, 189, 248, 0.34)",
        "guide_btn_border": "#38bdf8",
        "guide_btn_text": "#f0f9ff",
        "guide_btn_shadow": "0 4px 16px rgba(56, 189, 248, 0.28)",
        "badge_bg": "rgba(14, 165, 233, 0.16)",
        "badge_text": "#7dd3fc",
        "badge_border": "rgba(56, 189, 248, 0.35)",
        "hero_grad": "linear-gradient(135deg, #38bdf8 0%, #60a5fa 100%)",
        "renters_bg": "linear-gradient(180deg, #131f35 0%, #0f292e 100%)",
        "renters_border": "#115e59",
        "dropzone_border": "#38bdf8",
        "savings_green": "#34d399",
        "hm_scale_grad": "linear-gradient(270deg, #1e293b 0%, #1d4ed8 28%, #14b8a6 55%, #facc15 80%, #f5b800 100%)",
        "fun_box_bg": "linear-gradient(135deg, #172554 0%, #0c4a6e 100%)",
        "fun_box_border": "1px solid #38bdf8",
        "table_hover": "#1b2a46",
        "table_row_border": "#1e2e4a",
        "rank_pill_bg": "#1e2e4a",
        "rank_pill_text": "#cbd5e1",
        "rank_1_bg": "rgba(56, 189, 248, 0.22)",
        "rank_1_text": "#7dd3fc",
        "rank_2_bg": "rgba(59, 130, 246, 0.22)",
        "rank_2_text": "#93c5fd",
        "rank_3_bg": "rgba(20, 184, 166, 0.22)",
        "rank_3_text": "#5eead4",
        "req_bg": "rgba(245, 158, 11, 0.16)",
        "req_text": "#fde68a",
        "req_border": "#d97706",
        "cat_top_bg": "linear-gradient(135deg, #1e3a8a 0%, #0369a1 100%)",
        "cat_card_border": "#334155",
        "schedule_bg": "#0f172a",
        "schedule_border": "#263754",
        "schedule_accent": "#38bdf8",
        "r_rank_2_bg": "rgba(56, 189, 248, 0.2)",
        "r_rank_2_text": "#7dd3fc",
        "r_rank_3_bg": "rgba(20, 184, 166, 0.2)",
        "r_rank_3_text": "#5eead4",
        "dialog_bg": "#0f172a",
    }
else:
    THEME = {
        "bg": "#eef6fc",
        "bg_glow_1": "rgba(147, 213, 253, 0.55)",
        "bg_glow_2": "rgba(191, 219, 254, 0.65)",
        "text": "#0f172a",
        "text_body": "#334155",
        "text_muted": "#64748b",
        "surface": "#ffffff",
        "surface_alpha": "rgba(255, 255, 255, 0.90)",
        "surface_soft": "#f8fafc",
        "border": "#cbd5e1",
        "border_strong": "#94a3b8",
        "divider": "#bfdbfe",
        "btn_sec_bg": "#ffffff",
        "btn_sec_hover": "#f8fafc",
        "btn_sec_border": "#cbd5e1",
        "guide_btn_bg": "#dbeafe",
        "guide_btn_hover": "#bfdbfe",
        "guide_btn_border": "#1d4ed8",
        "guide_btn_text": "#1e3a8a",
        "guide_btn_shadow": "0 4px 14px rgba(29, 78, 216, 0.20)",
        "badge_bg": "#e0f2fe",
        "badge_text": "#0369a1",
        "badge_border": "#7dd3fc",
        "hero_grad": "linear-gradient(135deg, #0284c7 0%, #2563eb 100%)",
        "renters_bg": "linear-gradient(180deg, #ffffff 0%, #f0fdfa 100%)",
        "renters_border": "#99f6e4",
        "dropzone_border": "#60a5fa",
        "savings_green": "#059669",
        "hm_scale_grad": "linear-gradient(270deg, #ebf5ff 0%, #93c5fd 28%, #5eead4 55%, #fde047 80%, #f5b800 100%)",
        "fun_box_bg": "linear-gradient(135deg, #0f172a 0%, #1e3a8a 100%)",
        "fun_box_border": "none",
        "table_hover": "#f0f9ff",
        "table_row_border": "#f1f5f9",
        "rank_pill_bg": "#f1f5f9",
        "rank_pill_text": "#475569",
        "rank_1_bg": "#dbeafe",
        "rank_1_text": "#1e40af",
        "rank_2_bg": "#e0f2fe",
        "rank_2_text": "#0369a1",
        "rank_3_bg": "#ccfbf1",
        "rank_3_text": "#0f766e",
        "req_bg": "#fffbeb",
        "req_text": "#92400e",
        "req_border": "#f59e0b",
        "cat_top_bg": "linear-gradient(135deg, #0f172a 0%, #1e3a8a 100%)",
        "cat_card_border": "#94a3b8",
        "schedule_bg": "#f1f5f9",
        "schedule_border": "#cbd5e1",
        "schedule_accent": "#1d4ed8",
        "r_rank_2_bg": "#e0f2fe",
        "r_rank_2_text": "#0369a1",
        "r_rank_3_bg": "#ccfbf1",
        "r_rank_3_text": "#0f766e",
        "dialog_bg": "#ffffff",
    }

# --- עיצוב מלא (דסקטופ + התאמה נקייה למובייל) ---
st.markdown(
    clean_html(
        f"""
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Heebo:wght@400;500;600;700;800;900&display=swap');

        /* --- בסיס, פונט ו-RTL מלא --- */
        html, body, .stApp,
        [data-testid="stAppViewContainer"],
        [data-testid="stMain"],
        [data-testid="stDialog"],
        [data-testid="stPopoverBody"],
        [data-testid="stSelectbox"],
        [data-baseweb="select"],
        [data-baseweb="popover"] {{
            direction: rtl !important;
            text-align: right !important;
            font-family: 'Heebo', -apple-system, BlinkMacSystemFont, sans-serif;
            color: {THEME["text"]};
        }}
        p, h1, h2, h3, h4, h5, h6, td, th, li, label, button, input, textarea, a {{
            font-family: 'Heebo', -apple-system, BlinkMacSystemFont, sans-serif;
        }}
        [data-testid="stMarkdownContainer"],
        [data-testid="stMarkdownContainer"] p,
        [data-testid="stMarkdownContainer"] h1,
        [data-testid="stMarkdownContainer"] h2,
        [data-testid="stMarkdownContainer"] h3,
        [data-testid="stWidgetLabel"],
        [data-testid="stWidgetLabel"] p,
        [data-baseweb="select"] > div,
        [data-baseweb="popover"] li {{
            direction: rtl !important;
            text-align: right !important;
        }}
        [data-testid="stWidgetLabel"] p {{
            color: {THEME["text"]} !important;
            font-weight: 600 !important;
        }}
        .stApp, [data-testid="stAppViewContainer"] {{
            background-color: {THEME["bg"]};
            background-image:
                radial-gradient(at 82% 0%, {THEME["bg_glow_1"]} 0px, transparent 52%),
                radial-gradient(at 14% 8%, {THEME["bg_glow_2"]} 0px, transparent 48%);
            background-attachment: fixed;
        }}
        .block-container {{
            max-width: 1080px !important;
            padding-top: 0.7rem !important;
            padding-bottom: 4rem !important;
            margin: 0 auto !important;
        }}
        [data-testid="stHorizontalBlock"] {{
            direction: rtl !important;
        }}
        #MainMenu, footer, header[data-testid="stHeader"] {{
            visibility: hidden;
            height: 0;
        }}

        /* --- סרגל עליון --- */
        .brand-logo {{
            display: inline-flex;
            align-items: center;
            gap: 10px;
            font-size: 1.22rem;
            font-weight: 800;
            color: {THEME["text"]};
            letter-spacing: -0.02em;
            line-height: 1.25;
        }}
        .brand-icon {{
            width: 36px;
            height: 36px;
            border-radius: 10px;
            background: linear-gradient(135deg, #0284c7 0%, #2563eb 100%);
            display: inline-flex;
            align-items: center;
            justify-content: center;
            box-shadow: 0 4px 12px rgba(37, 99, 235, 0.30);
            flex-shrink: 0;
        }}
        .brand-icon svg {{
            width: 18px;
            height: 18px;
            fill: #ffffff;
        }}
        .nav-divider {{
            height: 1px;
            background: linear-gradient(90deg, transparent, {THEME["divider"]}, transparent);
            margin: 8px 0 18px 0;
        }}

        /* --- כפתורים של Streamlit --- */
        .stButton > button {{
            border-radius: 999px !important;
            font-weight: 700 !important;
            padding: 0.48rem 1.1rem !important;
            transition: all 0.18s ease !important;
            height: auto !important;
            line-height: 1.35 !important;
        }}
        .stButton > button[kind="primary"],
        .stButton > button[data-testid="stBaseButton-primary"] {{
            background: linear-gradient(135deg, #0284c7 0%, #2563eb 100%) !important;
            border: 1px solid #1d4ed8 !important;
            color: #ffffff !important;
            box-shadow: 0 4px 12px rgba(37, 99, 235, 0.28) !important;
        }}
        .stButton > button[kind="primary"]:hover,
        .stButton > button[data-testid="stBaseButton-primary"]:hover {{
            filter: brightness(1.08);
            transform: translateY(-1px);
        }}
        .stButton > button[kind="secondary"],
        .stButton > button[data-testid="stBaseButton-secondary"] {{
            background: {THEME["btn_sec_bg"]} !important;
            border: 1.5px solid {THEME["btn_sec_border"]} !important;
            color: {THEME["text"]} !important;
            box-shadow: 0 2px 8px rgba(15, 23, 42, 0.08) !important;
        }}
        .stButton > button[kind="secondary"]:hover,
        .stButton > button[data-testid="stBaseButton-secondary"]:hover {{
            border-color: #38bdf8 !important;
            color: {THEME["guide_btn_text"]} !important;
            background: {THEME["btn_sec_hover"]} !important;
            transform: translateY(-1px);
        }}

        /* --- כפתור מדריך בולט מעל תיבת העלאת הקובץ --- */
        .stButton > button[kind="tertiary"],
        .stButton > button[data-testid="stBaseButton-tertiary"] {{
            background: {THEME["guide_btn_bg"]} !important;
            border: 1.5px solid {THEME["guide_btn_border"]} !important;
            color: {THEME["guide_btn_text"]} !important;
            font-weight: 800 !important;
            font-size: 0.96rem !important;
            border-radius: 14px !important;
            padding: 0.65rem 1.25rem !important;
            margin: 0 auto 10px auto !important;
            display: block !important;
            width: 100% !important;
            text-decoration: none !important;
            box-shadow: {THEME["guide_btn_shadow"]} !important;
            transition: all 0.18s ease !important;
        }}
        .stButton > button[kind="tertiary"]:hover,
        .stButton > button[data-testid="stBaseButton-tertiary"]:hover {{
            background: {THEME["guide_btn_hover"]} !important;
            transform: translateY(-1px);
        }}

        /* --- התאמת Selectbox למצב כהה/בהיר --- */
        [data-baseweb="select"] > div {{
            background-color: {THEME["surface"]} !important;
            border-color: {THEME["border"]} !important;
            color: {THEME["text"]} !important;
            border-radius: 12px !important;
        }}
        [data-baseweb="select"] svg {{
            fill: {THEME["text_muted"]} !important;
        }}
        [data-baseweb="popover"] > div,
        [role="listbox"] {{
            background-color: {THEME["surface"]} !important;
            border: 1px solid {THEME["border"]} !important;
            color: {THEME["text"]} !important;
        }}
        [role="option"] {{
            background-color: {THEME["surface"]} !important;
            color: {THEME["text"]} !important;
        }}
        [role="option"]:hover, [aria-selected="true"] {{
            background-color: {THEME["surface_soft"]} !important;
        }}

        /* --- Hero ממורכז --- */
        .hero-box {{
            text-align: center;
            max-width: 780px;
            margin: 0 auto 18px auto;
        }}
        .hero-title {{
            font-size: clamp(2rem, 4.6vw, 2.85rem);
            font-weight: 900;
            line-height: 1.16;
            letter-spacing: -0.025em;
            color: {THEME["text"]};
            margin: 0 0 10px 0;
            text-align: center !important;
        }}
        .hero-gradient {{
            background: {THEME["hero_grad"]};
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
        }}
        .hero-subtitle {{
            font-size: 1.08rem;
            color: {THEME["text_body"]};
            line-height: 1.6;
            margin: 0 auto;
            max-width: 660px;
            text-align: center !important;
        }}

        /* --- כרטיסיות סיפתח (דסקטופ פתוח, מובייל אקורדיון סגור) --- */
        .intro-grid {{
            display: grid;
            grid-template-columns: repeat(3, minmax(0, 1fr));
            gap: 16px;
            margin: 0 auto 22px auto;
            direction: rtl;
        }}
        .intro-card {{
            background: {THEME["surface_alpha"]};
            border: 1px solid {THEME["border"]};
            border-top: 4px solid #0284c7;
            border-radius: 16px;
            padding: 18px 20px;
            box-shadow: 0 8px 22px -12px rgba(2, 132, 199, 0.22);
            text-align: right;
            direction: rtl;
        }}
        .intro-card.renters {{
            border-top-color: #0d9488;
            background: {THEME["renters_bg"]};
            border-color: {THEME["renters_border"]};
        }}
        .intro-head {{
            display: flex;
            align-items: center;
            gap: 8px;
            font-size: 1.04rem;
            font-weight: 800;
            color: {THEME["text"]};
            margin-bottom: 8px;
        }}
        .intro-body {{
            font-size: 0.9rem;
            color: {THEME["text_body"]};
            line-height: 1.58;
            margin: 0;
        }}
        .intro-mobile {{
            display: none;
            flex-direction: column;
            gap: 8px;
            margin: 0 auto 14px auto;
            direction: rtl;
        }}
        .intro-acc {{
            background: {THEME["surface_alpha"]};
            border: 1px solid {THEME["border"]};
            border-right: 4px solid #0284c7;
            border-radius: 12px;
            overflow: hidden;
            box-shadow: 0 4px 12px -8px rgba(2, 132, 199, 0.18);
            text-align: right;
            direction: rtl;
        }}
        .intro-acc.renters {{
            border-right-color: #0d9488;
            background: {THEME["renters_bg"]};
            border-color: {THEME["renters_border"]};
        }}
        .intro-acc summary {{
            list-style: none;
            cursor: pointer;
            padding: 11px 14px;
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 10px;
            font-size: 0.94rem;
            font-weight: 800;
            color: {THEME["text"]};
            user-select: none;
        }}
        .intro-acc summary::-webkit-details-marker {{ display: none; }}
        .intro-acc summary::after {{
            content: "▾";
            font-size: 0.95rem;
            color: {THEME["text_muted"]};
            transition: transform 0.2s ease;
            flex-shrink: 0;
        }}
        .intro-acc[open] summary::after {{ transform: rotate(180deg); }}
        .intro-acc-body {{
            padding: 0 14px 12px 14px;
            font-size: 0.86rem;
            color: {THEME["text_body"]};
            line-height: 1.55;
            margin: 0;
        }}

        /* --- אזור העלאת הקובץ --- */
        [data-testid="stFileUploader"] label {{ display: none !important; }}
        [data-testid="stFileUploaderDropzone"] {{
            background: {THEME["surface"]} !important;
            border: 2px dashed {THEME["dropzone_border"]} !important;
            border-radius: 20px !important;
            padding: 26px 24px !important;
            box-shadow: 0 12px 32px -12px rgba(37, 99, 235, 0.18) !important;
            transition: all 0.2s ease !important;
            direction: rtl !important;
            color: {THEME["text"]} !important;
        }}
        [data-testid="stFileUploaderDropzone"] small,
        [data-testid="stFileUploaderDropzone"] span,
        [data-testid="stFileUploaderFile"] {{
            color: {THEME["text_body"]} !important;
        }}
        [data-testid="stFileUploaderDropzone"]:hover {{
            border-color: #2563eb !important;
            transform: translateY(-2px);
        }}
        [data-testid="stFileUploaderDropzone"] button {{
            background: linear-gradient(135deg, #0284c7 0%, #2563eb 100%) !important;
            color: #ffffff !important;
            border: none !important;
            border-radius: 999px !important;
            font-weight: 700 !important;
            padding: 0.45rem 1.25rem !important;
        }}

        /* --- רצועת הפרטיות --- */
        .privacy-strip {{
            display: flex;
            align-items: flex-start;
            gap: 12px;
            background: {THEME["surface_alpha"]};
            border: 1px solid {THEME["border"]};
            border-radius: 14px;
            padding: 14px 18px;
            margin-top: 14px;
            color: {THEME["text_body"]};
            font-size: 0.9rem;
            line-height: 1.55;
            backdrop-filter: blur(8px);
            text-align: right;
            direction: rtl;
        }}
        .privacy-strip b {{ color: {THEME["text"]}; }}
        .privacy-icon {{
            font-size: 1.2rem;
            line-height: 1.3;
            flex-shrink: 0;
        }}

        /* --- כותרת אזור תוצאות --- */
        .res-head {{
            margin: 42px 0 18px 0;
            display: flex;
            align-items: baseline;
            justify-content: space-between;
            gap: 12px;
            flex-wrap: wrap;
        }}
        .res-head h2 {{
            font-size: 1.85rem;
            font-weight: 900;
            color: {THEME["text"]};
            margin: 0;
        }}
        .res-meta-pill {{
            background: {THEME["surface"]};
            border: 1px solid {THEME["badge_border"]};
            color: {THEME["badge_text"]};
            font-size: 0.86rem;
            font-weight: 700;
            padding: 5px 14px;
            border-radius: 999px;
        }}

        /* --- תצוגת 3 המובילים --- */
        @keyframes rise {{
            from {{ opacity: 0; transform: translateY(18px); }}
            to {{ opacity: 1; transform: none; }}
        }}
        .winner {{
            background: linear-gradient(135deg, #0c4a6e 0%, #0369a1 52%, #1d4ed8 100%);
            color: #ffffff;
            border-radius: 20px;
            padding: 30px 34px;
            display: grid;
            grid-template-columns: 1.25fr 1fr;
            gap: 24px;
            align-items: center;
            border: 1px solid rgba(125, 211, 252, 0.35);
            box-shadow: 0 18px 40px -14px rgba(12, 74, 110, 0.5);
            animation: rise 0.6s cubic-bezier(0.16, 1, 0.3, 1) both;
        }}
        .w-tag {{
            display: inline-block;
            background: #e0f2fe;
            color: #0c4a6e;
            font-weight: 800;
            font-size: 0.82rem;
            padding: 4px 14px;
            border-radius: 999px;
            margin-bottom: 14px;
        }}
        .w-prov {{
            font-size: 2.2rem;
            font-weight: 900;
            line-height: 1.12;
            color: #ffffff;
        }}
        .w-name {{
            color: #bae6fd;
            font-size: 1.05rem;
            font-weight: 500;
            margin-top: 6px;
        }}
        .w-num {{ text-align: left; }}
        .w-sum {{
            font-weight: 900;
            line-height: 1;
            color: #6ee7b7;
            font-size: clamp(2.8rem, 7vw, 4.3rem);
            direction: ltr;
            letter-spacing: -0.02em;
        }}
        .w-unit {{
            color: #e0f2fe;
            font-size: 0.94rem;
            font-weight: 600;
            margin-top: 8px;
        }}
        .req-note {{
            margin-top: 14px;
            font-size: 0.88rem;
            font-weight: 700;
            line-height: 1.5;
            background: rgba(254, 243, 199, 0.16);
            border: 1.5px solid #fcd34d;
            color: #fef3c7;
            padding: 8px 13px;
            border-radius: 10px;
        }}
        .season-note {{
            margin-top: 10px;
            font-size: 0.8rem;
            color: #cbd5e1;
            line-height: 1.45;
        }}

        /* --- מקומות 2 ו-3 --- */
        .runners {{
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 16px;
            margin-top: 16px;
        }}
        .runner {{
            background: {THEME["surface"]};
            border: 1.5px solid {THEME["border"]};
            border-radius: 16px;
            padding: 20px 22px;
            display: flex;
            justify-content: space-between;
            align-items: center;
            gap: 14px;
            box-shadow: 0 8px 24px -12px rgba(0, 0, 0, 0.16);
        }}
        .runner-2 {{ border-right: 5px solid #0284c7; }}
        .runner-3 {{ border-right: 5px solid #0d9488; }}
        .r-id {{ display: flex; align-items: center; gap: 14px; min-width: 0; }}
        .r-rank {{
            width: 40px;
            height: 40px;
            border-radius: 12px;
            display: inline-flex;
            align-items: center;
            justify-content: center;
            font-weight: 900;
            font-size: 1.35rem;
            flex-shrink: 0;
        }}
        .r-rank-2 {{ background: {THEME["r_rank_2_bg"]}; color: {THEME["r_rank_2_text"]}; }}
        .r-rank-3 {{ background: {THEME["r_rank_3_bg"]}; color: {THEME["r_rank_3_text"]}; }}
        .r-prov {{ font-weight: 800; font-size: 1.12rem; color: {THEME["text"]}; }}
        .r-name {{ font-size: 0.9rem; color: {THEME["text_body"]}; margin-top: 2px; }}
        .r-sum {{
            font-weight: 900;
            font-size: 1.75rem;
            color: {THEME["savings_green"]};
            line-height: 1;
            direction: ltr;
        }}
        .r-unit {{
            font-size: 0.8rem;
            font-weight: 600;
            color: {THEME["text_muted"]};
            margin-top: 4px;
            text-align: left;
        }}
        .r-extra {{ margin-top: 6px; }}

        /* --- מפת חום שבועית (נקייה, ללא סימון) --- */
        .panel {{
            background: {THEME["surface"]};
            border: 1.5px solid {THEME["border"]};
            border-radius: 18px;
            padding: 24px 26px;
            margin-top: 22px;
            box-shadow: 0 10px 28px -12px rgba(0, 0, 0, 0.14);
        }}
        .panel h3 {{
            font-size: 1.4rem;
            font-weight: 900;
            color: {THEME["text"]};
            margin: 0 0 4px 0;
        }}
        .panel .sub {{
            color: {THEME["text_body"]};
            font-size: 0.92rem;
            margin: 0 0 16px 0;
        }}
        .mobile-scroll-hint {{
            display: none;
            font-size: 0.78rem;
            font-weight: 600;
            color: {THEME["text_muted"]};
            margin: 0 0 8px 0;
            text-align: right;
        }}
        .hm-scroll {{ width: 100%; }}
        .hm {{ direction: ltr; display: flex; flex-direction: column; gap: 4px; }}
        .hm-row {{ display: flex; gap: 4px; align-items: center; }}
        .hm-c {{
            flex: 1;
            height: 23px;
            border-radius: 4px;
            display: block;
            transition: transform 0.12s ease;
        }}
        .hm-c:hover {{ transform: scale(1.12); z-index: 2; }}
        .hm-day {{
            width: 36px;
            font-size: 0.82rem;
            font-weight: 700;
            color: {THEME["text_body"]};
            text-align: center;
            direction: rtl;
        }}
        .hm-axis span:not(.hm-day) {{
            flex: 1;
            font-size: 0.72rem;
            font-weight: 600;
            color: {THEME["text_muted"]};
            text-align: center;
            white-space: nowrap;
        }}
        .hm-legend {{
            display: flex;
            align-items: center;
            gap: 20px;
            flex-wrap: wrap;
            margin-top: 16px;
            font-size: 0.86rem;
            font-weight: 600;
            color: {THEME["text_body"]};
        }}
        .hm-scale {{
            display: inline-flex;
            align-items: center;
            gap: 8px;
        }}
        .hm-scale-bar {{
            width: 110px;
            height: 12px;
            border-radius: 999px;
            background: {THEME["hm_scale_grad"]};
            border: 1px solid {THEME["border"]};
            display: inline-block;
        }}

        /* --- קופסת כוח הקנייה --- */
        .fun-purchase-box {{
            max-width: 780px;
            margin: 24px auto 16px auto;
            background: {THEME["fun_box_bg"]};
            border: {THEME["fun_box_border"]};
            border-radius: 20px;
            padding: 22px 28px;
            text-align: center;
            color: #ffffff;
            box-shadow: 0 14px 34px -10px rgba(15, 23, 42, 0.4);
        }}
        .fun-purchase-title {{
            font-size: 0.95rem;
            color: #93c5fd;
            font-weight: 600;
            margin-bottom: 6px;
            text-align: center !important;
        }}
        .fun-purchase-text {{
            font-size: 1.4rem;
            color: #ffffff;
            font-weight: 800;
            line-height: 1.4;
            text-align: center !important;
        }}

        /* --- גלולת התעריף למטה --- */
        .bottom-tariff-wrap {{
            display: flex;
            justify-content: center;
            margin: 8px 0 18px 0;
        }}
        .tariff-pill {{
            display: inline-flex;
            align-items: center;
            gap: 8px;
            background: {THEME["surface_alpha"]};
            border: 1px solid {THEME["border"]};
            border-radius: 999px;
            padding: 7px 16px;
            font-size: 0.86rem;
            font-weight: 600;
            color: {THEME["text_body"]};
            box-shadow: 0 2px 8px rgba(0, 0, 0, 0.08);
        }}
        .tariff-dot {{
            width: 8px;
            height: 8px;
            border-radius: 50%;
            background: #10b981;
            display: inline-block;
            flex-shrink: 0;
        }}

        /* --- טבלת דירוג מלאה --- */
        .ranked-wrapper {{
            background: {THEME["surface"]};
            border-radius: 18px;
            padding: 8px 20px 14px 20px;
            margin-top: 18px;
            box-shadow: 0 10px 30px -12px rgba(0, 0, 0, 0.16);
            border: 1.5px solid {THEME["border"]};
            overflow-x: auto;
            direction: rtl;
        }}
        .ranked-table {{
            width: 100%;
            border-collapse: collapse;
            direction: rtl;
            text-align: right;
            font-size: 0.95rem;
        }}
        .ranked-table th {{
            padding: 14px 12px;
            color: {THEME["text_muted"]};
            font-weight: 700;
            font-size: 0.85rem;
            border-bottom: 2px solid {THEME["border"]};
            white-space: nowrap;
        }}
        .ranked-table td {{
            padding: 14px 12px;
            border-bottom: 1px solid {THEME["table_row_border"]};
            color: {THEME["text_body"]};
            vertical-align: middle;
        }}
        .ranked-table td b {{ color: {THEME["text"]}; }}
        .ranked-table tr:last-child td {{ border-bottom: none; }}
        .ranked-table tbody tr:hover {{ background-color: {THEME["table_hover"]}; }}
        .rank-pill {{
            display: inline-flex;
            align-items: center;
            justify-content: center;
            width: 30px;
            height: 30px;
            border-radius: 10px;
            font-weight: 800;
            font-size: 0.88rem;
            background: {THEME["rank_pill_bg"]};
            color: {THEME["rank_pill_text"]};
        }}
        .rank-pill-1 {{ background: {THEME["rank_1_bg"]}; color: {THEME["rank_1_text"]}; }}
        .rank-pill-2 {{ background: {THEME["rank_2_bg"]}; color: {THEME["rank_2_text"]}; }}
        .rank-pill-3 {{ background: {THEME["rank_3_bg"]}; color: {THEME["rank_3_text"]}; }}
        .savings-cell {{
            font-weight: 800;
            color: {THEME["savings_green"]};
            font-size: 1.06rem;
            white-space: nowrap;
        }}
        .req-tag {{
            display: inline-block;
            background: {THEME["req_bg"]};
            color: {THEME["req_text"]};
            border: 1px solid {THEME["req_border"]};
            border-radius: 999px;
            padding: 3px 10px;
            font-size: 0.82rem;
            font-weight: 700;
        }}
        .muted-text {{ color: {THEME["text_muted"]}; font-size: 0.88rem; }}

        /* --- עמוד קטלוג: 3 בשורה, ניגודיות חזקה ויישור מלא לימין --- */
        .catalog-hero {{
            margin-bottom: 22px;
            text-align: right !important;
            direction: rtl !important;
        }}
        .catalog-title {{
            font-size: 2.15rem;
            font-weight: 900;
            color: {THEME["text"]};
            margin: 0 0 6px 0;
            text-align: right !important;
        }}
        .catalog-subtitle {{
            font-size: 1.02rem;
            color: {THEME["text_body"]};
            margin: 0;
            text-align: right !important;
        }}
        .catalog-grid {{
            display: grid;
            grid-template-columns: repeat(3, minmax(0, 1fr));
            gap: 18px;
            margin-top: 18px;
            direction: rtl;
        }}
        .catalog-card {{
            background: {THEME["surface"]};
            border: 1.5px solid {THEME["cat_card_border"]};
            border-radius: 18px;
            overflow: hidden;
            box-shadow: 0 12px 26px -10px rgba(0, 0, 0, 0.22);
            display: flex;
            flex-direction: column;
            text-align: right !important;
            direction: rtl !important;
            transition: transform 0.18s ease, box-shadow 0.18s ease;
        }}
        .catalog-card:hover {{
            transform: translateY(-3px);
            box-shadow: 0 18px 34px -10px rgba(37, 99, 235, 0.28);
            border-color: #38bdf8;
        }}
        .catalog-top {{
            background: {THEME["cat_top_bg"]};
            color: #ffffff;
            padding: 16px 18px;
            display: flex;
            justify-content: space-between;
            align-items: flex-start;
            gap: 10px;
            text-align: right !important;
            direction: rtl !important;
        }}
        .catalog-provider {{
            font-size: 1.12rem;
            font-weight: 800;
            color: #ffffff;
            text-align: right !important;
        }}
        .catalog-name {{
            font-size: 0.88rem;
            color: #bfdbfe;
            margin-top: 2px;
            text-align: right !important;
        }}
        .discount-badge {{
            background: #facc15;
            color: #0f172a;
            font-weight: 800;
            font-size: 0.8rem;
            padding: 4px 10px;
            border-radius: 999px;
            white-space: nowrap;
            flex-shrink: 0;
        }}
        .catalog-body {{
            padding: 16px 18px 18px 18px;
            display: flex;
            flex-direction: column;
            gap: 10px;
            flex: 1;
            text-align: right !important;
            direction: rtl !important;
        }}
        .schedule-row {{
            background: {THEME["schedule_bg"]};
            border: 1px solid {THEME["schedule_border"]};
            border-right: 4px solid {THEME["schedule_accent"]};
            border-radius: 10px;
            padding: 9px 12px;
            font-size: 0.88rem;
            color: {THEME["text"]};
            line-height: 1.48;
            text-align: right !important;
        }}
        .catalog-notes {{
            font-size: 0.85rem;
            color: {THEME["text_muted"]};
            line-height: 1.5;
            text-align: right !important;
        }}

        /* --- חלון מדריך (Dialog) --- */
        [data-testid="stDialog"] [role="dialog"] {{
            background-color: {THEME["dialog_bg"]} !important;
            color: {THEME["text"]} !important;
            border: 1px solid {THEME["border"]} !important;
        }}
        [data-testid="stDialog"] h1,
        [data-testid="stDialog"] h2,
        [data-testid="stDialog"] h3,
        [data-testid="stDialog"] p,
        [data-testid="stDialog"] span {{
            color: {THEME["text"]} !important;
        }}
        .placeholder-img {{
            border: 2px dashed {THEME["border_strong"]};
            border-radius: 14px;
            padding: 46px 16px;
            text-align: center;
            color: {THEME["text_muted"]};
            background-color: {THEME["surface_soft"]};
            margin-bottom: 12px;
        }}
        [data-testid="stDialog"] img {{
            max-height: 360px;
            object-fit: contain;
            margin: 0 auto;
            border-radius: 12px;
            border: 1px solid {THEME["border"]};
            box-shadow: 0 4px 16px rgba(0, 0, 0, 0.14);
        }}

        /* --- טאבלט --- */
        @media (max-width: 960px) {{
            .intro-grid {{ grid-template-columns: 1fr; }}
            .catalog-grid {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }}
        }}

        /* --- מובייל בלבד (לא משפיע כלל על מסך מחשב) --- */
        @media (max-width: 720px) {{
            .stApp, [data-testid="stAppViewContainer"] {{
                background-attachment: scroll !important;
                overflow-x: hidden !important;
            }}
            .block-container {{
                padding: 0.65rem 0.85rem 3rem 0.85rem !important;
            }}

            /* סרגל עליון: כותרת בשורה נפרדת מרווחת מעל 3 הכפתורים */
            [data-testid="stHorizontalBlock"]:has(.brand-logo) {{
                display: flex !important;
                flex-direction: row !important;
                flex-wrap: wrap !important;
                row-gap: 14px !important;
                column-gap: 8px !important;
                align-items: center !important;
            }}
            [data-testid="stHorizontalBlock"]:has(.brand-logo) > [data-testid="stColumn"]:nth-child(1),
            [data-testid="stHorizontalBlock"]:has(.brand-logo) > [data-testid="column"]:nth-child(1) {{
                flex: 1 0 100% !important;
                width: 100% !important;
                min-width: 100% !important;
                padding-bottom: 6px !important;
            }}
            [data-testid="stHorizontalBlock"]:has(.brand-logo) > [data-testid="stColumn"]:nth-child(2),
            [data-testid="stHorizontalBlock"]:has(.brand-logo) > [data-testid="stColumn"]:nth-child(3),
            [data-testid="stHorizontalBlock"]:has(.brand-logo) > [data-testid="column"]:nth-child(2),
            [data-testid="stHorizontalBlock"]:has(.brand-logo) > [data-testid="column"]:nth-child(3) {{
                flex: 1 1 0% !important;
                width: auto !important;
                min-width: 0 !important;
            }}
            [data-testid="stHorizontalBlock"]:has(.brand-logo) > [data-testid="stColumn"]:nth-child(4),
            [data-testid="stHorizontalBlock"]:has(.brand-logo) > [data-testid="column"]:nth-child(4) {{
                flex: 0 0 46px !important;
                width: 46px !important;
                min-width: 46px !important;
            }}
            [data-testid="stHorizontalBlock"]:has(.brand-logo) .stButton > button {{
                padding: 0.42rem 0.55rem !important;
                font-size: 0.84rem !important;
                white-space: nowrap !important;
            }}
            .brand-logo {{
                font-size: 1.08rem;
                display: flex;
                align-items: center;
                min-height: 36px;
            }}
            .brand-icon {{ width: 32px; height: 32px; }}
            .nav-divider {{ margin: 12px 0 12px 0; }}

            /* ביטול רווחים מעמודות ריקות במובייל */
            [data-testid="stColumn"]:empty,
            [data-testid="column"]:empty {{
                display: none !important;
            }}

            /* Hero צפוף + החלפת כרטיסיות הסיפתח לאקורדיונים סגורים כדי שהעלאת הקובץ תציץ */
            .hero-box {{ margin: 0 auto 12px auto; }}
            .hero-title {{ font-size: 1.65rem; line-height: 1.18; margin-bottom: 8px; }}
            .hero-subtitle {{ font-size: 0.9rem; line-height: 1.48; }}
            .intro-grid {{ display: none !important; }}
            .intro-mobile {{ display: flex !important; }}

            /* כפתור מדריך בולט ואזור העלאת קובץ */
            .stButton > button[kind="tertiary"],
            .stButton > button[data-testid="stBaseButton-tertiary"] {{
                white-space: normal !important;
                height: auto !important;
                line-height: 1.4 !important;
                text-align: center !important;
                font-size: 0.88rem !important;
                padding: 0.58rem 0.8rem !important;
            }}
            [data-testid="stFileUploaderDropzone"] {{
                padding: 16px 14px !important;
                border-radius: 16px !important;
            }}
            [data-testid="stFileUploaderDropzone"] > div {{
                flex-direction: column !important;
                align-items: center !important;
                text-align: center !important;
                gap: 8px !important;
            }}
            [data-testid="stFileUploaderDropzoneInstructions"] {{
                margin: 0 !important;
                text-align: center !important;
                white-space: normal !important;
            }}
            .privacy-strip {{ padding: 12px 14px; font-size: 0.85rem; }}

            /* אזור תוצאות + 3 מובילים */
            .res-head {{ margin: 28px 0 14px 0; }}
            .res-head h2 {{ font-size: 1.38rem; }}
            .res-meta-pill {{ font-size: 0.8rem; }}
            .winner {{
                grid-template-columns: 1fr;
                padding: 20px 18px;
                gap: 14px;
                border-radius: 16px;
            }}
            .w-prov {{ font-size: 1.65rem; }}
            .w-name {{ font-size: 0.94rem; }}
            .w-num {{
                text-align: right;
                padding-top: 12px;
                border-top: 1px solid rgba(255, 255, 255, 0.18);
            }}
            .w-sum {{ font-size: 2.55rem; }}
            .w-unit {{ font-size: 0.86rem; }}

            .runners {{ grid-template-columns: 1fr; gap: 12px; margin-top: 12px; }}
            .runner {{ padding: 15px 16px; flex-wrap: wrap; border-radius: 14px; }}
            .r-rank {{ width: 34px; height: 34px; font-size: 1.15rem; }}
            .r-prov {{ font-size: 1.02rem; }}
            .r-name {{ font-size: 0.84rem; }}
            .r-sum {{ font-size: 1.48rem; }}
            .r-unit {{ font-size: 0.76rem; }}

            /* מפת חום קריאה עם גלילה אופקית חלקה */
            .panel {{ padding: 16px 14px; border-radius: 16px; margin-top: 16px; }}
            .panel h3 {{ font-size: 1.18rem; }}
            .panel .sub {{ font-size: 0.85rem; margin-bottom: 10px; }}
            .mobile-scroll-hint {{ display: block; }}
            .hm-scroll {{
                overflow-x: auto;
                -webkit-overflow-scrolling: touch;
                padding-bottom: 6px;
            }}
            .hm {{ min-width: 500px; }}
            .hm-c {{ height: 20px; }}
            .hm-axis span:not(.hm-day) {{ font-size: 0.68rem; }}
            .hm-legend {{ gap: 12px; font-size: 0.8rem; margin-top: 12px; }}

            /* כוח קנייה + תעריף + טבלה מלאה */
            .fun-purchase-box {{ padding: 18px 16px; border-radius: 16px; margin: 18px auto 14px auto; }}
            .fun-purchase-title {{ font-size: 0.86rem; }}
            .fun-purchase-text {{ font-size: 1.15rem; }}
            .tariff-pill {{
                font-size: 0.78rem;
                padding: 6px 12px;
                text-align: center;
                flex-wrap: wrap;
                justify-content: center;
            }}
            .ranked-wrapper {{
                padding: 6px 10px 10px 10px;
                border-radius: 14px;
                -webkit-overflow-scrolling: touch;
            }}
            .ranked-table {{ min-width: 540px; font-size: 0.86rem; }}
            .ranked-table th, .ranked-table td {{ padding: 10px 8px; }}

            /* עמוד קטלוג */
            .catalog-hero {{ margin-bottom: 14px; }}
            .catalog-title {{ font-size: 1.65rem; }}
            .catalog-subtitle {{ font-size: 0.92rem; }}
            .catalog-grid {{ grid-template-columns: 1fr; gap: 14px; }}
            .catalog-top {{ flex-wrap: wrap; padding: 14px 16px; }}
            .catalog-body {{ padding: 14px 16px 16px 16px; }}

            /* חלון מדריך: תמונה קומפקטית וכפתורי הקודם/הבא זה לצד זה */
            [data-testid="stDialog"] img {{ max-height: 240px !important; }}
            [data-testid="stDialog"] [data-testid="stHorizontalBlock"] {{
                flex-direction: row !important;
                gap: 10px !important;
            }}
            [data-testid="stDialog"] [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:nth-child(2),
            [data-testid="stDialog"] [data-testid="stHorizontalBlock"] > [data-testid="column"]:nth-child(2) {{
                display: none !important;
            }}
            [data-testid="stDialog"] [data-testid="stHorizontalBlock"] > [data-testid="stColumn"],
            [data-testid="stDialog"] [data-testid="stHorizontalBlock"] > [data-testid="column"] {{
                flex: 1 1 0% !important;
                min-width: 0 !important;
            }}
        }}
        @media (prefers-reduced-motion: reduce) {{
            .winner {{ animation: none; }}
        }}
        </style>
        """
    ),
    unsafe_allow_html=True,
)


@st.cache_data(ttl=3600)
def load_plans():
    return get_plans(PLANS_SHEET_URL)


@st.cache_data(ttl=3600)
def load_settings():
    return get_settings(SETTINGS_SHEET_URL)


# --- עזרים להמרת ימים/שעות, הנחות, צבעי מפת חום וכוח קנייה ---
def _parse_range_set(expr: str, sep: str) -> set[int]:
    result = set()
    if not expr:
        return result
    for part in expr.split(sep):
        part = part.strip()
        if "-" in part:
            start, end = map(int, part.split("-", 1))
            result.update(range(start, end + 1))
        elif part.isdigit():
            result.add(int(part))
    return result


def _to_contiguous_ranges(hours_set: set[int]) -> list[tuple[int, int]]:
    if not hours_set:
        return []
    sorted_h = sorted(hours_set)
    ranges = []
    start = prev = sorted_h[0]
    for h in sorted_h[1:]:
        if h == prev + 1:
            prev = h
        else:
            ranges.append((start, prev + 1))
            start = prev = h
    ranges.append((start, prev + 1))
    return ranges


def _format_days_hebrew(days: set[int]) -> str:
    sorted_d = sorted(days)
    if sorted_d == [1, 2, 3, 4, 5, 6, 7]:
        return "כל ימות השבוע"
    if sorted_d == [1, 2, 3, 4, 5]:
        return "ימים א׳–ה׳"
    if sorted_d == [6, 7]:
        return "שישי–שבת"
    if len(sorted_d) == 1:
        return DAY_FULL[sorted_d[0]]
    if sorted_d == list(range(sorted_d[0], sorted_d[-1] + 1)):
        return f"ימים {DAY_SHORT[sorted_d[0]]}–{DAY_SHORT[sorted_d[-1]]}"
    return "ימים " + ", ".join(DAY_SHORT[d] for d in sorted_d)


def _format_hours_hebrew(hours_set: set[int]) -> str:
    if len(hours_set) == 24:
        return "כל שעות היממה"
    ranges = _to_contiguous_ranges(hours_set)
    if len(ranges) >= 2 and ranges[0][0] == 0 and ranges[-1][1] == 24:
        merged = (ranges[-1][0], ranges[0][1])
        ranges = [merged] + ranges[1:-1]
    return " ו-".join(f"{s:02d}:00–{e:02d}:00" for s, e in ranges)


def format_schedule_hebrew(plan) -> str:
    days_str = (plan.days or "").strip()
    hours_str = (plan.hours or "").strip()

    if not days_str and not hours_str:
        return "כל ימות השבוע, 24/7"

    day_to_hours: dict[int, set[int]] = {}
    if ":" in hours_str:
        for rule in hours_str.split(";"):
            rule = rule.strip()
            if not rule or ":" not in rule:
                continue
            d_part, h_part = rule.split(":", 1)
            d_set = _parse_range_set(d_part, ",")
            h_set = _parse_range_set(h_part, "&")
            for d in d_set:
                day_to_hours.setdefault(d, set()).update(h_set)
    else:
        d_set = _parse_range_set(days_str, ",") or set(range(1, 8))
        h_set = _parse_range_set(hours_str, "&") or set(range(24))
        for d in d_set:
            day_to_hours.setdefault(d, set()).update(h_set)

    if not day_to_hours:
        return "כל ימות השבוע, 24/7"

    if len(day_to_hours) == 7 and all(len(h) == 24 for h in day_to_hours.values()):
        return "כל ימות השבוע, 24/7"

    ordered_days = sorted(day_to_hours.keys())
    if len(ordered_days) >= 2 and ordered_days == list(range(ordered_days[0], ordered_days[-1] + 1)):
        first_ranges = _to_contiguous_ranges(day_to_hours[ordered_days[0]])
        last_ranges = _to_contiguous_ranges(day_to_hours[ordered_days[-1]])
        middle_full = all(len(day_to_hours[d]) == 24 for d in ordered_days[1:-1])
        if (
            middle_full
            and len(first_ranges) == 1
            and len(last_ranges) == 1
            and first_ranges[0][1] == 24
            and last_ranges[0][0] == 0
        ):
            start_h = first_ranges[0][0]
            end_h = last_ranges[0][1]
            if ordered_days == [6, 7]:
                return f"סופ״ש: משישי ב-{start_h:02d}:00 עד שבת ב-{end_h:02d}:00"
            return f"מ{DAY_FULL[ordered_days[0]]} ב-{start_h:02d}:00 עד {DAY_FULL[ordered_days[-1]]} ב-{end_h:02d}:00"

    grouped: dict[frozenset[int], set[int]] = {}
    for d in ordered_days:
        h_key = frozenset(day_to_hours[d])
        grouped.setdefault(h_key, set()).add(d)

    parts = []
    for h_key, d_group in grouped.items():
        d_text = _format_days_hebrew(d_group)
        h_text = _format_hours_hebrew(set(h_key))
        parts.append(f"{d_text}, {h_text}")

    return " | ".join(parts)


def format_discount(plan) -> str:
    if plan.plan_type == "tiered":
        return "הנחה מדורגת"
    pct = f"{plan.discount * 100:.1f}%".rstrip("0").rstrip(".")
    if plan.plan_type == "capped" and plan.params:
        return f"{pct} (עד ₪{plan.params}/חודש)"
    return f"{pct} הנחה"


def get_fun_purchase(annual_savings: float) -> str:
    if annual_savings <= 0:
        return "נראה שהתעריף הנוכחי שלך כבר קרוב לאופטימלי ⚡"
    if annual_savings < 300:
        cups = math.ceil(annual_savings / COFFEE_PRICE)
        return f"וואו! אתה יכול לקנות עם זה {cups} כוסות קפה ☕"
    if annual_savings < 400:
        return "וואו! אפשר לקנות עם זה עותק של GTA VI ביום ההשקה 🎮🔥"
    for limit, destination in FLIGHT_DESTINATIONS:
        if annual_savings < limit:
            return f"וואו! אפשר לטוס עם זה הלוך-חזור ל{destination}"
    return f"וואו! אפשר לטוס עם זה הלוך-חזור ל{FLIGHT_DESTINATIONS[-1][1]}"


def _heatmap_color(ratio: float) -> str:
    stops = HEATMAP_STOPS_DARK if IS_DARK else HEATMAP_STOPS_LIGHT
    r = max(0.0, min(1.0, ratio))
    for i in range(len(stops) - 1):
        p0, c0 = stops[i]
        p1, c1 = stops[i + 1]
        if r <= p1:
            t = (r - p0) / (p1 - p0) if p1 > p0 else 0.0
            rgb = tuple(round(c0[j] + (c1[j] - c0[j]) * t) for j in range(3))
            return f"rgb({rgb[0]}, {rgb[1]}, {rgb[2]})"
    last = stops[-1][1]
    return f"rgb({last[0]}, {last[1]}, {last[2]})"


def _season_note(plan, days_covered: int) -> str:
    if plan.plan_type in ("capped", "tiered") and days_covered < 330:
        return "החישוב ללא ניקוי עונתיות (תקרה/מדרגות עשויות להשתנות בעונות שיא)"
    return ""


def _prev_step():
    if st.session_state.guide_step > 0:
        st.session_state.guide_step -= 1


def _next_step():
    if st.session_state.guide_step < len(GUIDE_STEPS) - 1:
        st.session_state.guide_step += 1


# --- חלון המדריך (Modal) ---
@st.dialog("איך משיגים את נתוני הצריכה מחברת החשמל?", width="large")
def show_iec_guide():
    step_idx = st.session_state.guide_step
    step = GUIDE_STEPS[step_idx]

    st.progress((step_idx + 1) / len(GUIDE_STEPS))
    st.subheader(step["title"])

    if os.path.exists(step["image"]):
        st.image(step["image"], use_container_width=True)
    else:
        st.markdown(
            clean_html(
                f"""
                <div class="placeholder-img">
                    מקום לתמונה: <b>{step["image"]}</b><br>
                    (שמור את הקובץ בתיקיית assets והוא יופיע כאן אוטומטית)
                </div>
                """
            ),
            unsafe_allow_html=True,
        )

    st.write(step["text"])
    st.caption(f"שלב {step_idx + 1} מתוך {len(GUIDE_STEPS)}")

    col_prev, _, col_next = st.columns([2, 3, 2])
    with col_prev:
        st.button(
            "→ הקודם",
            on_click=_prev_step,
            disabled=(step_idx == 0),
            use_container_width=True,
        )
    with col_next:
        st.button(
            "הבא ←",
            on_click=_next_step,
            disabled=(step_idx == len(GUIDE_STEPS) - 1),
            use_container_width=True,
        )


# --- סרגל עליון: לוגו + שני כפתורי ניווט + כפתור מצב כהה/בהיר ---
def render_top_nav():
    brand_col, home_col, catalog_col, theme_col = st.columns(
        [5.4, 1.8, 1.8, 1.0], vertical_alignment="center"
    )
    with brand_col:
        st.markdown(
            clean_html(
                f"""
                <div class="brand-logo">
                    <span class="brand-icon">{BOLT_SVG}</span>
                    <span>מחשבון ספקי החשמל</span>
                </div>
                """
            ),
            unsafe_allow_html=True,
        )
    with home_col:
        if st.button(
            "חישוב חיסכון",
            key="nav_home",
            type="primary" if st.session_state.page == "home" else "secondary",
            use_container_width=True,
        ):
            st.session_state.page = "home"
            st.rerun()
    with catalog_col:
        if st.button(
            "כל התוכניות",
            key="nav_catalog",
            type="primary" if st.session_state.page == "catalog" else "secondary",
            use_container_width=True,
        ):
            st.session_state.page = "catalog"
            st.rerun()
    with theme_col:
        toggle_icon = "☀️" if st.session_state.dark_mode else "🌙"
        toggle_help = "מעבר למצב בהיר" if st.session_state.dark_mode else "מעבר למצב כהה"
        if st.button(toggle_icon, key="nav_theme", type="secondary", help=toggle_help, use_container_width=True):
            st.session_state.dark_mode = not st.session_state.dark_mode
            st.rerun()
    st.markdown('<div class="nav-divider"></div>', unsafe_allow_html=True)


# --- תצוגת 3 המסלולים המובילים ---
def render_top_three(top_3, days_covered: int):
    if not top_3:
        return

    best_savings, best_plan = top_3[0]
    req_html = ""
    if best_plan.membership_req:
        req_html = (
            f'<div class="req-note">'
            f"⚠️ שימו לב: ההנחה הזו מיועדת רק לחברי {html.escape(best_plan.membership_req)}"
            f"</div>"
        )
    season = _season_note(best_plan, days_covered)
    season_html = f'<div class="season-note">{season}</div>' if season else ""

    st.markdown(
        clean_html(
            f"""
            <div class="winner">
                <div>
                    <span class="w-tag">🏆 מקום 1 • הכי משתלם עבורכם</span>
                    <div class="w-prov">{html.escape(best_plan.provider)}</div>
                    <div class="w-name">{html.escape(best_plan.name)}</div>
                    {req_html}
                    {season_html}
                </div>
                <div class="w-num">
                    <div class="w-sum">₪{best_savings:,.0f}</div>
                    <div class="w-unit">חיסכון משוער בשנה</div>
                </div>
            </div>
            """
        ),
        unsafe_allow_html=True,
    )

    runners = []
    for rank, (savings, plan) in enumerate(top_3[1:], start=2):
        extra = ""
        if plan.membership_req:
            extra += (
                f'<div class="r-extra">'
                f'<span class="req-tag">⚠️ רק לחברי {html.escape(plan.membership_req)}</span>'
                f"</div>"
            )
        note = _season_note(plan, days_covered)
        if note:
            extra += f'<div class="r-name r-extra">{note}</div>'
        runners.append(
            f"""
            <div class="runner runner-{rank}">
                <div class="r-id">
                    <span class="r-rank r-rank-{rank}">{rank}</span>
                    <div>
                        <div class="r-prov">{html.escape(plan.provider)}</div>
                        <div class="r-name">{html.escape(plan.name)}</div>
                        {extra}
                    </div>
                </div>
                <div>
                    <div class="r-sum">₪{savings:,.0f}</div>
                    <div class="r-unit">חיסכון בשנה</div>
                </div>
            </div>
            """
        )
    if runners:
        st.markdown(clean_html(f'<div class="runners">{"".join(runners)}</div>'), unsafe_allow_html=True)


# --- מפת חום שבועית (נקייה, ללא סימון) ---
def render_heatmap(profile):
    values = {key: float(v) for key, v in profile.by_day_hour.items()}
    vmax = max(values.values(), default=0.0) or 1.0

    rows = []
    for d in range(1, 8):
        cells = []
        for h in range(24):
            v = values.get((d, h), 0.0)
            color = _heatmap_color(v / vmax)
            tip = f"{DAY_FULL[d]}, {h:02d}:00 — {v:,.1f} קוט״ש"
            cells.append(f'<i class="hm-c" style="background:{color}" title="{tip}"></i>')
        rows.append(f'<div class="hm-row">{"".join(cells)}<span class="hm-day">{DAY_SHORT[d]}</span></div>')

    axis = "".join(f"<span>{h:02d}</span>" if h % 3 == 0 else "<span></span>" for h in range(24))
    axis_row = f'<div class="hm-row hm-axis">{axis}<span class="hm-day"></span></div>'

    low_desc = "צפחה כהה" if IS_DARK else "תכלת בהיר"
    st.markdown(
        clean_html(
            f"""
            <div class="panel">
                <h3>📊 ככה נראה השבוע שלכם</h3>
                <p class="sub">כל משבצת מייצגת שעה ביום. מ{low_desc} (צריכה נמוכה) ועד צהוב זהוב (שעות שיא הצריכה).</p>
                <div class="mobile-scroll-hint">← החליקו לצד לצפייה בכל שעות היממה</div>
                <div class="hm-scroll">
                    <div class="hm">{"".join(rows)}{axis_row}</div>
                </div>
                <div class="hm-legend">
                    <span class="hm-scale">
                        <span>צריכה נמוכה</span>
                        <i class="hm-scale-bar"></i>
                        <span>צריכה גבוהה</span>
                    </span>
                </div>
            </div>
            """
        ),
        unsafe_allow_html=True,
    )


# --- כרטיס כוח הקנייה ---
def render_fun_purchase_box(best_savings: float):
    purchase_idea = get_fun_purchase(best_savings)
    st.markdown(
        clean_html(
            f"""
            <div class="fun-purchase-box">
                <div class="fun-purchase-title">
                    💡 עם חיסכון של ₪{best_savings:,.0f} בשנה (המקום הראשון):
                </div>
                <div class="fun-purchase-text">{purchase_idea}</div>
            </div>
            """
        ),
        unsafe_allow_html=True,
    )


# --- רשימת התוצאות המלאה (ללא עמודת הנחה) ---
def render_ranked_list(all_ranked):
    rows_html = []
    for rank, (savings, plan) in enumerate(all_ranked, start=1):
        pill_cls = f"rank-pill rank-pill-{rank}" if rank <= 3 else "rank-pill"
        provider = html.escape(plan.provider)
        name = html.escape(plan.name)
        req_html = (
            f'<span class="req-tag">{html.escape(plan.membership_req)}</span>'
            if plan.membership_req
            else '<span class="muted-text">ללא</span>'
        )
        notes_html = html.escape(plan.notes) if plan.notes else '<span class="muted-text">—</span>'

        rows_html.append(
            f"""
            <tr>
                <td><span class="{pill_cls}">{rank}</span></td>
                <td><b>{provider}</b></td>
                <td>{name}</td>
                <td class="savings-cell">₪{savings:,.0f}</td>
                <td>{req_html}</td>
                <td>{notes_html}</td>
            </tr>
            """
        )

    table_html = f"""
    <div class="ranked-wrapper">
        <div class="mobile-scroll-hint">← החליקו לצד לצפייה בכל העמודות</div>
        <table class="ranked-table">
            <thead>
                <tr>
                    <th>דירוג</th>
                    <th>חברה</th>
                    <th>שם תוכנית</th>
                    <th>חיסכון שנתי משוער</th>
                    <th>תנאי חברות</th>
                    <th>הערות</th>
                </tr>
            </thead>
            <tbody>
                {"".join(rows_html)}
            </tbody>
        </table>
    </div>
    """
    st.markdown(clean_html(table_html), unsafe_allow_html=True)


# --- מסך ראשי ---
def render_home_page(plans, settings):
    st.markdown(
        clean_html(
            """
            <div class="hero-box">
                <h1 class="hero-title">
                    גלו כמה תוכלו לחסוך <span class="hero-gradient">בחשבון החשמל</span>
                </h1>
                <p class="hero-subtitle">
                    העלו את קובץ נתוני הצריכה מחברת החשמל, ובתוך שניות נדרג עבורכם
                    את המסלולים הכי משתלמים עבורכם, וכמה תחסכו בכול אחד מהם.
                </p>
            </div>

            <div class="intro-grid">
                <div class="intro-card">
                    <div class="intro-head">💡 למה בכלל לעבור ספק?</div>
                    <p class="intro-body">
                        החשמל, התשתית והטיפול בתקלות (מוקד 103) נשארים בדיוק אותו דבר אצל חברת החשמל —
                        בלי טכנאי ובלי רגע של ניתוק. השינוי היחיד הוא הגוף ששולח את החשבון ומעניק לכם
                        הנחה קבועה או מוגדלת בשעות שמתאימות לכם.
                    </p>
                </div>
                <div class="intro-card">
                    <div class="intro-head">⏱️ מה צריך וכמה זמן זה לוקח?</div>
                    <p class="intro-body">
                        למסלולי שעות (ולהפקת קובץ הצריכה למחשבון) נדרש <b>מונה חכם</b> (למסלולי הנחה קבועה
                        אפשר לעבור גם עם מונה בסיסי). ההרשמה מול הספק לוקחת דקות אונליין, והמעבר נכנס לתוקף
                        ב-1 לחודש העוקב (או בחודש שאחריו אם הבקשה הוגשה בסוף החודש).
                    </p>
                </div>
                <div class="intro-card renters">
                    <div class="intro-head">🔑 שוכרים? גם אתם יכולים לעבור!</div>
                    <p class="intro-body">
                        אין צורך להיות בעלי הדירה ואין צורך באישור מבעל הבית. התנאי היחיד הוא שחשבון החשמל
                        יהיה רשום על שמכם בחברת החשמל (החלפת משלמים). כשתעזבו את הדירה, פשוט מעדכנים
                        את הספק והמונה חוזר אוטומטית — רק ודאו שהמסלול ללא התחייבות.
                    </p>
                </div>
            </div>

            <div class="intro-mobile">
                <details class="intro-acc">
                    <summary><span>💡 למה בכלל לעבור ספק?</span></summary>
                    <p class="intro-acc-body">
                        החשמל, התשתית והטיפול בתקלות (מוקד 103) נשארים בדיוק אותו דבר אצל חברת החשמל —
                        בלי טכנאי ובלי רגע של ניתוק. השינוי היחיד הוא הגוף ששולח את החשבון ומעניק לכם
                        הנחה קבועה או מוגדלת בשעות שמתאימות לכם.
                    </p>
                </details>
                <details class="intro-acc">
                    <summary><span>⏱️ מה צריך וכמה זמן זה לוקח?</span></summary>
                    <p class="intro-acc-body">
                        למסלולי שעות (ולהפקת קובץ הצריכה למחשבון) נדרש <b>מונה חכם</b> (למסלולי הנחה קבועה
                        אפשר לעבור גם עם מונה בסיסי). ההרשמה מול הספק לוקחת דקות אונליין, והמעבר נכנס לתוקף
                        ב-1 לחודש העוקב (או בחודש שאחריו אם הבקשה הוגשה בסוף החודש).
                    </p>
                </details>
                <details class="intro-acc renters">
                    <summary><span>🔑 שוכרים? גם אתם יכולים לעבור!</span></summary>
                    <p class="intro-acc-body">
                        אין צורך להיות בעלי הדירה ואין צורך באישור מבעל הבית. התנאי היחיד הוא שחשבון החשמל
                        יהיה רשום על שמכם בחברת החשמל (החלפת משלמים). כשתעזבו את הדירה, פשוט מעדכנים
                        את הספק והמונה חוזר אוטומטית — רק ודאו שהמסלול ללא התחייבות.
                    </p>
                </details>
            </div>
            """
        ),
        unsafe_allow_html=True,
    )

    _, center_col, _ = st.columns([1, 5.5, 1])
    with center_col:
        if st.button(
            "📘 לא בטוחים איך משיגים את המידע מחברת החשמל? ככה עושים את זה בפחות מ-2 דקות",
            type="tertiary",
            use_container_width=True,
        ):
            st.session_state.guide_step = 0
            show_iec_guide()

        uploaded_file = st.file_uploader(
            "העלו כאן את קובץ הצריכה מחברת החשמל",
            type=["csv", "xlsx", "xls"],
        )

        st.markdown(
            clean_html(
                """
                <div class="privacy-strip">
                    <div class="privacy-icon">🔒</div>
                    <div>
                        <b>אנחנו שומרים על הפרטיות שלכם:</b>
                        חוששים להעלות קובץ עם פרטים אישיים? אפשר למחוק לחלוטין את השורות הראשונות מהקובץ
                        (שם, כתובת ומספר חוזה) לפני ההעלאה — הקוד בנוי להתעלם מהן אוטומטית,
                        וכמובן אינו שומר את הקובץ או שום פרט אישי שלכם.
                    </div>
                </div>
                """
            ),
            unsafe_allow_html=True,
        )

    if uploaded_file is not None:
        file_key = f"{uploaded_file.name}_{uploaded_file.size}"
        if st.session_state.get("last_file_key") != file_key:
            with st.spinner("מנתחים את נתוני הצריכה שלכם..."):
                try:
                    profile = make_data(uploaded_file, settings["price_for_kwh"])
                except Exception as exc:
                    st.error(f"שגיאה בקריאת הקובץ: {type(exc).__name__}: {exc}")
                    return

                try:
                    all_ranked = get_top_plans(profile, plans, top_k=len(plans))
                except Exception as exc:
                    st.error(f"שגיאה בחישוב המסלולים: {type(exc).__name__}: {exc}")
                    return

            st.session_state.profile = profile
            st.session_state.all_ranked = all_ranked
            st.session_state.last_file_key = file_key
            st.session_state.show_all_results = False

    if "all_ranked" in st.session_state and "profile" in st.session_state:
        all_ranked = st.session_state.all_ranked
        profile = st.session_state.profile
        top_3 = all_ranked[:3]

        st.markdown(
            clean_html(
                f"""
                <div class="res-head">
                    <h2>🏆 שלושת המסלולים המשתלמים ביותר עבורכם</h2>
                    <span class="res-meta-pill">מבוסס על ניתוח {profile.days_covered} ימי צריכה בפועל</span>
                </div>
                """
            ),
            unsafe_allow_html=True,
        )

        render_top_three(top_3, profile.days_covered)
        render_heatmap(profile)

        if top_3:
            render_fun_purchase_box(top_3[0][0])

        # התעריף לקוט"ש למטה — בין כרטיס כוח הקנייה לכפתור הרשימה המלאה
        upd_str = html.escape(settings.get("last_update", ""))
        meta_txt = f"תעריף בסיס לחישוב: ₪{settings['price_for_kwh']} לקוט״ש" + (
            f" • עודכן {upd_str}" if upd_str else ""
        )
        st.markdown(
            clean_html(
                f"""
                <div class="bottom-tariff-wrap">
                    <div class="tariff-pill">
                        <span class="tariff-dot"></span>
                        <span>{meta_txt}</span>
                    </div>
                </div>
                """
            ),
            unsafe_allow_html=True,
        )

        _, btn_col, _ = st.columns([2, 2.2, 2])
        with btn_col:
            btn_label = (
                "הסתר את הרשימה המלאה"
                if st.session_state.show_all_results
                else "לרשימה המלאה של תוכניות"
            )
            if st.button(btn_label, use_container_width=True):
                st.session_state.show_all_results = not st.session_state.show_all_results
                st.rerun()

        if st.session_state.show_all_results:
            render_ranked_list(all_ranked)


# --- מסך קטלוג כל התוכניות ---
def render_catalog_page(plans):
    st.markdown(
        clean_html(
            """
            <div class="catalog-hero">
                <h1 class="catalog-title">כל תוכניות החשמל בשוק</h1>
                <p class="catalog-subtitle">
                    סקירה של כל הספקים, ההנחות ושעות הזכאות — ללא צורך בהעלאת קובץ.
                </p>
            </div>
            """
        ),
        unsafe_allow_html=True,
    )

    filter_col, _ = st.columns([2.2, 4])
    with filter_col:
        providers = ["כל החברות"] + sorted({p.provider for p in plans})
        selected_provider = st.selectbox("סינון לפי חברה:", providers)

    filtered_plans = (
        plans if selected_provider == "כל החברות" else [p for p in plans if p.provider == selected_provider]
    )

    cards_html = []
    for plan in filtered_plans:
        provider = html.escape(plan.provider)
        name = html.escape(plan.name)
        discount_txt = html.escape(format_discount(plan))
        schedule_txt = html.escape(format_schedule_hebrew(plan))

        req_html = (
            f'<div><span class="req-tag">⚠️ רק לחברי {html.escape(plan.membership_req)}</span></div>'
            if plan.membership_req
            else ""
        )
        notes_html = (
            f'<div class="catalog-notes">📝 {html.escape(plan.notes)}</div>'
            if plan.notes
            else ""
        )

        cards_html.append(
            f"""
            <div class="catalog-card">
                <div class="catalog-top">
                    <div>
                        <div class="catalog-provider">{provider}</div>
                        <div class="catalog-name">{name}</div>
                    </div>
                    <div class="discount-badge">{discount_txt}</div>
                </div>
                <div class="catalog-body">
                    <div class="schedule-row">🕒 <b>מתי ההנחה תקפה:</b> {schedule_txt}</div>
                    {req_html}
                    {notes_html}
                </div>
            </div>
            """
        )

    st.markdown(
        clean_html(f'<div class="catalog-grid">{"".join(cards_html)}</div>'),
        unsafe_allow_html=True,
    )


# --- הרצת האפליקציה ---
try:
    plans = load_plans()
    settings = load_settings()
except Exception as exc:
    st.error(f"שגיאה בטעינת הנתונים מהגיליון: {exc}")
    st.stop()

render_top_nav()

if st.session_state.page == "catalog":
    render_catalog_page(plans)
else:
    render_home_page(plans, settings)