import html
import math
import os
import streamlit as st
from main import get_plans, get_settings, make_data, get_top_plans

# --- הגדרות בסיס ---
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

LOCK_SVG = (
    '<svg viewBox="0 0 24 24" aria-hidden="true" width="18" height="18" fill="none" '
    'stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
    '<rect x="5" y="11" width="14" height="10" rx="2"/>'
    '<path d="M8 11V7a4 4 0 0 1 8 0v4"/>'
    "</svg>"
)


def _make_page_icon():
    """יוצר אייקון מותאם וחד ללשונית הדפדפן (במקום אימוג'י)."""
    try:
        from PIL import Image, ImageDraw

        size = 256
        img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)
        draw.rounded_rectangle([(8, 8), (size - 8, size - 8)], radius=56, fill="#102a43")
        bolt = [
            (142, 42),
            (72, 140),
            (124, 140),
            (110, 214),
            (184, 114),
            (132, 114),
        ]
        draw.polygon(bolt, fill="#38bdf8")
        resample = getattr(Image, "Resampling", Image).LANCZOS
        return img.resize((64, 64), resample)
    except Exception:
        return ":material/bolt:"


st.set_page_config(page_title="מחשבון חיסכון בחשמל", page_icon=_make_page_icon(), layout="wide")

# --- אתחול State ---
if "page" not in st.session_state:
    st.session_state.page = "home"
if "guide_step" not in st.session_state:
    st.session_state.guide_step = 0
if "show_all_results" not in st.session_state:
    st.session_state.show_all_results = False
if "dark_mode" not in st.session_state:
    st.session_state.dark_mode = False
if "catalog_view" not in st.session_state:
    st.session_state.catalog_view = "cards"


def clean_html(raw: str) -> str:
    """מסיר רווחים בתחילת שורות כדי ש-Markdown לא יפרש HTML כבלוק קוד."""
    return "\n".join(line.strip() for line in raw.splitlines() if line.strip())


# --- פלטת צבעים: מקטעים מלאים מקצה לקצה במצב יום (#E6F8FC ← #CAF0F8 ← #90E0EF ← #00B4D8), רקע אחיד במצב כהה ---
IS_DARK = st.session_state.dark_mode

if IS_DARK:
    THEME = {
        "color_scheme": "dark",
        "bg": "#0b1120",
        "zone_nav_bg": "transparent",
        "zone_hero_bg": "transparent",
        "zone_results_bg": "transparent",
        "zone_table_bg": "transparent",
        "zone_cat_filter_bg": "transparent",
        "zone_cat_results_bg": "transparent",
        "nav_border_bottom": "1px solid #263754",
        "text": "#f1f5f9",
        "text_body": "#cbd5e1",
        "text_muted": "#94a3b8",
        "hero_accent": "#38bdf8",
        "res_heading_color": "#f1f5f9",
        "cat_count_color": "#94a3b8",
        "surface": "#131f35",
        "surface_soft": "#1b2a46",
        "border": "#263754",
        "border_strong": "#3b527a",
        "card_shadow": "0 6px 18px rgba(0, 0, 0, 0.36)",
        "accent": "#2563eb",
        "accent_hover": "#1d4ed8",
        "btn_sec_bg": "#131f35",
        "btn_sec_hover": "#1b2a46",
        "btn_sec_border": "#334155",
        "theme_btn_bg": "#131f35",
        "theme_btn_hover": "#1b2a46",
        "theme_btn_border": "#334155",
        # כפתור המדריך: בהיר ונקי על הרקע הכהה עם פס תחתון לחיץ
        "guide_btn_bg": "#1e3a5f",
        "guide_btn_hover": "#254a7a",
        "guide_btn_border": "#38bdf8",
        "guide_btn_lip": "#0ea5e9",
        "guide_btn_text": "#f0f9ff",
        "guide_btn_underline": "rgba(240, 249, 255, 0.65)",
        "guide_btn_shadow": "0 6px 18px rgba(14, 165, 233, 0.25)",
        "upload_btn_bg": "#2563eb",
        "upload_btn_hover": "#1d4ed8",
        "upload_btn_text": "#ffffff",
        "runner3_accent": "#2dd4bf",
        "dropzone_bg": "#131f35",
        "dropzone_border": "#38bdf8",
        "savings_green": "#34d399",
        "hm_scale_grad": "linear-gradient(270deg, #1e293b 0%, #1d4ed8 28%, #14b8a6 55%, #facc15 80%, #f5b800 100%)",
        # כרטיס מנצח בזהב (#F9DC5C) עם ניגודיות חדה
        "winner_bg": "#F9DC5C",
        "winner_border": "#d9a91f",
        "winner_text": "#0f172a",
        "winner_sub": "#1e293b",
        "winner_tag_bg": "#0f172a",
        "winner_tag_text": "#F9DC5C",
        "winner_sum": "#065f46",
        "winner_req_bg": "rgba(15, 23, 42, 0.08)",
        "winner_req_border": "#92400e",
        "winner_req_text": "#78350f",
        "winner_season": "#334155",
        "winner_divider": "rgba(15, 23, 42, 0.18)",
        "fun_box_bg": "#152845",
        "fun_box_border": "#2f5385",
        "fun_box_accent": "#38bdf8",
        "fun_box_text": "#f1f5f9",
        "table_hover": "#1b2a46",
        "table_row_border": "#1e2e4a",
        "mobile_row_border": "#475c7a",
        "mobile_col_border": "#243654",
        "rank_pill_bg": "#1e2e4a",
        "rank_pill_text": "#cbd5e1",
        "rank_1_bg": "#1d4ed8",
        "rank_1_text": "#eff6ff",
        "rank_2_bg": "#183e66",
        "rank_2_text": "#7dd3fc",
        "rank_3_bg": "#134242",
        "rank_3_text": "#5eead4",
        "req_bg": "#2e2410",
        "req_text": "#fde68a",
        "req_border": "#d97706",
        "cat_top_bg": "#0d2240",
        "cat_name_color": "#cbd5e1",
        "cat_card_border": "#334b70",
        "schedule_bg": "#0f172a",
        "schedule_border": "#263754",
        "schedule_accent": "#38bdf8",
        "r_rank_2_bg": "#183e66",
        "r_rank_2_text": "#7dd3fc",
        "r_rank_3_bg": "#134242",
        "r_rank_3_text": "#5eead4",
        "dialog_bg": "#0f172a",
        "cb_bg": "#131f35",
        "cb_border": "#38bdf8",
        "cb_checked_bg": "#2563eb",
        "cb_checked_border": "#60a5fa",
        "cb_x_color": "#ffffff",
    }
