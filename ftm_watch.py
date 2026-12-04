import os, re, requests
from playwright.sync_api import sync_playwright

URL = "https://dashboard.fundedtradermarkets.com/reward-performance"
TOPIC = "david-ftm-12m-x7k2"
TARGET = 1_000_000

with sync_playwright() as p:
    b = p.chromium.launch()
    page = b.new_page()
    page.goto(URL, wait_until="networkidle")
    page.wait_for_timeout(3000)
    text = page.inner_text("body")
    b.close()

m = re.search(r"TOTAL EXTRACTED\s*\$([\d,\.]+)", text, re.I)
total = float(m.group(1).replace(",", ""))
print("Current:", total)

if total >= TARGET:
    requests.post(f"https://ntfy.sh/{TOPIC}",
        data=f"FTM total extracted hit ${total:,.0f} 🚀",
        headers={"Title": "12M reached"})
    with open(os.environ["GITHUB_OUTPUT"], "a") as f:
        f.write("hit=true\n")
