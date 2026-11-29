import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.append(str(HERE.parent))  # project root, so `src` can be imported
sys.path.append(str(HERE))         # this folder, so `auth_ui` and `home_ui` can be imported

import streamlit as st

from auth_ui import login_screen

st.set_page_config(page_title="UPI Shield | Verify payment screenshots", page_icon="🛡️", layout="wide")

user = st.session_state.get("user")
if not user:
    login_screen()
    st.stop()

# logo in the top bar (skipped quietly if the file or the option is not available)
LOGO = HERE / "assets" / "logo.svg"
if LOGO.exists():
    try:
        st.logo(str(LOGO), size="large")
    except TypeError:
        st.logo(str(LOGO))

pages = [
    st.Page("views/home.py", title="Home", icon="🏠", default=True),
    st.Page("views/verify.py", title="Verify Screenshot", icon="🔍"),
    st.Page("views/dashboard.py", title="My Checks", icon="📈"),
]

# menu across the top like a normal website; falls back to the sidebar on older Streamlit
try:
    page = st.navigation(pages, position="top")
except TypeError:
    page = st.navigation(pages)

with st.sidebar:
    st.markdown(f"**{user['name']}**  \n{user['email']}")
    if st.button("Log out", width="stretch"):
        st.session_state.clear()
        st.rerun()
    st.caption("🛡️ UPI Shield · Verify before you trust")

page.run()