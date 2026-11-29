"""Login and create-account screen for UPI Shield.

Soft light-blue glass look, shield logo, everything inside one card,
with a background of soft spheres and rings.
Used by app/streamlit_app.py before the main app is shown.
"""
import hmac

import streamlit as st

from src import db

# ----------------------------------------------------------------- icons
_SVG_OPEN = ("<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' "
             "stroke='%232b3f86' stroke-width='1.8' stroke-linecap='round' stroke-linejoin='round'>")
ICON_USER = _SVG_OPEN + "<circle cx='12' cy='8' r='4'/><path d='M4 21c0-4.4 3.6-7 8-7s8 2.6 8 7'/></svg>"
ICON_MAIL = _SVG_OPEN + "<rect x='3' y='5' width='18' height='14' rx='3'/><path d='m4 7.5 8 5.5 8-5.5'/></svg>"
ICON_LOCK = (_SVG_OPEN + "<rect x='5' y='11' width='14' height='10' rx='2.5'/>"
             "<path d='M8 11V8a4 4 0 0 1 8 0v3'/>"
             "<circle cx='12' cy='16' r='1.2' fill='%232b3f86' stroke='none'/></svg>")

# widget key -> icon shown inside the field
FIELD_ICONS = {
    "login_email": ICON_MAIL,
    "login_pw": ICON_LOCK,
    "su_name": ICON_USER,
    "su_email": ICON_MAIL,
    "su_pw1": ICON_LOCK,
    "su_pw2": ICON_LOCK,
    "su_code": ICON_LOCK,
}

# ----------------------------------------------------------------- logo
LOGO_HTML = (
    '<div class="us-logo-wrap"><div class="us-logo-tile">'
    '<svg class="us-shield" viewBox="0 0 100 112" xmlns="http://www.w3.org/2000/svg">'
    '<defs>'
    '<linearGradient id="usOuter" x1="0" y1="0" x2="1" y2="1">'
    '<stop offset="0" stop-color="#8db6ff"/><stop offset="0.55" stop-color="#2f66ff"/>'
    '<stop offset="1" stop-color="#1a3fd1"/></linearGradient>'
    '<linearGradient id="usInner" x1="0" y1="0" x2="0" y2="1">'
    '<stop offset="0" stop-color="#b5ceff"/><stop offset="0.45" stop-color="#4a7dff"/>'
    '<stop offset="1" stop-color="#1c44d6"/></linearGradient>'
    '<linearGradient id="usGloss" x1="0" y1="0" x2="0" y2="1">'
    '<stop offset="0" stop-color="#ffffff" stop-opacity="0.55"/>'
    '<stop offset="1" stop-color="#ffffff" stop-opacity="0.02"/></linearGradient>'
    '</defs>'
    '<path d="M50 4 L90 18 V54 C90 82 72 100 50 108 C28 100 10 82 10 54 V18 Z" fill="url(#usOuter)"/>'
    '<path d="M50 14 L80 25 V53 C80 74 66 88 50 95 C34 88 20 74 20 53 V25 Z" fill="url(#usInner)" '
    'stroke="#ffffff" stroke-opacity="0.35"/>'
    '<path d="M50 14 L80 25 V36 C62 34 40 42 20 54 V25 Z" fill="url(#usGloss)"/>'
    '<path d="M36 54 L46 64 L65 42" fill="none" stroke="#ffffff" stroke-width="7" '
    'stroke-linecap="round" stroke-linejoin="round"/>'
    '</svg></div></div>'
)

