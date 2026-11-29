"""HTML and CSS for the UPI Shield home page.

Pure functions that return strings, so this file does not import Streamlit.
Palette: #FFF2C6  #FFF8DE  #AAC4F5  #8CA9FF  (plus a deeper blue for text and buttons).
"""

SHIELD_OUTER = "M50 4 L90 18 V54 C90 82 72 100 50 108 C28 100 10 82 10 54 V18 Z"
SHIELD_INNER = "M50 14 L80 25 V53 C80 74 66 88 50 95 C34 88 20 74 20 53 V25 Z"
SHIELD_GLOSS = "M50 14 L80 25 V36 C62 34 40 42 20 54 V25 Z"
CHECK_PATH = "M35 54 L46 65 L67 41"


def _mix(a: str, b: str, t: float) -> str:
    ca = [int(a[i:i + 2], 16) for i in (1, 3, 5)]
    cb = [int(b[i:i + 2], 16) for i in (1, 3, 5)]
    return "#%02x%02x%02x" % tuple(round(x + (y - x) * t) for x, y in zip(ca, cb))


def _icon(inner: str, size: int = 24) -> str:
    return (f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
            f'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">{inner}</svg>')


ICONS = {
    "upload": _icon('<path d="M12 16V4m0 0-4 4m4-4 4 4"/><path d="M4 16v3a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-3"/>'),
    "scan": _icon('<circle cx="11" cy="11" r="6.5"/><path d="m20 20-4-4"/>'),
    "shield": _icon('<path d="M12 3 5 6v5c0 4.5 3 8 7 10 4-2 7-5.5 7-10V6z"/><path d="m9 12 2 2 4-4"/>'),
    "rupee": _icon('<path d="M7 5h10M7 9h10M9 5c4 0 6 2 6 4s-2 4-6 4l6 6"/>'),
    "hash": _icon('<path d="M5 9h14M5 15h14M10 4 8 20M16 4l-2 16"/>'),
    "clock": _icon('<circle cx="12" cy="12" r="8.5"/><path d="M12 7v5l3 2"/>'),
    "status": _icon('<circle cx="12" cy="12" r="8.5"/><path d="m8.5 12 2.5 2.5 4.5-5"/>'),
    "pencil": _icon('<path d="M4 20l1-4L16.5 4.5a2.1 2.1 0 0 1 3 3L8 19z"/>'),
    "copy": _icon('<rect x="8" y="8" width="12" height="12" rx="2.5"/>'
                  '<path d="M16 8V6a2 2 0 0 0-2-2H6a2 2 0 0 0-2 2v8a2 2 0 0 0 2 2h2"/>'),
}

