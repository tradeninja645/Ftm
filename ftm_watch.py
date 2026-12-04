import os, re, requests
from playwright.sync_api import sync_playwright

TOPIC = "david-ftm-12m-x7k2"
TARGET = 12_000_000
SIGN_IN = "https://dashboard.fundedtradermarkets.com/sign-in"
PAGE = "https://dashboard.fundedtradermarkets.com/reward-performance"

def ping(title, msg):
    requests.post(f"https://ntfy.sh/{TOPIC}", data=msg, headers={"Title": title})

with sync_playwright() as p:
    b = p.chromium.launch()
    page = b.new_page()
    try:
        page.goto(SIGN_IN, wait_until="domcontentloaded")
        page.fill('input[type="email"], input[name="email"]', os.environ["FTM_EMAIL"])
        page.fill('input[type="password"]', os.environ["FTM_PASSWORD"])
        page.click('button[type="submit"]')
        page.wait_for_url(lambda u: "sign-in" not in u, timeout=30000)
        page.goto(PAGE, wait_until="domcontentloaded")
        page.wait_for_selector("text=TOTAL EXTRACTED", timeout=30000)
        page.wait_for_timeout(4000)
        text = page.inner_text("body")
    except Exception as e:
        page.screenshot(path="fail.png")
        ping("FTM watcher failed", f"Login or read failed: {str(e)[:150]}")
        raise
    finally:
        b.close()

m = re.search(r"TOTAL EXTRACTED\s*\$([\d,]+(?:\.\d+)?)", text, re.I)
total = float(m.group(1).replace(",", ""))
print("Current:", total)

if total >= TARGET:
    ping("12M reached", f"FTM total extracted hit ${total:,.0f} 🚀")
    with open(os.environ["GITHUB_OUTPUT"], "a") as f:
        f.write("hit=true\n")