else:
    THEME = {
        "color_scheme": "light",
        "bg": "#CAF0F8",
        # פלטת 4 אזורי היום
        "zone_nav_bg": "#E6F8FC",
        "zone_hero_bg": "#CAF0F8",
        "zone_results_bg": "#90E0EF",
        "zone_table_bg": "#00B4D8",
        "zone_cat_filter_bg": "#CAF0F8",
        "zone_cat_results_bg": "#90E0EF",
        "nav_border_bottom": "1px solid #bce8f4",
        # טקסט ומשטחים מותאמים לניגודיות גבוהה והפרדה ברורה
        "text": "#03045E",
        "text_body": "#0a2a4a",
        "text_muted": "#1f4e78",
        "hero_accent": "#0077B6",
        "res_heading_color": "#03045E",
        "cat_count_color": "#03045E",
        "surface": "#ffffff",
        "surface_soft": "#f1f9fc",
        "border": "#88cfe2",
        "border_strong": "#0077B6",
        "card_shadow": "0 5px 15px rgba(3, 4, 94, 0.10)",
        "accent": "#0077B6",
        "accent_hover": "#023e8a",
        "btn_sec_bg": "#ffffff",
        "btn_sec_hover": "#eff9fc",
        "btn_sec_border": "#7ac8de",
        "theme_btn_bg": "#ffffff",
        "theme_btn_hover": "#fff9db",
        "theme_btn_border": "#7ac8de",
        # כפתור המדריך: בהיר יותר (#90E0EF) עם פס תחתון תלת-ממדי ברור וקו תחתון לטקסט
        "guide_btn_bg": "#90E0EF",
        "guide_btn_hover": "#74d4e8",
        "guide_btn_border": "#0096C7",
        "guide_btn_lip": "#0077B6",
        "guide_btn_text": "#03045E",
        "guide_btn_underline": "rgba(3, 4, 94, 0.55)",
        "guide_btn_shadow": "0 5px 14px rgba(0, 119, 182, 0.18)",
        "upload_btn_bg": "#CAF0F8",
        "upload_btn_hover": "#90E0EF",
        "upload_btn_text": "#03045E",
        "runner3_accent": "#0f766e",
        "dropzone_bg": "#ffffff",
        "dropzone_border": "#0077B6",
        "savings_green": "#047857",
        "hm_scale_grad": "linear-gradient(270deg, #ebf5ff 0%, #93c5fd 28%, #5eead4 55%, #fde047 80%, #f5b800 100%)",
        # כרטיס מנצח בזהב (#F9DC5C) עם טקסט כהה חד וברור
        "winner_bg": "#F9DC5C",
        "winner_border": "#d4a619",
        "winner_text": "#03045E",
        "winner_sub": "#17325c",
        "winner_tag_bg": "#03045E",
        "winner_tag_text": "#F9DC5C",
        "winner_sum": "#065f46",
        "winner_req_bg": "rgba(3, 4, 94, 0.08)",
        "winner_req_border": "#92400e",
        "winner_req_text": "#78350f",
        "winner_season": "#2c466b",
        "winner_divider": "rgba(3, 4, 94, 0.18)",
        "fun_box_bg": "#ffffff",
        "fun_box_border": "#0077B6",
        "fun_box_accent": "#03045E",
        "fun_box_text": "#03045E",
        "table_hover": "#eef8fc",
        "table_row_border": "#d9ecf4",
        "mobile_row_border": "#5b8fb9",
        "mobile_col_border": "#d6e9f2",
        "rank_pill_bg": "#e6f4f9",
        "rank_pill_text": "#0a2a4a",
        "rank_1_bg": "#dbeafe",
        "rank_1_text": "#03045E",
        "rank_2_bg": "#e0f2fe",
        "rank_2_text": "#0077B6",
        "rank_3_bg": "#d5f5ef",
        "rank_3_text": "#0f766e",
        "req_bg": "#fef9e7",
        "req_text": "#8a5a00",
        "req_border": "#e0ba4c",
        # כרטיסיות "כל התוכניות" בהירות ואווריריות יותר במצב בהיר
        "cat_top_bg": "#0077B6",
        "cat_name_color": "#e0f4fa",
        "cat_card_border": "#68c2dc",
        "schedule_bg": "#eef8fc",
        "schedule_border": "#bde0ee",
        "schedule_accent": "#0077B6",
        "r_rank_2_bg": "#e0f2fe",
        "r_rank_2_text": "#0077B6",
        "r_rank_3_bg": "#d5f5ef",
        "r_rank_3_text": "#0f766e",
        "dialog_bg": "#ffffff",
        "cb_bg": "#ffffff",
        "cb_border": "#023e8a",
        "cb_checked_bg": "#0077B6",
        "cb_checked_border": "#03045E",
        "cb_x_color": "#ffffff",
    }

# המשך חלק של צבע התחתית של המסך במצב בהיר (לפי האזור האחרון שמוצג)
LIGHT_PAGE_BG_CSS = (
    ""
    if IS_DARK
    else """
        .stApp:has(.zone-hero),
        [data-testid="stAppViewContainer"]:has(.zone-hero) {
            background-color: #CAF0F8;
        }
        .stApp:has(.zone-table),
        [data-testid="stAppViewContainer"]:has(.zone-table) {
            background-color: #00B4D8;
        }
        .stApp:has(.zone-cat-results),
        [data-testid="stAppViewContainer"]:has(.zone-cat-results) {
            background-color: #90E0EF;
        }
    """
)