# ----------------------------------------------------------------- styles
BASE_CSS = """
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@500;600;700;800&display=swap');

/* ---------- page background: soft spheres and rings ---------- */
.stApp {
  isolation: isolate;
  background:
    radial-gradient(circle 300px at 100% 100%, #dce7ff 0 96%, rgba(255,255,255,.95) 96% 98.5%, rgba(255,255,255,0) 98.5%),
    radial-gradient(circle 240px at 0% 100%, #e2ebff 0 96%, rgba(255,255,255,.9) 96% 98.5%, rgba(255,255,255,0) 98.5%),
    radial-gradient(circle at 100% 38%, #c2d3ff 0%, rgba(194,211,255,0) 30%),
    linear-gradient(160deg, #f4f7ff 0%, #e4ecff 100%);
}
.stApp::before {            /* big sphere, top left */
  content: ""; position: fixed; z-index: -1; pointer-events: none;
  width: 430px; height: 430px; left: -200px; top: -200px; border-radius: 50%;
  background: radial-gradient(circle at 68% 68%, #ffffff 0%, #e6eeff 52%, #cddbff 100%);
  box-shadow: inset -22px -22px 46px rgba(150,178,245,.45), inset 14px 14px 32px rgba(255,255,255,.95),
              0 0 0 18px rgba(255,255,255,.30), 0 0 0 19px rgba(165,190,250,.55),
              0 0 0 44px rgba(255,255,255,.14);
}
.stApp::after {             /* glossy sphere, right edge */
  content: ""; position: fixed; z-index: -1; pointer-events: none;
  width: 230px; height: 230px; right: -105px; top: 24%; border-radius: 50%;
  background: radial-gradient(circle at 32% 30%, #ffffff 0%, #dfe9ff 45%, #b6ccff 100%);
  box-shadow: inset -16px -16px 34px rgba(120,155,245,.5), inset 10px 10px 24px rgba(255,255,255,.9),
              0 0 0 10px rgba(255,255,255,.35), 0 0 0 11px rgba(165,190,250,.5);
}
header[data-testid="stHeader"] { background: transparent; }
[data-testid="stToolbar"], #MainMenu, footer { display: none !important; }
div[data-testid="stMainBlockContainer"], .block-container {
  max-width: 440px; padding-top: 2.6rem; padding-bottom: 2rem;
}

/* ---------- the card that holds everything ---------- */
.st-key-auth_card {
  background: linear-gradient(160deg, rgba(255,255,255,.86), rgba(240,245,255,.70));
  border: 1px solid rgba(255,255,255,.98);
  border-radius: 34px;
  padding: 30px 26px 22px;
  box-shadow: 18px 18px 44px rgba(120,142,205,.32), -12px -12px 32px rgba(255,255,255,.9);
}

/* ---------- logo ---------- */
.us-logo-wrap { display: flex; justify-content: center; margin: 0 0 20px; }
.us-logo-tile {
  width: 124px; height: 124px; border-radius: 34px;
  background: linear-gradient(145deg, #ffffff 0%, #e6edfc 100%);
  box-shadow: 12px 12px 26px rgba(130,152,208,.38), -8px -8px 22px rgba(255,255,255,.95),
              inset 0 0 0 1px rgba(255,255,255,.85);
  display: flex; align-items: center; justify-content: center;
}
.us-shield { width: 76px; height: 86px; filter: drop-shadow(0 8px 10px rgba(40,80,220,.35)); }

/* ---------- headings ---------- */
.us-title {
  text-align: center; font-family: 'Plus Jakarta Sans', 'Segoe UI', system-ui, sans-serif;
  font-weight: 800; font-size: 32px; color: #0f1b4d; letter-spacing: -.5px; line-height: 1.15;
}
.us-sub {
  text-align: center; font-family: 'Plus Jakarta Sans', 'Segoe UI', system-ui, sans-serif;
  color: #5d6b99; font-size: 13px; letter-spacing: 3px; font-weight: 600; margin: 8px 0 18px;
}
.us-foot {
  text-align: center; white-space: nowrap;
  font-family: 'Plus Jakarta Sans', 'Segoe UI', system-ui, sans-serif;
  color: #8693bb; font-size: 10px; letter-spacing: 2px; font-weight: 700; margin-top: 22px;
}

/* ---------- form without the default frame ---------- */
div[data-testid="stForm"] {
  border: none !important; padding: 0 !important; background: transparent !important;
}

/* ---------- input fields ----------
   1) the outer wrapper is the visible box
   2) every layer inside it is made transparent, so the dark theme cannot show through */
div[data-testid="stTextInput"] {
  position: relative; min-height: 56px; border-radius: 18px;
  background: linear-gradient(145deg, #f5f8ff, #e0e8fc) !important;
  border: 1px solid rgba(255,255,255,.95);
  box-shadow: 7px 7px 16px rgba(110,134,200,.38), -6px -6px 14px rgba(255,255,255,1),
              inset 0 0 0 1px rgba(140,162,222,.40);
}
div[data-testid="stTextInput"]:focus-within {
  box-shadow: 0 0 0 2px rgba(63,110,255,.55), 7px 7px 16px rgba(110,134,200,.38),
              -6px -6px 14px rgba(255,255,255,1);
}
div[data-testid="stTextInput"] * {
  background: transparent !important; background-color: transparent !important;
  box-shadow: none !important; border-color: transparent !important; outline: none !important;
}
div[data-testid="stTextInput"] input {
  color: #1b2a5c !important; -webkit-text-fill-color: #1b2a5c !important; caret-color: #1b2a5c;
  font-family: 'Plus Jakarta Sans', 'Segoe UI', system-ui, sans-serif;
  font-size: 15px; font-weight: 500; padding-left: 52px !important; height: 54px;
}
div[data-testid="stTextInput"] input::placeholder {
  color: #7b87ad !important; -webkit-text-fill-color: #7b87ad !important; opacity: 1; font-weight: 500;
}
/* browser autofill paints its own dark background: cover it */
div[data-testid="stTextInput"] input:-webkit-autofill,
div[data-testid="stTextInput"] input:-webkit-autofill:hover,
div[data-testid="stTextInput"] input:-webkit-autofill:focus {
  -webkit-box-shadow: 0 0 0 1000px #ebf0fe inset !important;
  -webkit-text-fill-color: #1b2a5c !important;
  caret-color: #1b2a5c;
  transition: background-color 9999s ease-in-out 0s;
}
div[data-testid="stTextInput"] button { color: #6b79a8 !important; }
div[data-testid="stTextInput"] button svg { fill: #6b79a8 !important; color: #6b79a8 !important; }
/* the "Press Enter to submit form" hint sits on top of the field text */
[data-testid="InputInstructions"] { display: none !important; }

/* ---------- main button: full width, arrow next to the label ---------- */
[data-testid="stFormSubmitButton"], .stFormSubmitButton { width: 100%; }
[data-testid="stFormSubmitButton"] button, .stFormSubmitButton button {
  width: 100%; height: 58px; border: none !important; border-radius: 20px;
  background: linear-gradient(180deg, #5a8dff 0%, #2f5bff 55%, #2447e0 100%) !important;
  box-shadow: 0 14px 26px rgba(47,91,255,.38), inset 0 1px 0 rgba(255,255,255,.45);
  transition: transform .12s ease, filter .12s ease;
}
[data-testid="stFormSubmitButton"] button:hover, .stFormSubmitButton button:hover {
  filter: brightness(1.06); transform: translateY(-1px);
}
[data-testid="stFormSubmitButton"] button p, .stFormSubmitButton button p {
  color: #ffffff !important; font-weight: 700; font-size: 17px; letter-spacing: .3px;
  font-family: 'Plus Jakarta Sans', 'Segoe UI', system-ui, sans-serif;
}
[data-testid="stFormSubmitButton"] button p::after, .stFormSubmitButton button p::after {
  content: "\\2192"; margin-left: 12px; font-size: 20px; font-weight: 700;
}

/* ---------- switch between login and sign up (looks like a link) ---------- */
.st-key-switch_mode { text-align: center; }
.st-key-switch_mode button {
  width: 100%; background: transparent !important; border: none !important; box-shadow: none !important;
}
.st-key-switch_mode button p {
  color: #2f5bff !important; font-weight: 700; text-align: center;
  font-family: 'Plus Jakarta Sans', 'Segoe UI', system-ui, sans-serif;
}
.st-key-switch_mode button:hover p { text-decoration: underline; }

/* ---------- messages ---------- */
[data-testid="stAlert"] { background: #fff1f1 !important; border-radius: 14px; }
[data-testid="stAlert"] * { color: #8a1c1c !important; }
"""