# ----------------------------------------------------------------- styles
CSS = """
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@500;600;700;800&display=swap');

:root {
  --cream: #FFF8DE; --butter: #FFF2C6; --sky: #AAC4F5; --peri: #8CA9FF; --peri-d: #4A6FE3;
  --ink: #18255A; --ink2: #3B4A82; --muted: #667299;
}
div[data-testid="stMainBlockContainer"], .block-container { max-width: 1180px; padding-top: 1.4rem; }
.uh, .uh * { font-family: 'Plus Jakarta Sans', 'Segoe UI', system-ui, sans-serif; box-sizing: border-box; }

/* ---------- hero text ---------- */
.uh-hero-text { padding: 18px 0 6px; }
.uh-eyebrow {
  display: inline-flex; align-items: center; gap: 10px; padding: 8px 16px; border-radius: 999px;
  background: rgba(255,255,255,.7); border: 1px solid var(--sky);
  color: var(--ink2); font-size: 11.5px; font-weight: 700; letter-spacing: 1.6px;
}
.uh-eyebrow i { width: 8px; height: 8px; border-radius: 50%; background: var(--peri-d); box-shadow: 0 0 0 4px rgba(140,169,255,.35); }
.uh-h1 {
  margin: 22px 0 18px; color: var(--ink); font-weight: 800; letter-spacing: -1.6px;
  font-size: clamp(38px, 4.6vw, 60px); line-height: 1.05;
}
.uh-hl { padding: 0 .08em; background: linear-gradient(180deg, transparent 60%, var(--sky) 60%, var(--sky) 92%, transparent 92%); }
.uh-lead { color: var(--ink2); font-size: 18px; line-height: 1.6; max-width: 520px; font-weight: 500; }
.uh-points { margin: 22px 0 6px; display: grid; gap: 10px; }
.uh-point { display: flex; align-items: center; gap: 12px; color: var(--ink); font-size: 15px; font-weight: 600; }
.uh-point b {
  width: 24px; height: 24px; border-radius: 50%; background: var(--peri); color: #fff;
  display: inline-flex; align-items: center; justify-content: center; font-size: 13px; flex: none;
}

/* ---------- hero buttons (Streamlit page links) ---------- */
.st-key-cta_primary a, .st-key-cta_secondary a {
  justify-content: center; border-radius: 16px; padding: 14px 22px; text-decoration: none;
  transition: transform .15s ease, box-shadow .15s ease;
}
.st-key-cta_primary a {
  background: var(--peri) !important; border: 1px solid #7C9AF7;
  box-shadow: 0 14px 28px rgba(140,169,255,.55);
}
.st-key-cta_secondary a { background: rgba(255,255,255,.72) !important; border: 1px solid var(--sky); }
.st-key-cta_primary a:hover, .st-key-cta_secondary a:hover { transform: translateY(-2px); }
.st-key-cta_primary a p, .st-key-cta_secondary a p, .st-key-cta_primary a span, .st-key-cta_secondary a span {
  color: var(--ink) !important; font-weight: 700; font-size: 16px;
}

/* ---------- hero art: floating 3D shield ---------- */
.uh-art { position: relative; height: 480px; display: flex; align-items: center; justify-content: center; }
.uh-disc {
  position: absolute; width: 400px; height: 400px; border-radius: 50%;
  background: radial-gradient(circle at 34% 28%, #FFFDF1 0%, var(--butter) 38%, var(--sky) 100%);
  box-shadow: inset -22px -26px 50px rgba(140,169,255,.45), inset 14px 14px 32px rgba(255,255,255,.9),
              0 0 0 16px rgba(255,255,255,.35), 0 0 0 17px rgba(170,196,245,.65), 0 30px 60px rgba(140,169,255,.35);
}
.uh-orbit {
  position: absolute; width: 470px; height: 470px; border-radius: 50%;
  border: 1.5px dashed rgba(110,139,240,.55); animation: uhSpin 40s linear infinite;
}
.uh-orbit::after {
  content: ""; position: absolute; top: 38px; left: 50px; width: 14px; height: 14px; border-radius: 50%;
  background: var(--peri-d); box-shadow: 0 0 0 6px rgba(74,111,227,.2);
}
.uh-float { position: relative; perspective: 900px; animation: uhFloat 5.5s ease-in-out infinite; z-index: 2; }
.uh-shield3d {
  position: relative; width: 226px; height: 254px; transform-style: preserve-3d;
  animation: uhSway 9s ease-in-out infinite;
}
.uh-layer { position: absolute; left: 0; top: 0; width: 100%; height: 100%; overflow: visible; }
.uh-check { filter: drop-shadow(0 7px 6px rgba(74,111,227,.4)); }
.uh-ground {
  position: absolute; bottom: 38px; width: 210px; height: 26px; border-radius: 50%;
  background: radial-gradient(ellipse at center, rgba(74,111,227,.38), rgba(74,111,227,0) 70%);
  animation: uhGround 5.5s ease-in-out infinite; z-index: 1;
}
.uh-chip {
  position: absolute; z-index: 3; display: flex; align-items: center; gap: 12px; padding: 12px 16px;
  border-radius: 18px; background: rgba(255,255,255,.74); backdrop-filter: blur(10px);
  border: 1px solid rgba(255,255,255,.95); box-shadow: 0 16px 34px rgba(110,139,200,.3);
  animation: uhBob 6s ease-in-out infinite;
}
.uh-chip em {
  font-style: normal; width: 34px; height: 34px; border-radius: 11px; background: var(--peri); color: #fff;
  display: inline-flex; align-items: center; justify-content: center; font-weight: 800; font-size: 13px; flex: none;
}
.uh-chip strong { display: block; color: var(--ink); font-size: 14px; font-weight: 700; line-height: 1.2; }
.uh-chip span { display: block; color: var(--muted); font-size: 12px; font-weight: 500; margin-top: 2px; }
.uh-c1 { left: 0; top: 56px; }
.uh-c2 { right: -6px; top: 205px; animation-delay: -2s; }
.uh-c3 { left: 14px; bottom: 44px; animation-delay: -4s; }

@keyframes uhSway {
  0%, 100% { transform: rotateX(8deg) rotateY(-34deg); }
  50%      { transform: rotateX(-2deg) rotateY(34deg); }
}
@keyframes uhFloat { 0%, 100% { transform: translateY(0); } 50% { transform: translateY(-16px); } }
@keyframes uhGround { 0%, 100% { transform: scaleX(1); opacity: 1; } 50% { transform: scaleX(.78); opacity: .65; } }
@keyframes uhBob { 0%, 100% { transform: translateY(0); } 50% { transform: translateY(-10px); } }
@keyframes uhSpin { to { transform: rotate(360deg); } }
@media (prefers-reduced-motion: reduce) {
  .uh-float, .uh-shield3d, .uh-ground, .uh-chip, .uh-orbit { animation: none; }
  .uh-shield3d { transform: rotateY(-20deg) rotateX(6deg); }
}

/* ---------- sections ---------- */
.uh-sec { margin: 70px 0 26px; }
.uh-kicker { color: var(--peri-d); font-size: 12px; font-weight: 800; letter-spacing: 2px; }
.uh-h2 { color: var(--ink); font-size: 34px; font-weight: 800; letter-spacing: -.8px; margin-top: 8px; line-height: 1.15; }
.uh-sub { color: var(--muted); font-size: 16px; margin-top: 10px; max-width: 620px; line-height: 1.6; font-weight: 500; }

.uh-grid3 { display: grid; grid-template-columns: repeat(3, 1fr); gap: 20px; }
.uh-card {
  position: relative; padding: 26px 24px 24px; border-radius: 24px; background: rgba(255,255,255,.62);
  border: 1px solid rgba(170,196,245,.6); box-shadow: 0 12px 30px rgba(140,169,255,.16);
  transition: transform .18s ease, box-shadow .18s ease;
}
.uh-card:hover { transform: translateY(-5px); box-shadow: 0 20px 40px rgba(140,169,255,.3); }
.uh-ico {
  width: 48px; height: 48px; border-radius: 15px; background: var(--butter); color: var(--peri-d);
  border: 1px solid #F1DE9A; display: flex; align-items: center; justify-content: center; margin-bottom: 18px;
}
.uh-num { position: absolute; top: 18px; right: 22px; color: rgba(140,169,255,.55); font-size: 30px; font-weight: 800; letter-spacing: -1px; }
.uh-card h4, .uh-card-title { color: var(--ink); font-size: 18px; font-weight: 700; margin: 0 0 8px; line-height: 1.25; }
.uh-card-text { color: var(--muted); font-size: 14.5px; line-height: 1.6; font-weight: 500; }

.uh-verdicts { display: flex; flex-wrap: wrap; gap: 12px; margin-top: 22px; }
.uh-v { padding: 11px 18px; border-radius: 999px; font-size: 14px; font-weight: 700; border: 1px solid; }
.uh-v.ok { background: #E6F6EA; color: #1E6B3A; border-color: #BFE3CB; }
.uh-v.warn { background: #FFF0CC; color: #8A5A00; border-color: #F1D794; }
.uh-v.bad { background: #FDE6E4; color: #9B2C25; border-color: #F3C2BE; }

/* ---------- activity strip ---------- */
.uh-stats { display: grid; grid-template-columns: repeat(3, 1fr); gap: 20px; margin-top: 34px; }
.uh-stat {
  padding: 20px 24px; border-radius: 22px; background: var(--butter); border: 1px solid #F1DE9A;
  display: flex; align-items: center; justify-content: space-between;
}
.uh-stat b { color: var(--ink); font-size: 36px; font-weight: 800; letter-spacing: -1px; }
.uh-stat span { color: var(--ink2); font-size: 14px; font-weight: 600; text-align: right; max-width: 120px; }

/* ---------- notice and footer ---------- */
.uh-notice {
  margin-top: 56px; padding: 20px 24px; border-radius: 18px; background: var(--butter);
  border: 1px solid #F1DE9A; border-left: 6px solid var(--peri); color: var(--ink); font-size: 15px; line-height: 1.6; font-weight: 500;
}
.uh-notice b { font-weight: 800; }
.uh-foot {
  margin-top: 54px; padding-top: 24px; border-top: 1px solid rgba(24,37,90,.12);
  display: flex; align-items: center; justify-content: space-between; gap: 20px; flex-wrap: wrap;
  color: var(--muted); font-size: 13px; font-weight: 500;
}
.uh-brand { display: flex; align-items: center; gap: 10px; color: var(--ink); font-weight: 800; font-size: 16px; }

@media (max-width: 900px) {
  .uh-grid3, .uh-stats { grid-template-columns: 1fr; }
  .uh-art { height: 400px; }
  .uh-disc { width: 320px; height: 320px; }
  .uh-orbit { width: 380px; height: 380px; }
  .uh-h2 { font-size: 28px; }
}
"""


