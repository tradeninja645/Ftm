import os, re, time, requests
from playwright.sync_api import sync_playwright

TOPIC = os.environ["NTFY_TOPIC"]
TARGET = 12_000_000
BASE = "https://dashboard.fundedtradermarkets.com"
SIGN_IN = BASE + "/sign-in"
PAGE = BASE + "/reward-performance"
EVERY = 45                    # seconds between checks
RUN_FOR = 5.5 * 3600          # loop lifetime, then the next run takes over

def ping(title, msg):
    r = requests.post(f"https://ntfy.sh/{TOPIC}", data=msg.encode("utf-8"), headers={"Title": title})
    print("ntfy:", r.status_code, flush=True)

def login(page):
    page.goto(SIGN_IN, wait_until="domcontentloaded")
    page.fill('input[type="email"], input[name="email"]', os.environ["FTM_EMAIL"])
    page.fill('input[type="password"]', os.environ["FTM_PASSWORD"])
    page.click('button[type="submit"]')
    page.wait_for_url(lambda u: "sign-in" not in u, timeout=30000)

def read_total(page):
    page.goto(PAGE, wait_until="domcontentloaded")
    if "sign-in" in page.url:
        login(page)
        page.goto(PAGE, wait_until="domcontentloaded")
    page.wait_for_selector("text=TOTAL EXTRACTED", timeout=30000)
    page.wait_for_timeout(4000)
    text = page.inner_text("body")
    m = re.search(r"TOTAL EXTRACTED\s*\$([\d,]+(?:\.\d+)?)", text, re.I)
    return float(m.group(1).replace(",", ""))

with sync_playwright() as p:
    b = p.chromium.launch()
    page = b.new_page()
    end = time.time() + RUN_FOR
    fails = 0
    while time.time() < end:
        try:
            total = read_total(page)
            fails = 0
            print("Current:", total, flush=True)
            if total >= TARGET:
                page.screenshot(path="hit.png")
                ping("12M reached", f"FTM total extracted hit ${total:,.0f} 🚀")
                with open("hit.png", "rb") as f:
                    requests.put(f"https://ntfy.sh/{TOPIC}", data=f,
                                 headers={"Filename": "hit.png", "Title": "Screenshot"})
                with open(os.environ["GITHUB_OUTPUT"], "a") as f:
                    f.write("hit=true\n")
                break
        except Exception as e:
            fails += 1
            print("Error:", type(e).__name__, flush=True)
            if fails >= 3:
                ping("FTM watcher failed", "3 checks in a row failed. Check the Actions log.")
                raise
        time.sleep(EVERY)
    b.close()