def _css() -> str:
    # field icons sit on the field's own wrapper, so they stay centred in the visible box
    icon_rules = "\n".join(
        f".st-key-{key} div[data-testid=\"stTextInput\"]::before {{ content: \"\"; position: absolute; "
        f"left: 18px; top: 50%; width: 20px; height: 20px; transform: translateY(-50%); z-index: 3; "
        f"pointer-events: none; background: url(\"data:image/svg+xml;utf8,{icon}\") no-repeat center / 20px 20px; }}"
        for key, icon in FIELD_ICONS.items()
    )
    return f"<style>{BASE_CSS}\n{icon_rules}</style>"


def _heading(title: str, sub: str) -> str:
    return f'<div class="us-title">{title}</div><div class="us-sub">{sub}</div>'


# ----------------------------------------------------------------- screen
def login_screen():
    mode = st.session_state.get("auth_mode", "login")

    st.markdown(_css(), unsafe_allow_html=True)

    with st.container(key="auth_card"):
        st.markdown(LOGO_HTML, unsafe_allow_html=True)

        if mode == "login":
            st.markdown(_heading("Welcome Back", "Sign in to continue"), unsafe_allow_html=True)

            with st.form("login", border=False):
                email = st.text_input("Email", key="login_email", placeholder="Email",
                                      label_visibility="collapsed")
                pw = st.text_input("Password", type="password", key="login_pw",
                                   placeholder="Password", label_visibility="collapsed")
                go = st.form_submit_button("Login", type="primary", width="stretch")

            if go:
                user, err = db.authenticate(email, pw)
                if err:
                    st.error(err)
                else:
                    st.session_state["user"] = user
                    st.rerun()

            if st.button("New here? Create an account", key="switch_mode", width="stretch"):
                st.session_state["auth_mode"] = "signup"
                st.rerun()

        else:
            st.markdown(_heading("Create Account", "Join UPI Shield"), unsafe_allow_html=True)
            signup_code = str(db.get_secret("SIGNUP_CODE") or "").strip()

            with st.form("signup", border=False):
                name = st.text_input("Name", key="su_name", placeholder="Full name",
                                     label_visibility="collapsed")
                email2 = st.text_input("Email", key="su_email", placeholder="Email",
                                       label_visibility="collapsed")
                pw1 = st.text_input("Password", type="password", key="su_pw1",
                                    placeholder="Password (8+ characters)", label_visibility="collapsed")
                pw2 = st.text_input("Confirm password", type="password", key="su_pw2",
                                    placeholder="Confirm password", label_visibility="collapsed")
                code = ""
                if signup_code:  # set SIGNUP_CODE in the secrets to keep strangers from creating accounts
                    code = st.text_input("Invite code", key="su_code", placeholder="Invite code",
                                         label_visibility="collapsed")
                go2 = st.form_submit_button("Create account", type="primary", width="stretch")

            if go2:
                if pw1 != pw2:
                    st.error("Passwords do not match.")
                elif signup_code and not hmac.compare_digest(code.strip().encode(), signup_code.encode()):
                    st.error("Invalid invite code. Ask the organiser for it.")
                else:
                    user, err = db.create_user(email2, name, pw1)
                    if err:
                        st.error(err)
                    else:
                        st.session_state["user"] = user
                        st.rerun()

            if st.button("Already have an account? Log in", key="switch_mode", width="stretch"):
                st.session_state["auth_mode"] = "login"
                st.rerun()

    st.markdown('<div class="us-foot">UPI SHIELD &nbsp;•&nbsp; VERIFY BEFORE YOU TRUST</div>',
                unsafe_allow_html=True)