def css() -> str:
    return f"<style>{CSS}</style>"


# ----------------------------------------------------------------- pieces
def _shield_3d() -> str:
    n = 18
    parts = []
    for i in range(n - 1):  # side layers give the shield its thickness
        t = i / (n - 2)
        z = round((i - (n - 1) / 2) * 2.2, 2)
        parts.append(
            f'<svg class="uh-layer" viewBox="0 0 100 112" style="transform:translateZ({z}px)">'
            f'<path d="{SHIELD_OUTER}" fill="{_mix("#3A55BD", "#7C9BF5", t)}" '
            f'stroke="rgba(255,255,255,.18)" stroke-width=".6"/></svg>'
        )
    zf = round(((n - 1) - (n - 1) / 2) * 2.2, 2)
    parts.append(
        f'<svg class="uh-layer" viewBox="0 0 100 112" style="transform:translateZ({zf}px)">'
        '<defs>'
        '<linearGradient id="uhRim" x1="0" y1="0" x2="1" y2="1">'
        '<stop offset="0" stop-color="#E9F0FF"/><stop offset=".5" stop-color="#8CA9FF"/>'
        '<stop offset="1" stop-color="#5A7CE8"/></linearGradient>'
        '<linearGradient id="uhFace" x1="0" y1="0" x2="0" y2="1">'
        '<stop offset="0" stop-color="#FFFDF2"/><stop offset="1" stop-color="#FFF2C6"/></linearGradient>'
        '<linearGradient id="uhGloss" x1="0" y1="0" x2="0" y2="1">'
        '<stop offset="0" stop-color="#ffffff" stop-opacity=".8"/>'
        '<stop offset="1" stop-color="#ffffff" stop-opacity="0"/></linearGradient>'
        '</defs>'
        f'<path d="{SHIELD_OUTER}" fill="url(#uhRim)"/>'
        f'<path d="{SHIELD_INNER}" fill="url(#uhFace)" stroke="#ffffff" stroke-opacity=".7"/>'
        f'<path d="{SHIELD_GLOSS}" fill="url(#uhGloss)"/>'
        '</svg>'
    )
    parts.append(
        f'<svg class="uh-layer uh-check" viewBox="0 0 100 112" style="transform:translateZ({zf + 12}px)">'
        '<defs><linearGradient id="uhCheck" x1="0" y1="0" x2="1" y2="1">'
        '<stop offset="0" stop-color="#8CA9FF"/><stop offset="1" stop-color="#4A6FE3"/></linearGradient></defs>'
        f'<path d="{CHECK_PATH}" fill="none" stroke="url(#uhCheck)" stroke-width="8.5" '
        'stroke-linecap="round" stroke-linejoin="round"/></svg>'
    )
    return "".join(parts)