# --- עיצוב מלא: Suez One לכותרות + Assistant לטקסט + מקטעי רקע מלאים במצב יום ---
st.markdown(
    clean_html(
        f"""
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Assistant:wght@400;500;600;700;800&family=Suez+One&display=swap');

        /* --- הסתרת עוגני האזורים ותגיות הסטייל מזרימת ה-Flexbox --- */
        [data-testid="stElementContainer"]:has(.zone-marker),
        .element-container:has(.zone-marker),
        [data-testid="stElementContainer"]:has(style),
        .element-container:has(style) {{
            position: absolute !important;
            width: 0 !important;
            height: 0 !important;
            margin: 0 !important;
            padding: 0 !important;
            overflow: hidden !important;
            pointer-events: none !important;
        }}

        /* --- בסיס, פונט Assistant לטקסט, color-scheme ו-RTL --- */
        :root, html, body, .stApp,
        [data-testid="stAppViewContainer"],
        [data-testid="stMain"],
        [data-testid="stDialog"],
        [data-testid="stPopoverBody"],
        [data-testid="stSelectbox"],
        [data-baseweb="select"],
        [data-baseweb="popover"] {{
            color-scheme: {THEME["color_scheme"]} !important;
            direction: rtl !important;
            text-align: right !important;
            font-family: 'Assistant', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
            color: {THEME["text"]};
        }}
        /* --- יישור קו גורף: Assistant לכל טקסט באתר (טבלאות, כרטיסיות, תפריטים, div ו-b) --- */
        :where(.stApp, [data-testid="stDialog"], [data-baseweb="popover"]) :where(*:not([data-testid="stIconMaterial"])) {{
            font-family: 'Assistant', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif !important;
        }}

        /* --- פונט Suez One לכל הכותרות (גובר אוטומטית על הכלל הגורף) --- */
        h1, h2, h3,
        .hero-title, .hero-title span,
        .catalog-title,
        .intro-head,
        .intro-acc summary, .intro-acc summary span,
        .res-head h2,
        .panel h3,
        .w-prov,
        .r-prov,
        .catalog-provider,
        .privacy-strip b,
        [data-testid="stDialog"] h1,
        [data-testid="stDialog"] h2,
        [data-testid="stDialog"] h3 {{
            font-family: 'Suez One', Georgia, serif !important;
            font-weight: 400 !important;
            letter-spacing: 0 !important;
        }}

        [data-testid="stMarkdownContainer"],
        [data-testid="stMarkdownContainer"] p,
        [data-testid="stMarkdownContainer"] h1,
        [data-testid="stMarkdownContainer"] h2,
        [data-testid="stMarkdownContainer"] h3,
        [data-testid="stWidgetLabel"],
        [data-testid="stWidgetLabel"] p,
        [data-baseweb="select"] > div,
        [data-baseweb="popover"] li,
        [data-testid="stCheckbox"] label,
        [data-testid="stCheckbox"] p {{
            direction: rtl !important;
            text-align: right !important;
        }}
        [data-testid="stWidgetLabel"] p,
        [data-testid="stCheckbox"] p {{
            color: {THEME["text"]} !important;
            font-weight: 700 !important;
            font-size: 0.98rem !important;
        }}
        .stApp, [data-testid="stAppViewContainer"] {{
            background-color: {THEME["bg"]};
            overflow-x: hidden !important;
        }}
        {LIGHT_PAGE_BG_CSS}

        /* --- פריסה מלאה מקצה לקצה ללא שוליים חיצוניים בין אזורים --- */
        .block-container,
        [data-testid="stMainBlockContainer"] {{
            max-width: 100% !important;
            width: 100% !important;
            padding: 0 !important;
            margin: 0 !important;
        }}
        .block-container > [data-testid="stVerticalBlock"],
        .block-container > div > [data-testid="stVerticalBlock"],
        [data-testid="stMainBlockContainer"] > [data-testid="stVerticalBlock"],
        [data-testid="stMainBlockContainer"] > div > [data-testid="stVerticalBlock"] {{
            gap: 0 !important;
        }}
        [data-testid="stLayoutWrapper"]:has(.zone-marker),
        [data-testid="stVerticalBlockBorderWrapper"]:has(.zone-marker) {{
            margin: 0 !important;
            padding: 0 !important;
            width: 100% !important;
            border: none !important;
        }}
        [data-testid="stHorizontalBlock"] {{
            direction: rtl !important;
        }}
        #MainMenu, footer, header[data-testid="stHeader"] {{
            visibility: hidden;
            height: 0;
        }}

        /* --- אזורי הצבע הרצופים לרוחב כל האתר --- */
        [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .zone-nav),
        [data-testid="stVerticalBlock"]:has(> .element-container .zone-nav) {{
            width: 100% !important;
            box-sizing: border-box !important;
            background: {THEME["zone_nav_bg"]};
            border-bottom: {THEME["nav_border_bottom"]};
            padding-top: 12px !important;
            padding-bottom: 12px !important;
            padding-left: max(1.25rem, calc((100% - 1040px) / 2)) !important;
            padding-right: max(1.25rem, calc((100% - 1040px) / 2)) !important;
            gap: 0 !important;
        }}
        [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .zone-hero),
        [data-testid="stVerticalBlock"]:has(> .element-container .zone-hero) {{
            width: 100% !important;
            box-sizing: border-box !important;
            background: {THEME["zone_hero_bg"]};
            padding-top: 26px !important;
            padding-bottom: 36px !important;
            padding-left: max(1.25rem, calc((100% - 1040px) / 2)) !important;
            padding-right: max(1.25rem, calc((100% - 1040px) / 2)) !important;
            gap: 0.9rem !important;
        }}
        [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .zone-results),
        [data-testid="stVerticalBlock"]:has(> .element-container .zone-results) {{
            width: 100% !important;
            box-sizing: border-box !important;
            background: {THEME["zone_results_bg"]};
            padding-top: 32px !important;
            padding-bottom: 36px !important;
            padding-left: max(1.25rem, calc((100% - 1040px) / 2)) !important;
            padding-right: max(1.25rem, calc((100% - 1040px) / 2)) !important;
            gap: 0.9rem !important;
        }}
        [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .zone-table),
        [data-testid="stVerticalBlock"]:has(> .element-container .zone-table) {{
            width: 100% !important;
            box-sizing: border-box !important;
            background: {THEME["zone_table_bg"]};
            padding-top: 28px !important;
            padding-bottom: 48px !important;
            padding-left: max(1.25rem, calc((100% - 1040px) / 2)) !important;
            padding-right: max(1.25rem, calc((100% - 1040px) / 2)) !important;
            gap: 0.9rem !important;
        }}
        [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .zone-cat-filter),
        [data-testid="stVerticalBlock"]:has(> .element-container .zone-cat-filter) {{
            width: 100% !important;
            box-sizing: border-box !important;
            background: {THEME["zone_cat_filter_bg"]};
            padding-top: 26px !important;
            padding-bottom: 26px !important;
            padding-left: max(1.25rem, calc((100% - 1040px) / 2)) !important;
            padding-right: max(1.25rem, calc((100% - 1040px) / 2)) !important;
            gap: 0.85rem !important;
        }}
        [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .zone-cat-results),
        [data-testid="stVerticalBlock"]:has(> .element-container .zone-cat-results) {{
            width: 100% !important;
            box-sizing: border-box !important;
            background: {THEME["zone_cat_results_bg"]};
            padding-top: 24px !important;
            padding-bottom: 48px !important;
            padding-left: max(1.25rem, calc((100% - 1040px) / 2)) !important;
            padding-right: max(1.25rem, calc((100% - 1040px) / 2)) !important;
            gap: 0.85rem !important;
        }}

        /* --- כפתורים של Streamlit (ללא > כדי לתפוס גם כפתורים עטופים ב-tooltip) --- */
        .stButton button {{
            border-radius: 10px !important;
            font-weight: 700 !important;
            font-size: 0.98rem !important;
            padding: 0.48rem 1rem !important;
            transition: background-color 0.15s ease, border-color 0.15s ease, transform 0.12s ease !important;
            height: auto !important;
            min-height: 0 !important;
            line-height: 1.38 !important;
        }}
        .stButton button[kind="primary"],
        .stButton button[data-testid="stBaseButton-primary"],
        .stButton button[data-testid="baseButton-primary"] {{
            background-color: {THEME["accent"]} !important;
            background: {THEME["accent"]} !important;
            border: 1.5px solid {THEME["accent"]} !important;
            color: #ffffff !important;
        }}
        .stButton button[kind="primary"]:hover,
        .stButton button[data-testid="stBaseButton-primary"]:hover,
        .stButton button[data-testid="baseButton-primary"]:hover {{
            background-color: {THEME["accent_hover"]} !important;
            background: {THEME["accent_hover"]} !important;
            border-color: {THEME["accent_hover"]} !important;
        }}
        .stButton button[kind="secondary"],
        .stButton button[data-testid="stBaseButton-secondary"],
        .stButton button[data-testid="baseButton-secondary"] {{
            background-color: {THEME["btn_sec_bg"]} !important;
            background: {THEME["btn_sec_bg"]} !important;
            border: 1.5px solid {THEME["btn_sec_border"]} !important;
            color: {THEME["text"]} !important;
        }}
        .stButton button[kind="secondary"]:hover,
        .stButton button[data-testid="stBaseButton-secondary"]:hover,
        .stButton button[data-testid="baseButton-secondary"]:hover {{
            border-color: {THEME["accent"]} !important;
            background-color: {THEME["btn_sec_hover"]} !important;
            background: {THEME["btn_sec_hover"]} !important;
        }}

        /* --- כפתור יום/לילה: צבע בהיר/כהה מדויק גם במובייל ובמצבי focus/active --- */
        .st-key-nav_theme button,
        .st-key-nav_theme button:focus,
        .st-key-nav_theme button:focus-visible,
        .st-key-nav_theme button:active {{
            background-color: {THEME["theme_btn_bg"]} !important;
            background: {THEME["theme_btn_bg"]} !important;
            border: 1.5px solid {THEME["theme_btn_border"]} !important;
            color: {THEME["text"]} !important;
            box-shadow: 0 2px 6px rgba(3, 4, 94, 0.10) !important;
        }}
        .st-key-nav_theme button:hover {{
            background-color: {THEME["theme_btn_hover"]} !important;
            background: {THEME["theme_btn_hover"]} !important;
            border-color: {THEME["accent"]} !important;
        }}
        .st-key-nav_theme button,
        .st-key-nav_theme button * {{
            font-family: 'Apple Color Emoji', 'Segoe UI Emoji', 'Noto Color Emoji', 'Assistant', sans-serif !important;
            font-size: 1.08rem !important;
            line-height: 1.25 !important;
        }}

        /* --- כפתור מדריך בהיר מעל תיבת ההעלאה (כפתור לחיץ עם פס תחתון תלת-ממדי + 2 שורות מלאות) --- */
        .stButton button[kind="tertiary"],
        .stButton button[data-testid="stBaseButton-tertiary"],
        .stButton button[data-testid="baseButton-tertiary"] {{
            background-color: {THEME["guide_btn_bg"]} !important;
            background: {THEME["guide_btn_bg"]} !important;
            border: 1.5px solid {THEME["guide_btn_border"]} !important;
            border-bottom: 4px solid {THEME["guide_btn_lip"]} !important;
            color: {THEME["guide_btn_text"]} !important;
            font-weight: 700 !important;
            font-size: 1.05rem !important;
            line-height: 1.48 !important;
            border-radius: 12px !important;
            padding: 0.72rem 1.2rem !important;
            margin: 0 auto 12px auto !important;
            display: flex !important;
            align-items: center !important;
            justify-content: center !important;
            width: 100% !important;
            height: auto !important;
            min-height: 50px !important;
            text-align: center !important;
            cursor: pointer !important;
            white-space: normal !important;
            overflow: visible !important;
            text-overflow: clip !important;
            box-shadow: {THEME["guide_btn_shadow"]} !important;
            transition: background-color 0.15s ease, transform 0.12s ease, box-shadow 0.15s ease !important;
        }}
        .stButton button[kind="tertiary"] *,
        .stButton button[data-testid="stBaseButton-tertiary"] *,
        .stButton button[data-testid="baseButton-tertiary"] *,
        .stButton button[kind="tertiary"] p,
        .stButton button[data-testid="stBaseButton-tertiary"] p,
        .stButton button[data-testid="baseButton-tertiary"] p {{
            white-space: normal !important;
            overflow: visible !important;
            text-overflow: clip !important;
            word-break: normal !important;
            overflow-wrap: break-word !important;
            text-align: center !important;
            color: {THEME["guide_btn_text"]} !important;
            text-decoration: underline !important;
            text-underline-offset: 4px !important;
            font-size: inherit !important;
            text-decoration-thickness: 1px !important;
            text-decoration-color: {THEME["guide_btn_underline"]} !important;
            margin: 0 !important;
            line-height: 1.48 !important;
        }}
        .stButton button[kind="tertiary"]:hover,
        .stButton button[data-testid="stBaseButton-tertiary"]:hover,
        .stButton button[data-testid="baseButton-tertiary"]:hover {{
            background-color: {THEME["guide_btn_hover"]} !important;
            background: {THEME["guide_btn_hover"]} !important;
            transform: translateY(-1px) !important;
        }}
        .stButton button[kind="tertiary"]:active,
        .stButton button[data-testid="stBaseButton-tertiary"]:active,
        .stButton button[data-testid="baseButton-tertiary"]:active {{
            transform: translateY(2px) !important;
            border-bottom-width: 2px !important;
            box-shadow: 0 2px 6px rgba(3, 4, 94, 0.16) !important;
        }}

        /* --- ריבוע לחיץ עם X בפנים לכפתורי חברות מועדון (st.checkbox) --- */
        [data-testid="stCheckbox"] label[data-baseweb="checkbox"] {{
            direction: rtl !important;
            display: inline-flex !important;
            align-items: center !important;
            gap: 10px !important;
            cursor: pointer !important;
            padding: 6px 12px !important;
            background: {THEME["surface"]} !important;
            border: 1.5px solid {THEME["border"]} !important;
            border-radius: 10px !important;
            box-shadow: 0 2px 6px rgba(3, 4, 94, 0.08) !important;
            transition: border-color 0.15s ease !important;
        }}
        [data-testid="stCheckbox"] label[data-baseweb="checkbox"]:hover {{
            border-color: {THEME["cb_border"]} !important;
        }}
        [data-testid="stCheckbox"] label[data-baseweb="checkbox"] > span:first-of-type {{
            width: 22px !important;
            height: 22px !important;
            min-width: 22px !important;
            min-height: 22px !important;
            border-radius: 5px !important;
            background-color: {THEME["cb_bg"]} !important;
            background-image: none !important;
            border: 2px solid {THEME["cb_border"]} !important;
            display: inline-flex !important;
            align-items: center !important;
            justify-content: center !important;
            position: relative !important;
            box-shadow: none !important;
            flex-shrink: 0 !important;
            margin: 0 !important;
        }}
        [data-testid="stCheckbox"] label[data-baseweb="checkbox"] > span:first-of-type svg {{
            display: none !important;
        }}
        [data-testid="stCheckbox"] label[data-baseweb="checkbox"]:has(input:checked) > span:first-of-type {{
            background-color: {THEME["cb_checked_bg"]} !important;
            background-image: none !important;
            border-color: {THEME["cb_checked_border"]} !important;
        }}
        [data-testid="stCheckbox"] label[data-baseweb="checkbox"]:has(input:checked) > span:first-of-type::after {{
            content: "✕" !important;
            color: {THEME["cb_x_color"]} !important;
            font-family: 'Assistant', sans-serif !important;
            font-size: 14px !important;
            font-weight: 800 !important;
            line-height: 1 !important;
        }}

        /* --- Selectbox --- */
        [data-baseweb="select"] > div {{
            background-color: {THEME["surface"]} !important;
            border-color: {THEME["border_strong"]} !important;
            color: {THEME["text"]} !important;
            border-radius: 10px !important;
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

        /* --- כותרת ראשית --- */
        .hero-box {{
            text-align: center;
            max-width: 740px;
            margin: 0 auto 18px auto;
        }}
        .hero-title {{
            font-size: clamp(2rem, 4.4vw, 2.75rem);
            line-height: 1.2;
            color: {THEME["text"]};
            margin: 0 0 10px 0;
            text-align: center !important;
        }}
        .hero-accent {{
            color: {THEME["hero_accent"]};
        }}
        .hero-subtitle {{
            font-size: 1.1rem;
            font-weight: 600;
            color: {THEME["text_body"]};
            line-height: 1.6;
            margin: 0 auto;
            max-width: 650px;
            text-align: center !important;
        }}

        /* --- כרטיסיות סיפתח אחידות (דסקטופ פתוח, מובייל אקורדיון סגור) --- */
        .intro-grid {{
            display: grid;
            grid-template-columns: repeat(3, minmax(0, 1fr));
            gap: 16px;
            margin: 0 auto 20px auto;
            direction: rtl;
        }}
        .intro-card {{
            background: {THEME["surface"]};
            border: 1.5px solid {THEME["border"]};
            border-top: 4px solid {THEME["accent"]};
            border-radius: 12px;
            padding: 16px 18px;
            box-shadow: {THEME["card_shadow"]};
            text-align: right;
            direction: rtl;
        }}
        .intro-head {{
            font-size: 1.06rem;
            color: {THEME["text"]};
            margin-bottom: 8px;
        }}
        .intro-body {{
            font-size: 0.94rem;
            color: {THEME["text_body"]};
            line-height: 1.58;
            margin: 0;
        }}
        .intro-mobile {{
            display: none;
            flex-direction: column;
            gap: 9px;
            margin: 0 auto 14px auto;
            direction: rtl;
        }}
        .intro-acc {{
            background: {THEME["surface"]};
            border: 1.5px solid {THEME["border"]};
            border-right: 4px solid {THEME["accent"]};
            border-radius: 12px;
            overflow: hidden;
            box-shadow: {THEME["card_shadow"]};
            text-align: right;
            direction: rtl;
        }}
        .intro-acc summary {{
            list-style: none;
            cursor: pointer;
            padding: 11px 14px;
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 10px;
            font-size: 0.98rem;
            color: {THEME["text"]};
            user-select: none;
        }}
        .intro-acc summary::-webkit-details-marker {{ display: none; }}
        .intro-acc summary::after {{
            content: "▾";
            font-family: 'Assistant', sans-serif !important;
            font-size: 0.95rem;
            color: {THEME["text_muted"]};
            transition: transform 0.2s ease;
            flex-shrink: 0;
        }}
        .intro-acc[open] summary::after {{ transform: rotate(180deg); }}
        .intro-acc-body {{
            padding: 0 14px 12px 14px;
            font-size: 0.9rem;
            color: {THEME["text_body"]};
            line-height: 1.55;
            margin: 0;
        }}

        /* --- אזור העלאת הקובץ וכפתור Upload --- */
        [data-testid="stFileUploader"] label {{
            margin-bottom: 6px !important;
        }}
        [data-testid="stFileUploader"] label p {{
            font-family: 'Assistant', sans-serif !important;
            font-size: 1.05rem !important;
            font-weight: 700 !important;
            color: {THEME["text"]} !important;
        }}
        [data-testid="stFileUploaderDropzone"] {{
            background: {THEME["dropzone_bg"]} !important;
            border: 2px dashed {THEME["dropzone_border"]} !important;
            border-radius: 14px !important;
            padding: 24px 22px !important;
            box-shadow: {THEME["card_shadow"]} !important;
            transition: border-color 0.15s ease !important;
            direction: rtl !important;
            color: {THEME["text"]} !important;
        }}
        [data-testid="stFileUploaderDropzone"] small,
        [data-testid="stFileUploaderDropzone"] span,
        [data-testid="stFileUploaderFile"] {{
            color: {THEME["text_body"]} !important;
        }}
        [data-testid="stFileUploaderDropzone"]:hover {{
            border-color: {THEME["accent_hover"]} !important;
        }}
        [data-testid="stFileUploaderDropzone"] button {{
            background-color: {THEME["upload_btn_bg"]} !important;
            background: {THEME["upload_btn_bg"]} !important;
            color: {THEME["upload_btn_text"]} !important;
            border: 1.5px solid {THEME["dropzone_border"]} !important;
            border-radius: 8px !important;
            font-weight: 700 !important;
            padding: 0.45rem 1.15rem !important;
            transition: background-color 0.15s ease !important;
        }}
        [data-testid="stFileUploaderDropzone"] button *,
        [data-testid="stFileUploaderDropzone"] button span,
        [data-testid="stFileUploaderDropzone"] button svg {{
            color: {THEME["upload_btn_text"]} !important;
        }}
        [data-testid="stFileUploaderDropzone"] button:hover {{
            background-color: {THEME["upload_btn_hover"]} !important;
            background: {THEME["upload_btn_hover"]} !important;
        }}

        /* --- רצועת הפרטיות --- */
        .privacy-strip {{
            display: flex;
            align-items: flex-start;
            gap: 11px;
            background: {THEME["surface"]};
            border: 1.5px solid {THEME["border"]};
            border-radius: 12px;
            padding: 14px 18px;
            margin-top: 14px;
            color: {THEME["text_body"]};
            font-size: 0.94rem;
            line-height: 1.58;
            box-shadow: {THEME["card_shadow"]};
            text-align: right;
            direction: rtl;
        }}
        .privacy-strip b {{ color: {THEME["text"]}; font-weight: 700; }}
        .privacy-icon {{
            color: {THEME["accent"]};
            margin-top: 2px;
            flex-shrink: 0;
            display: inline-flex;
        }}

        /* --- כותרת אזור תוצאות --- */
        .res-head {{
            margin: 0 0 16px 0;
            display: flex;
            align-items: baseline;
            justify-content: space-between;
            gap: 12px;
            flex-wrap: wrap;
        }}
        .res-head h2 {{
            font-size: 1.72rem;
            color: {THEME["res_heading_color"]};
            margin: 0;
        }}
        .res-meta-pill {{
            background: {THEME["surface"]};
            border: 1.5px solid {THEME["border_strong"]};
            color: {THEME["text"]};
            font-size: 0.88rem;
            font-weight: 700;
            padding: 4px 12px;
            border-radius: 8px;
        }}

        /* --- תצוגת המנצח (זהב #F9DC5C) --- */
        .winner {{
            background: {THEME["winner_bg"]};
            color: {THEME["winner_text"]};
            border-radius: 14px;
            padding: 26px 30px;
            display: grid;
            grid-template-columns: 1.25fr 1fr;
            gap: 24px;
            align-items: center;
            border: 2px solid {THEME["winner_border"]};
            box-shadow: {THEME["card_shadow"]};
        }}
        .w-tag {{
            display: inline-block;
            background: {THEME["winner_tag_bg"]};
            color: {THEME["winner_tag_text"]};
            font-weight: 700;
            font-size: 0.84rem;
            padding: 4px 12px;
            border-radius: 6px;
            margin-bottom: 12px;
        }}
        .w-prov {{
            font-size: 2.05rem;
            line-height: 1.18;
            color: {THEME["winner_text"]};
        }}
        .w-name {{
            color: {THEME["winner_sub"]};
            font-size: 1.06rem;
            font-weight: 600;
            margin-top: 4px;
        }}
        .w-num {{ text-align: left; }}
        .w-sum {{
            font-weight: 800;
            line-height: 1;
            color: {THEME["winner_sum"]};
            font-size: clamp(2.6rem, 6.5vw, 3.9rem);
            direction: ltr;
            font-variant-numeric: tabular-nums;
            letter-spacing: -0.02em;
        }}
        .w-unit {{
            color: {THEME["winner_sub"]};
            font-size: 0.96rem;
            font-weight: 700;
            margin-top: 6px;
        }}
        .req-note {{
            margin-top: 12px;
            font-size: 0.9rem;
            font-weight: 700;
            line-height: 1.45;
            background: {THEME["winner_req_bg"]};
            border: 1.5px solid {THEME["winner_req_border"]};
            color: {THEME["winner_req_text"]};
            padding: 7px 11px;
            border-radius: 8px;
        }}
        .season-note {{
            margin-top: 10px;
            font-size: 0.84rem;
            font-weight: 600;
            color: {THEME["winner_season"]};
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
            border: 1.5px solid {THEME["border_strong"]};
            border-radius: 12px;
            padding: 18px 20px;
            display: flex;
            justify-content: space-between;
            align-items: center;
            gap: 14px;
            box-shadow: {THEME["card_shadow"]};
        }}
        .runner-2 {{ border-right: 4px solid {THEME["accent"]}; }}
        .runner-3 {{ border-right: 4px solid {THEME["runner3_accent"]}; }}
        .r-id {{ display: flex; align-items: center; gap: 12px; min-width: 0; }}
        .r-rank {{
            width: 36px;
            height: 36px;
            border-radius: 8px;
            display: inline-flex;
            align-items: center;
            justify-content: center;
            font-weight: 800;
            font-size: 1.15rem;
            flex-shrink: 0;
        }}
        .r-rank-2 {{ background: {THEME["r_rank_2_bg"]}; color: {THEME["r_rank_2_text"]}; }}
        .r-rank-3 {{ background: {THEME["r_rank_3_bg"]}; color: {THEME["r_rank_3_text"]}; }}
        .r-prov {{ font-size: 1.15rem; color: {THEME["text"]}; }}
        .r-name {{ font-size: 0.92rem; color: {THEME["text_body"]}; margin-top: 2px; }}
        .r-sum {{
            font-weight: 800;
            font-size: 1.65rem;
            color: {THEME["savings_green"]};
            line-height: 1;
            direction: ltr;
            font-variant-numeric: tabular-nums;
        }}
        .r-unit {{
            font-size: 0.82rem;
            font-weight: 600;
            color: {THEME["text_muted"]};
            margin-top: 4px;
            text-align: left;
        }}
        .r-extra {{ margin-top: 6px; }}

        /* --- קופסת כוח הקנייה (מעל מפת החום ומתחת ל-3 המקומות הראשונים) --- */
        .fun-purchase-box {{
            margin: 16px 0 0 0;
            background: {THEME["fun_box_bg"]};
            border: 1.5px solid {THEME["fun_box_border"]};
            border-right: 5px solid {THEME["fun_box_accent"]};
            border-radius: 12px;
            padding: 15px 20px;
            box-shadow: {THEME["card_shadow"]};
            text-align: center;
        }}
        .fun-purchase-text {{
            font-size: 1.24rem;
            color: {THEME["fun_box_text"]};
            font-weight: 700;
            line-height: 1.45;
            text-align: center !important;
        }}

        /* --- מפת חום שבועית --- */
        .panel {{
            background: {THEME["surface"]};
            border: 1.5px solid {THEME["border_strong"]};
            border-radius: 14px;
            padding: 22px 24px;
            margin-top: 16px;
            box-shadow: {THEME["card_shadow"]};
        }}
        .panel h3 {{
            font-size: 1.38rem;
            color: {THEME["text"]};
            margin: 0 0 4px 0;
        }}
        .panel .sub {{
            color: {THEME["text_body"]};
            font-size: 0.95rem;
            margin: 0 0 16px 0;
        }}
        .mobile-scroll-hint {{
            display: none;
            font-size: 0.82rem;
            font-weight: 600;
            color: {THEME["text_muted"]};
            margin: 0 0 8px 0;
            text-align: right;
        }}
        .hm-scroll {{ width: 100%; }}
        .hm {{ direction: ltr; display: flex; flex-direction: column; gap: 3px; }}
        .hm-row {{ display: flex; gap: 3px; align-items: center; }}
        .hm-c {{
            flex: 1;
            height: 22px;
            border-radius: 3px;
            display: block;
        }}
        .hm-day {{
            width: 34px;
            font-size: 0.84rem;
            font-weight: 700;
            color: {THEME["text_body"]};
            text-align: center;
            direction: rtl;
        }}
        .hm-axis span:not(.hm-day) {{
            flex: 1;
            font-size: 0.74rem;
            font-weight: 600;
            color: {THEME["text_muted"]};
            text-align: center;
            white-space: nowrap;
        }}
        .hm-legend {{
            display: flex;
            align-items: center;
            gap: 18px;
            flex-wrap: wrap;
            margin-top: 14px;
            font-size: 0.88rem;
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
            height: 10px;
            border-radius: 999px;
            background: {THEME["hm_scale_grad"]};
            border: 1px solid {THEME["border"]};
            display: inline-block;
        }}

        /* --- שורת התעריף (ללא תאריך עדכון) --- */
        .bottom-tariff-wrap {{
            display: flex;
            justify-content: center;
            margin: 0 0 12px 0;
        }}
        .tariff-pill {{
            display: inline-flex;
            align-items: center;
            gap: 8px;
            background: {THEME["surface"]};
            border: 1.5px solid {THEME["border_strong"]};
            border-radius: 10px;
            padding: 7px 16px;
            font-size: 0.94rem;
            font-weight: 700;
            color: {THEME["text"]};
            box-shadow: {THEME["card_shadow"]};
            font-variant-numeric: tabular-nums;
        }}

        /* --- טבלת דירוג מלאה + טבלת קטלוג --- */
        .ranked-wrapper {{
            background: {THEME["surface"]};
            border-radius: 12px;
            padding: 6px 18px 12px 18px;
            margin-top: 14px;
            border: 1.5px solid {THEME["border_strong"]};
            box-shadow: {THEME["card_shadow"]};
            overflow-x: auto;
            direction: rtl;
        }}
        .ranked-table {{
            width: 100%;
            border-collapse: collapse;
            direction: rtl;
            text-align: right;
            font-size: 0.98rem;
        }}
        .ranked-table th {{
            padding: 13px 12px;
            color: {THEME["text_muted"]};
            font-weight: 700;
            font-size: 0.88rem;
            border-bottom: 2px solid {THEME["border_strong"]};
            white-space: nowrap;
        }}
        .ranked-table td {{
            padding: 13px 12px;
            border-bottom: 1px solid {THEME["table_row_border"]};
            color: {THEME["text_body"]};
            vertical-align: middle;
        }}
        .ranked-table td b {{ color: {THEME["text"]}; font-weight: 700; }}
        .ranked-table tr:last-child td {{ border-bottom: none; }}
        .ranked-table tbody tr:hover {{ background-color: {THEME["table_hover"]}; }}
        .rank-pill {{
            display: inline-flex;
            align-items: center;
            justify-content: center;
            width: 28px;
            height: 28px;
            border-radius: 6px;
            font-weight: 700;
            font-size: 0.9rem;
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
            font-variant-numeric: tabular-nums;
        }}
        .req-tag {{
            display: inline-block;
            background: {THEME["req_bg"]};
            color: {THEME["req_text"]};
            border: 1px solid {THEME["req_border"]};
            border-radius: 6px;
            padding: 2px 9px;
            font-size: 0.84rem;
            font-weight: 700;
        }}
        .muted-text {{ color: {THEME["text_muted"]}; font-size: 0.9rem; }}

        /* --- עמוד קטלוג --- */
        .catalog-hero {{
            margin-bottom: 14px;
            text-align: right !important;
            direction: rtl !important;
        }}
        .catalog-title {{
            font-size: 2.05rem;
            color: {THEME["text"]};
            margin: 0 0 6px 0;
            text-align: right !important;
        }}
        .catalog-subtitle {{
            font-size: 1.04rem;
            font-weight: 600;
            color: {THEME["text_body"]};
            margin: 0;
            text-align: right !important;
        }}
        .filter-section-label {{
            font-size: 0.95rem;
            font-weight: 700;
            color: {THEME["text"]};
            margin: 8px 0 4px 0;
            text-align: right !important;
        }}
        .catalog-count {{
            font-size: 0.94rem;
            font-weight: 700;
            color: {THEME["cat_count_color"]};
            margin: 0 0 8px 0;
            text-align: right !important;
        }}
        .catalog-empty {{
            background: {THEME["surface"]};
            border: 1.5px solid {THEME["border_strong"]};
            border-radius: 12px;
            padding: 24px 20px;
            margin-top: 8px;
            text-align: center;
            color: {THEME["text"]};
            font-size: 1rem;
            font-weight: 600;
            box-shadow: {THEME["card_shadow"]};
        }}
        .catalog-grid {{
            display: grid;
            grid-template-columns: repeat(3, minmax(0, 1fr));
            gap: 18px;
            margin-top: 8px;
            direction: rtl;
        }}
        .catalog-card {{
            background: {THEME["surface"]};
            border: 1.5px solid {THEME["cat_card_border"]};
            border-radius: 14px;
            overflow: hidden;
            box-shadow: {THEME["card_shadow"]};
            display: flex;
            flex-direction: column;
            text-align: right !important;
            direction: rtl !important;
        }}
        .catalog-top {{
            background: {THEME["cat_top_bg"]};
            color: #ffffff;
            padding: 14px 16px;
            display: flex;
            justify-content: space-between;
            align-items: flex-start;
            gap: 10px;
            text-align: right !important;
            direction: rtl !important;
        }}
        .catalog-provider {{
            font-size: 1.12rem;
            color: #ffffff;
            text-align: right !important;
        }}
        .catalog-name {{
            font-size: 0.9rem;
            color: {THEME["cat_name_color"]};
            margin-top: 2px;
            text-align: right !important;
        }}
        .discount-badge {{
            background: #F9DC5C;
            color: #03045E;
            font-weight: 800;
            font-size: 0.82rem;
            padding: 3px 9px;
            border-radius: 6px;
            white-space: nowrap;
            flex-shrink: 0;
        }}
        .catalog-body {{
            padding: 14px 16px 16px 16px;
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
            border-right: 3px solid {THEME["schedule_accent"]};
            border-radius: 8px;
            padding: 8px 11px;
            font-size: 0.92rem;
            color: {THEME["text"]};
            line-height: 1.48;
            text-align: right !important;
        }}
        .catalog-notes {{
            font-size: 0.88rem;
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
            border: 1.5px dashed {THEME["border_strong"]};
            border-radius: 10px;
            padding: 40px 16px;
            text-align: center;
            color: {THEME["text_muted"]};
            background-color: {THEME["surface_soft"]};
            margin-bottom: 12px;
        }}
        [data-testid="stDialog"] img {{
            max-height: 360px;
            object-fit: contain;
            margin: 0 auto;
            border-radius: 8px;
            border: 1px solid {THEME["border"]};
        }}

        /* --- טאבלט --- */
        @media (max-width: 960px) {{
            .intro-grid {{ grid-template-columns: 1fr; }}
            .catalog-grid {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }}
        }}

        /* --- מובייל בלבד (לא משפיע על מסך מחשב) --- */
        @media (max-width: 720px) {{
            [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .zone-nav),
            [data-testid="stVerticalBlock"]:has(> .element-container .zone-nav) {{
                padding: 10px 14px !important;
            }}
            [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .zone-hero),
            [data-testid="stVerticalBlock"]:has(> .element-container .zone-hero),
            [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .zone-results),
            [data-testid="stVerticalBlock"]:has(> .element-container .zone-results),
            [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .zone-table),
            [data-testid="stVerticalBlock"]:has(> .element-container .zone-table),
            [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .zone-cat-filter),
            [data-testid="stVerticalBlock"]:has(> .element-container .zone-cat-filter),
            [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .zone-cat-results),
            [data-testid="stVerticalBlock"]:has(> .element-container .zone-cat-results) {{
                padding: 18px 14px 24px 14px !important;
            }}

            /* סרגל עליון במובייל: 3 הכפתורים בשורה אחת (ממוקד אך ורק ל-zone-nav) */
            [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .zone-nav) [data-testid="stHorizontalBlock"],
            [data-testid="stVerticalBlock"]:has(> .element-container .zone-nav) [data-testid="stHorizontalBlock"] {{
                display: flex !important;
                flex-direction: row !important;
                flex-wrap: nowrap !important;
                gap: 8px !important;
                align-items: center !important;
            }}
            [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .zone-nav) [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:nth-child(1),
            [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .zone-nav) [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:nth-child(2),
            [data-testid="stVerticalBlock"]:has(> .element-container .zone-nav) [data-testid="stHorizontalBlock"] > [data-testid="column"]:nth-child(1),
            [data-testid="stVerticalBlock"]:has(> .element-container .zone-nav) [data-testid="stHorizontalBlock"] > [data-testid="column"]:nth-child(2) {{
                flex: 1 1 0% !important;
                width: auto !important;
                min-width: 0 !important;
            }}
            [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .zone-nav) [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:nth-child(3),
            [data-testid="stVerticalBlock"]:has(> .element-container .zone-nav) [data-testid="stHorizontalBlock"] > [data-testid="column"]:nth-child(3) {{
                display: none !important;
            }}
            [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .zone-nav) [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:nth-child(4),
            [data-testid="stVerticalBlock"]:has(> .element-container .zone-nav) [data-testid="stHorizontalBlock"] > [data-testid="column"]:nth-child(4) {{
                flex: 0 0 48px !important;
                width: 48px !important;
                min-width: 48px !important;
            }}
            [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .zone-nav) .stButton button {{
                padding: 0.44rem 0.55rem !important;
                font-size: 0.88rem !important;
                white-space: nowrap !important;
            }}

            /* עמודות ריקות נעלמות במובייל כדי שתיבת ההעלאה והכפתורים ימלאו את כל הרוחב */
            [data-testid="stColumn"]:empty,
            [data-testid="column"]:empty {{
                display: none !important;
            }}

            /* כותרת + אקורדיוני סיפתח */
            .hero-box {{ margin: 0 auto 12px auto; }}
            .hero-title {{ font-size: 1.7rem; line-height: 1.2; margin-bottom: 8px; }}
            .hero-subtitle {{ font-size: 0.96rem; line-height: 1.5; }}
            .intro-grid {{ display: none !important; }}
            .intro-mobile {{ display: flex !important; }}

            /* כפתור מדריך מלבני דו-שורתי במובייל — ללא שלוש נקודות */
            .stButton button[kind="tertiary"],
            .stButton button[data-testid="stBaseButton-tertiary"],
            .stButton button[data-testid="baseButton-tertiary"] {{
                font-size: 1.05rem !important;
                line-height: 1.48 !important;
                padding: 0.72rem 0.9rem !important;
                border-radius: 12px !important;
            }}
            [data-testid="stFileUploaderDropzone"] {{
                padding: 16px 14px !important;
                border-radius: 12px !important;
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
            .privacy-strip {{ padding: 12px 14px; font-size: 0.9rem; }}

            /* תוצאות + 3 מובילים */
            .res-head {{ margin: 0 0 12px 0; }}
            .res-head h2 {{ font-size: 1.42rem; }}
            .res-meta-pill {{ font-size: 0.82rem; }}
            .winner {{
                grid-template-columns: 1fr;
                padding: 20px 18px;
                gap: 14px;
            }}
            .w-prov {{ font-size: 1.65rem; }}
            .w-name {{ font-size: 0.98rem; }}
            .w-num {{
                text-align: right;
                padding-top: 12px;
                border-top: 1px solid {THEME["winner_divider"]};
            }}
            .w-sum {{ font-size: 2.5rem; }}
            .w-unit {{ font-size: 0.88rem; }}

            .runners {{ grid-template-columns: 1fr; gap: 12px; margin-top: 12px; }}
            .runner {{ padding: 14px 16px; flex-wrap: wrap; }}
            .r-rank {{ width: 32px; height: 32px; font-size: 1.05rem; }}
            .r-prov {{ font-size: 1.08rem; }}
            .r-name {{ font-size: 0.88rem; }}
            .r-sum {{ font-size: 1.48rem; }}
            .r-unit {{ font-size: 0.78rem; }}

            /* כוח קנייה */
            .fun-purchase-box {{ padding: 13px 14px; margin-top: 12px; }}
            .fun-purchase-text {{ font-size: 1.1rem; }}

            /* מפת חום */
            .panel {{ padding: 16px 14px; margin-top: 14px; }}
            .panel h3 {{ font-size: 1.24rem; }}
            .panel .sub {{ font-size: 0.88rem; margin-bottom: 10px; }}
            .mobile-scroll-hint {{ display: block; }}
            .hm-scroll {{
                overflow-x: auto;
                -webkit-overflow-scrolling: touch;
                padding-bottom: 6px;
            }}
            .hm {{ min-width: 500px; }}
            .hm-c {{ height: 20px; }}
            .hm-axis span:not(.hm-day) {{ font-size: 0.7rem; }}
            .hm-legend {{ gap: 12px; font-size: 0.82rem; margin-top: 10px; }}

            /* תעריף */
            .tariff-pill {{ font-size: 0.84rem; padding: 6px 12px; }}

            /* טבלה במובייל: קווים אופקיים עבים בין שורות, קווים אנכיים דקים בין עמודות */
            .ranked-wrapper {{
                padding: 6px 8px 10px 8px;
                border-radius: 10px;
                -webkit-overflow-scrolling: touch;
            }}
            .ranked-table {{
                min-width: 540px;
                font-size: 0.9rem;
                border-collapse: collapse;
            }}
            .ranked-table th,
            .ranked-table td {{
                padding: 11px 9px;
                border-left: 1px solid {THEME["mobile_col_border"]} !important;
            }}
            .ranked-table th:last-child,
            .ranked-table td:last-child {{
                border-left: none !important;
            }}
            .ranked-table thead tr th {{
                border-bottom: 2.5px solid {THEME["mobile_row_border"]} !important;
            }}
            .ranked-table tbody tr td {{
                border-bottom: 2.5px solid {THEME["mobile_row_border"]} !important;
            }}
            .ranked-table tbody tr:last-child td {{
                border-bottom: none !important;
            }}

            /* עמוד קטלוג */
            .catalog-hero {{ margin-bottom: 12px; }}
            .catalog-title {{ font-size: 1.65rem; }}
            .catalog-subtitle {{ font-size: 0.94rem; }}
            .catalog-grid {{ grid-template-columns: 1fr; gap: 14px; }}
            .catalog-top {{ flex-wrap: wrap; padding: 13px 15px; }}
            .catalog-body {{ padding: 13px 15px 15px 15px; }}

            /* חלון מדריך: כפתורי הקודם/הבא זה לצד זה */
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
        return "נראה שהתעריף הנוכחי שלך כבר קרוב לאופטימלי"
    if annual_savings < 300:
        cups = math.ceil(annual_savings / COFFEE_PRICE)
        return f"וואו! אתה יכול לקנות עם זה {cups} כוסות קפה ☕"
    if annual_savings < 400:
        return "וואו! אפשר לקנות עם זה עותק של GTA VI ביום ההשקה 🎮"
    for limit, destination in FLIGHT_DESTINATIONS:
        if annual_savings < limit:
            return f"וואו! אפשר לטוס עם זה הלוך-חזור ל{destination}"
    return f"וואו! אפשר לטוס עם זה הלוך-חזור ל{FLIGHT_DESTINATIONS[-1][1]}"


def _clean_membership(val) -> str:
    if not val:
        return ""
    s = str(val).strip()
    return "" if s.lower() == "nan" else s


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


# --- אזור 1 (#E6F8FC במצב יום): סרגל ניווט עליון ---
def render_top_nav():
    with st.container():
        st.markdown('<div class="zone-marker zone-nav"></div>', unsafe_allow_html=True)
        home_col, catalog_col, _, theme_col = st.columns(
            [1.9, 1.9, 4.6, 0.8], vertical_alignment="center"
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
            toggle_icon = "🌙" if st.session_state.dark_mode else "☀️"
            toggle_help = (
                "מצב לילה (לחצו למעבר למצב יום)"
                if st.session_state.dark_mode
                else "מצב יום (לחצו למעבר למצב לילה)"
            )
            if st.button(
                toggle_icon,
                key="nav_theme",
                type="secondary",
                help=toggle_help,
                use_container_width=True,
            ):
                st.session_state.dark_mode = not st.session_state.dark_mode
                st.rerun()


# --- תצוגת 3 המסלולים המובילים ---
def render_top_three(top_3, days_covered: int):
    if not top_3:
        return

    best_savings, best_plan = top_3[0]
    req_str = _clean_membership(best_plan.membership_req)
    req_html = (
        f'<div class="req-note">שימו לב: ההנחה מיועדת לחברי {html.escape(req_str)} בלבד</div>'
        if req_str
        else ""
    )
    season = _season_note(best_plan, days_covered)
    season_html = f'<div class="season-note">{season}</div>' if season else ""

    st.markdown(
        clean_html(
            f"""
            <div class="winner">
                <div>
                    <span class="w-tag">מקום 1 • הכי משתלם</span>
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
        plan_req = _clean_membership(plan.membership_req)
        if plan_req:
            extra += (
                f'<div class="r-extra">'
                f'<span class="req-tag">לחברי {html.escape(plan_req)} בלבד</span>'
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


# --- כרטיס כוח הקנייה (שורה אחת בלבד, מעל מפת החום) ---
def render_fun_purchase_box(best_savings: float):
    purchase_idea = get_fun_purchase(best_savings)
    st.markdown(
        clean_html(
            f"""
            <div class="fun-purchase-box">
                <div class="fun-purchase-text">{purchase_idea}</div>
            </div>
            """
        ),
        unsafe_allow_html=True,
    )


# --- מפת חום שבועית ---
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
                <h3>ככה נראה השבוע שלכם</h3>
                <p class="sub">כל משבצת מייצגת שעה ביום — מ{low_desc} (צריכה נמוכה) ועד צהוב זהוב (שעות השיא).</p>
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


# --- רשימת התוצאות המלאה ---
def render_ranked_list(all_ranked):
    rows_html = []
    for rank, (savings, plan) in enumerate(all_ranked, start=1):
        pill_cls = f"rank-pill rank-pill-{rank}" if rank <= 3 else "rank-pill"
        provider = html.escape(plan.provider)
        name = html.escape(plan.name)
        req_str = _clean_membership(plan.membership_req)
        req_html = (
            f'<span class="req-tag">{html.escape(req_str)}</span>'
            if req_str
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
    # אזור 2 (#CAF0F8 במצב יום): כותרת, מידע והעלאת הקובץ
    with st.container():
        st.markdown('<div class="zone-marker zone-hero"></div>', unsafe_allow_html=True)
        st.markdown(
            clean_html(
                """
                <div class="hero-box">
                    <h1 class="hero-title">
                        כמה אפשר לחסוך <span class="hero-accent">בחשבון החשמל?</span>
                    </h1>
                    <p class="hero-subtitle">
                        העלו את קובץ נתוני הצריכה מחברת החשמל, ובתוך שניות נדרג עבורכם
                        את המסלולים הכי משתלמים עבורכם, וכמה תחסכו בכול אחד מהם.
                    </p>
                </div>

                <div class="intro-grid">
                    <div class="intro-card">
                        <div class="intro-head">למה בכלל לעבור ספק?</div>
                        <p class="intro-body">
                            החשמל, התשתית והטיפול בתקלות (מוקד 103) נשארים בדיוק אותו דבר אצל חברת החשמל —
                            בלי טכנאי ובלי רגע של ניתוק. השינוי היחיד הוא הגוף ששולח את החשבון ומעניק לכם
                            הנחה קבועה או מוגדלת בשעות שמתאימות לכם.
                        </p>
                    </div>
                    <div class="intro-card">
                        <div class="intro-head">מה צריך וכמה זמן זה לוקח?</div>
                        <p class="intro-body">
                            למסלולי שעות (ולהפקת קובץ הצריכה למחשבון) נדרש <b>מונה חכם</b> (למסלולי הנחה קבועה
                            אפשר לעבור גם עם מונה בסיסי). ההרשמה מול הספק לוקחת דקות אונליין, והמעבר נכנס לתוקף
                            ב-1 לחודש העוקב (או בחודש שאחריו אם הבקשה הוגשה בסוף החודש).
                        </p>
                    </div>
                    <div class="intro-card">
                        <div class="intro-head">שוכרים? גם אתם יכולים לעבור</div>
                        <p class="intro-body">
                            אין צורך להיות בעלי הדירה ואין צורך באישור מבעל הבית. התנאי היחיד הוא שחשבון החשמל
                            יהיה רשום על שמכם בחברת החשמל (החלפת משלמים). כשתעזבו את הדירה, פשוט מעדכנים
                            את הספק והמונה חוזר אוטומטית — רק ודאו שהמסלול ללא התחייבות.
                        </p>
                    </div>
                </div>

                <div class="intro-mobile">
                    <details class="intro-acc">
                        <summary><span>למה בכלל לעבור ספק?</span></summary>
                        <p class="intro-acc-body">
                            החשמל, התשתית והטיפול בתקלות (מוקד 103) נשארים בדיוק אותו דבר אצל חברת החשמל —
                            בלי טכנאי ובלי רגע של ניתוק. השינוי היחיד הוא הגוף ששולח את החשבון ומעניק לכם
                            הנחה קבועה או מוגדלת בשעות שמתאימות לכם.
                        </p>
                    </details>
                    <details class="intro-acc">
                        <summary><span>מה צריך וכמה זמן זה לוקח?</span></summary>
                        <p class="intro-acc-body">
                            למסלולי שעות (ולהפקת קובץ הצריכה למחשבון) נדרש <b>מונה חכם</b> (למסלולי הנחה קבועה
                            אפשר לעבור גם עם מונה בסיסי). ההרשמה מול הספק לוקחת דקות אונליין, והמעבר נכנס לתוקף
                            ב-1 לחודש העוקב (או בחודש שאחריו אם הבקשה הוגשה בסוף החודש).
                        </p>
                    </details>
                    <details class="intro-acc">
                        <summary><span>שוכרים? גם אתם יכולים לעבור</span></summary>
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

        _, center_col, _ = st.columns([0.9, 5.8, 0.9])
        with center_col:
            if st.button(
                "לא בטוחים איך מוציאים את הקובץ מחברת החשמל? למדריך לחצו כאן ←",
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
                    f"""
                    <div class="privacy-strip">
                        <span class="privacy-icon">{LOCK_SVG}</span>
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

        # אזור 3 (#90E0EF במצב יום): 3 המקומות הראשונים + כוח קנייה + Heatmap
        with st.container():
            st.markdown('<div class="zone-marker zone-results"></div>', unsafe_allow_html=True)
            st.markdown(
                clean_html(
                    f"""
                    <div class="res-head">
                        <h2>שלושת המסלולים המשתלמים ביותר עבורכם</h2>
                        <span class="res-meta-pill">מבוסס על {profile.days_covered} ימי צריכה בפועל</span>
                    </div>
                    """
                ),
                unsafe_allow_html=True,
            )

            render_top_three(top_3, profile.days_covered)

            st.markdown(
                clean_html(
                    f"""
                    <div style="margin-top: 10px; font-size: 0.9rem; font-weight: 600; color: {THEME['text_body']}; line-height: 1.5; text-align: right;">
                        * הסכומים המוצגים הם הערכה שנתית משוערת לצורכי השוואה בלבד ואינם מהווים התחייבות (ההנחה חלה על רכיב הצריכה בלבד; יש לבדוק את תנאי המסלול המלאים מול הספק לפני ההצטרפות).
                    </div>
                    """
                ),
                unsafe_allow_html=True,
            )
            if top_3:
                render_fun_purchase_box(top_3[0][0])

            render_heatmap(profile)

        # אזור 4 (#00B4D8 במצב יום): תעריף + כפתור וטבלת כל המסלולים לפי הנחה
        with st.container():
            st.markdown('<div class="zone-marker zone-table"></div>', unsafe_allow_html=True)
            st.markdown(
                clean_html(
                    f"""
                    <div class="bottom-tariff-wrap">
                        <div class="tariff-pill">
                            תעריף בסיס לחישוב: ₪{settings['price_for_kwh']} לקוט״ש
                        </div>
                    </div>
                    """
                ),
                unsafe_allow_html=True,
            )

            _, btn_col, _ = st.columns([2, 2.4, 2])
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


# --- טבלת הקטלוג (לתצוגת שורות) ---
def render_catalog_table(filtered_plans):
    rows_html = []
    for plan in filtered_plans:
        provider = html.escape(plan.provider)
        name = html.escape(plan.name)
        discount_txt = html.escape(format_discount(plan))
        schedule_txt = html.escape(format_schedule_hebrew(plan))
        req_str = _clean_membership(plan.membership_req)
        req_html = (
            f'<span class="req-tag">{html.escape(req_str)}</span>'
            if req_str
            else '<span class="muted-text">ללא</span>'
        )
        notes_html = html.escape(plan.notes) if plan.notes else '<span class="muted-text">—</span>'

        rows_html.append(
            f"""
            <tr>
                <td><b>{provider}</b></td>
                <td>{name}</td>
                <td class="savings-cell">{discount_txt}</td>
                <td>{schedule_txt}</td>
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
                    <th>חברה</th>
                    <th>שם תוכנית</th>
                    <th>הנחה</th>
                    <th>מתי ההנחה תקפה</th>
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


# --- מסך קטלוג כל התוכניות (אזור 2 #CAF0F8 + אזור 3 #90E0EF במצב יום) ---
def render_catalog_page(plans):
    with st.container():
        st.markdown('<div class="zone-marker zone-cat-filter"></div>', unsafe_allow_html=True)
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

        filter_col, _, view_cards_col, view_table_col = st.columns(
            [2.6, 1.4, 1.1, 1.1], vertical_alignment="bottom"
        )
        with filter_col:
            providers = ["כל החברות"] + sorted({p.provider for p in plans})
            selected_provider = st.selectbox("סינון לפי חברה:", providers)
        with view_cards_col:
            if st.button(
                "כרטיסיות",
                key="view_cards",
                type="primary" if st.session_state.catalog_view == "cards" else "secondary",
                use_container_width=True,
            ):
                st.session_state.catalog_view = "cards"
                st.rerun()
        with view_table_col:
            if st.button(
                "טבלה",
                key="view_table",
                type="primary" if st.session_state.catalog_view == "table" else "secondary",
                use_container_width=True,
            ):
                st.session_state.catalog_view = "table"
                st.rerun()

        memberships = sorted(
            {_clean_membership(p.membership_req) for p in plans if _clean_membership(p.membership_req)}
        )
        allowed_memberships = set()
        if memberships:
            st.markdown(
                '<div class="filter-section-label">מסלולים בלעדיים ללקוחות קיימים (סמנו אם אתם חברים כדי להציג גם אותם):</div>',
                unsafe_allow_html=True,
            )
            cb_cols = st.columns(min(len(memberships), 4))
            for idx, member_name in enumerate(memberships):
                with cb_cols[idx % len(cb_cols)]:
                    is_member = st.checkbox(
                        f"חבר/לקוח {member_name}",
                        key=f"member_cb_{idx}",
                        value=False,
                    )
                    if is_member:
                        allowed_memberships.add(member_name)

    filtered_plans = [
        p
        for p in plans
        if (selected_provider == "כל החברות" or p.provider == selected_provider)
        and (
            not _clean_membership(p.membership_req)
            or _clean_membership(p.membership_req) in allowed_memberships
        )
    ]

    with st.container():
        st.markdown('<div class="zone-marker zone-cat-results"></div>', unsafe_allow_html=True)
        st.markdown(
            f'<div class="catalog-count">מציג {len(filtered_plans)} מתוך {len(plans)} מסלולים</div>',
            unsafe_allow_html=True,
        )

        if not filtered_plans:
            st.markdown(
                clean_html(
                    """
                    <div class="catalog-empty">
                        לא נמצאו תוכניות תואמות לסינון הנוכחי. אם מדובר במסלול בלעדי ללקוחות מועדון,
                        סמנו את תיבת הסימון המתאימה למעלה.
                    </div>
                    """
                ),
                unsafe_allow_html=True,
            )
            return

        if st.session_state.catalog_view == "table":
            render_catalog_table(filtered_plans)
            return

        cards_html = []
        for plan in filtered_plans:
            provider = html.escape(plan.provider)
            name = html.escape(plan.name)
            discount_txt = html.escape(format_discount(plan))
            schedule_txt = html.escape(format_schedule_hebrew(plan))
            req_str = _clean_membership(plan.membership_req)

            req_html = (
                f'<div><span class="req-tag">לחברי {html.escape(req_str)} בלבד</span></div>'
                if req_str
                else ""
            )
            notes_html = (
                f'<div class="catalog-notes">{html.escape(plan.notes)}</div>'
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
                        <div class="schedule-row"><b>מתי ההנחה תקפה:</b> {schedule_txt}</div>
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