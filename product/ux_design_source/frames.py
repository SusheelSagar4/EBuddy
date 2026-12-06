"""Captures the design frames in product/figma_brief/frames from a running app, one PNG per section.

    python product/ux_design_source/frames.py [base_url]      (default http://localhost:8000)

Desktop frames (Dxx) are whole pages 1440 wide; phone frames (Mxx) are 390 x 844; dark frames (Kxx) are 1440 x 900.
The sample student is Ananya Roy (CONF_STU_EE_POWER_01), as in FIGMA_BRIEF.md. The welcome tour is skipped.
Needs Playwright and Microsoft Edge.
"""
import os
import sys

from playwright.sync_api import sync_playwright

BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8000").rstrip("/")
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "figma_brief", "frames")
STUDENT = "CONF_STU_EE_POWER_01"

DESKTOP = [  # (frame file, route, whole page?)
    ("D01_landing", "#welcome", False),
    ("D02_signup", "#start", True),
    ("D07_home", "#home", True),
    ("D08_check_my_level", "#diagnostic", True),
    ("D09_check_my_level_question", "#diagnostic:start", True),
    ("D12_my_plan", "#plan", True),
    ("D16_choose_electives", "#electives", True),
    ("D17_learn_and_practise", "#learn", True),
    ("D18_video_test", "#video-test", True),
    ("D21_my_progress", "#progress", True),
    ("D22_ask_the_buddy", "#chat", True),
    ("D24_career_pathways", "#pathways", True),
    ("D25_core_to_core", "#core", True),
    ("D26_higher_studies_mtech", "#mtech", True),
    ("D27_core_to_mba", "#mba", True),
    ("D31_switch_student", "#onboard", True),
    ("D32_admin", "#admin", True),
]
PHONE = [("M01_phone_landing", "#welcome"), ("M02_phone_home", "#home"), ("M03_phone_plan", "#plan"), ("M04_phone_chat", "#chat")]
DARK = [("K01_dark_landing", "#welcome"), ("K02_dark_home", "#home"), ("K03_dark_plan", "#plan")]


def page(browser, width, height, scheme="light"):
    # reduced motion: typed headlines and speech bubbles are drawn whole, so no frame catches them mid-word
    ctx = browser.new_context(viewport={"width": width, "height": height}, color_scheme=scheme, device_scale_factor=1,
                              reduced_motion="reduce")
    pg = ctx.new_page()
    pg.goto(f"{BASE}/app/#welcome", wait_until="domcontentloaded")
    pg.wait_for_timeout(800)
    pg.evaluate(f"localStorage.setItem('ebuddy_student_id', '{STUDENT}'); localStorage.setItem('ebuddy_tour_seen', 'true');"
                f"localStorage.setItem('ebuddy_theme_v2', '{scheme}')")
    pg.reload(wait_until="domcontentloaded")
    pg.wait_for_timeout(1500)
    return pg


LOADED = """() => { const s = document.getElementById('app-screen'); const t = s ? s.innerText : '';
  return t.trim().length > 200 && !/Loading|Building your|Working it out/i.test(t); }"""


def go(pg, route):
    hash_, _, action = route.partition(":")
    if pg.evaluate("location.hash") != hash_:
        # clear the last screen first, so "loaded" below means the new screen has drawn
        pg.evaluate("(() => { const s = document.getElementById('app-screen'); if (s) s.innerHTML = ''; })()")
        pg.goto(f"{BASE}/app/{hash_}", wait_until="domcontentloaded")
    if hash_ == "#welcome":
        pg.wait_for_timeout(9000)          # the headline types itself out
        return
    try:
        pg.wait_for_function(LOADED, timeout=25000)
    except Exception:
        print("  (still loading after 25 s)", hash_)
    pg.wait_for_timeout(1500)
    if action == "start":
        pg.click("#dg-start")
        pg.wait_for_selector("main input[type=radio], main input[type=text], main input[type=number]", timeout=20000)
        pg.wait_for_timeout(1200)
    if not hash_.startswith("#pw-"):
        pg.evaluate("window.scrollTo(0, 0)")
    pg.wait_for_timeout(400)


EXTEND_SIDEBAR = """() => {
  // The sidebar is sticky and one screen tall, so in a whole-page capture it stops after 900 px.
  // Paint its background down the full page behind it, so a long frame reads like the scrolled app.
  document.getElementById('cap-side-fill')?.remove();
  const side = [...document.querySelectorAll('.sidebar, .ws-side')].find((e) => e.offsetWidth && e.getBoundingClientRect().left <= 0);
  if (!side) return;
  const cs = getComputedStyle(side);
  const f = document.createElement('div');
  f.id = 'cap-side-fill';
  Object.assign(f.style, { position: 'absolute', left: '0', top: '0', width: side.offsetWidth + 'px',
    height: document.documentElement.scrollHeight + 'px', background: cs.backgroundColor,
    borderRight: cs.borderRightWidth + ' ' + cs.borderRightStyle + ' ' + cs.borderRightColor,
    boxSizing: 'border-box', zIndex: '1', pointerEvents: 'none' });
  document.body.appendChild(f);
}"""


def extend_sidebar(pg):
    pg.evaluate(EXTEND_SIDEBAR)


def save(pg, name, full):
    if full:
        extend_sidebar(pg)
    path = os.path.join(OUT, f"{name}.png")
    pg.screenshot(path=path, full_page=full, animations="disabled", timeout=60000)
    print("saved", name)


def main():
    os.makedirs(OUT, exist_ok=True)
    with sync_playwright() as p:
        b = p.chromium.launch(channel="msedge", args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader"])
        d = page(b, 1440, 900)
        for name, route, full in DESKTOP:
            go(d, route)
            save(d, name, full)
        m = page(b, 390, 844)
        for name, route in PHONE:
            go(m, route)
            save(m, name, False)
        k = page(b, 1440, 900, scheme="dark")
        for name, route in DARK:
            go(k, route)
            save(k, name, False)
        b.close()


if __name__ == "__main__":
    main()