def logo_small(size: int = 30) -> str:
    return (
        f'<svg width="{size}" height="{round(size * 1.12)}" viewBox="0 0 100 112" xmlns="http://www.w3.org/2000/svg">'
        '<defs><linearGradient id="uhLogo" x1="0" y1="0" x2="1" y2="1">'
        '<stop offset="0" stop-color="#C9D9FF"/><stop offset=".5" stop-color="#8CA9FF"/>'
        '<stop offset="1" stop-color="#4A6FE3"/></linearGradient></defs>'
        f'<path d="{SHIELD_OUTER}" fill="url(#uhLogo)"/>'
        f'<path d="{SHIELD_INNER}" fill="#FFF8DE"/>'
        f'<path d="{CHECK_PATH}" fill="none" stroke="#4A6FE3" stroke-width="8" '
        'stroke-linecap="round" stroke-linejoin="round"/></svg>'
    )


def hero_text() -> str:
    points = [
        "Reads the amount, UTR and date from the screenshot",
        "Flags edited screenshots and payments shown twice",
        "Tested on PhonePe, Google Pay, Paytm and FamPay",
    ]
    pts = "".join(f'<div class="uh-point"><b>✓</b>{p}</div>' for p in points)
    return (
        '<div class="uh uh-hero-text">'
        '<span class="uh-eyebrow"><i></i>UPI PAYMENT SCREENSHOT CHECKER</span>'
        '<div class="uh-h1">Is this payment screenshot <span class="uh-hl">real</span>?</div>'
        '<div class="uh-lead">UPI Shield reads a payment screenshot, looks for signs of editing and reuse, '
        'and gives your team a clear answer in seconds.</div>'
        f'<div class="uh-points">{pts}</div>'
        '</div>'
    )


def hero_art() -> str:
    return (
        '<div class="uh uh-art">'
        '<div class="uh-disc"></div><div class="uh-orbit"></div>'
        '<div class="uh-ground"></div>'
        f'<div class="uh-float"><div class="uh-shield3d">{_shield_3d()}</div></div>'
        '<div class="uh-chip uh-c1"><em>01</em><div><strong>Amount matches</strong>'
        '<span>Same value everywhere</span></div></div>'
        '<div class="uh-chip uh-c2"><em>02</em><div><strong>UTR found</strong>'
        '<span>12-digit reference</span></div></div>'
        '<div class="uh-chip uh-c3"><em>03</em><div><strong>Not reused</strong>'
        '<span>Checked against history</span></div></div>'
        '</div>'
    )


def stats(total: int, genuine: int, flagged: int) -> str:
    def cell(value, label):
        return f'<div class="uh-stat"><b>{value}</b><span>{label}</span></div>'
    return (
        '<div class="uh"><div class="uh-stats">'
        + cell(total, "Payments checked")
        + cell(genuine, "Look genuine")
        + cell(flagged, "Suspicious or fake")
        + '</div></div>'
    )


def how_it_works() -> str:
    steps = [
        ("01", "upload", "Add the payment",
         "Upload the screenshot, or take a photo of the payment screen with your camera."),
        ("02", "scan", "We read and check",
         "The text is read from the image and checked for edits, missing details and reuse."),
        ("03", "shield", "Get a clear answer",
         "A plain verdict and the exact red flags, so your team can decide quickly."),
    ]
    cards = "".join(
        f'<div class="uh-card"><div class="uh-num">{n}</div><div class="uh-ico">{ICONS[ic]}</div>'
        f'<div class="uh-card-title">{t}</div><div class="uh-card-text">{d}</div></div>'
        for n, ic, t, d in steps
    )
    return (
        '<div class="uh">'
        '<div class="uh-sec"><span class="uh-kicker">HOW IT WORKS</span>'
        '<div class="uh-h2">Three steps, a few seconds</div>'
        '<div class="uh-sub">No setup for volunteers. Open the page, add the payment, read the result.</div></div>'
        f'<div class="uh-grid3">{cards}</div>'
        '<div class="uh-verdicts">'
        '<span class="uh-v ok">✅ LOOKS GENUINE</span>'
        '<span class="uh-v warn">⚠️ SUSPICIOUS: check manually</span>'
        '<span class="uh-v bad">🚨 LIKELY FAKE: do not accept</span>'
        '</div></div>'
    )


def checks() -> str:
    items = [
        ("01", "rupee", "Amount consistency",
         "The amount must be the same everywhere it appears on the screen."),
        ("02", "hash", "Reference number",
         "A genuine receipt always carries a UTR or transaction ID."),
        ("03", "clock", "Date and time",
         "No dates in the future, and the time must match the transaction ID."),
        ("04", "status", "Payment status",
         "Only completed payments pass. Pending and failed ones are rejected."),
        ("05", "pencil", "Signs of editing",
         "Looks for editing software tags and details that do not add up."),
        ("06", "copy", "Reused payments",
         "The same payment shown again, even to another volunteer, is flagged."),
    ]
    cards = "".join(
        f'<div class="uh-card"><div class="uh-num">{n}</div><div class="uh-ico">{ICONS[ic]}</div>'
        f'<div class="uh-card-title">{t}</div><div class="uh-card-text">{d}</div></div>'
        for n, ic, t, d in items
    )
    return (
        '<div class="uh">'
        '<div class="uh-sec"><span class="uh-kicker">WHAT IT CHECKS</span>'
        '<div class="uh-h2">Six checks on every payment</div>'
        '<div class="uh-sub">Each screenshot goes through all of them. Anything that does not add up '
        'is shown as a red flag.</div></div>'
        f'<div class="uh-grid3">{cards}</div></div>'
    )


def notice() -> str:
    return (
        '<div class="uh"><div class="uh-notice"><b>Good to know.</b> UPI Shield finds warning signs. '
        'A screenshot that looks genuine is not proof that the money reached the organiser. '
        'When in doubt, check the organiser\'s bank app.</div></div>'
    )


def footer() -> str:
    return (
        '<div class="uh"><div class="uh-foot">'
        f'<div class="uh-brand">{logo_small(26)}UPI Shield</div>'
        '<div>Screenshots are not stored. Amounts, reference numbers and names are saved to your account only.</div>'
        '<div>© 2026 UPI Shield</div>'
        '</div></div>'
    )