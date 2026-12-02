import pathlib
from playwright.sync_api import sync_playwright

out = pathlib.Path(r"C:\Users\z3312\code\workspace\sparam-vf-training\out\html_v2_preview")
out.mkdir(parents=True, exist_ok=True)
url = pathlib.Path(r"C:\Users\z3312\code\workspace\sparam-vf-training\slides\s2p-vector-fitting.html").as_uri()

with sync_playwright() as p:
    b = p.chromium.launch()
    page = b.new_page(viewport={"width": 1600, "height": 900})
    page.goto(url)
    page.wait_for_timeout(400)
    for n in [1, 4, 6, 10, 15, 17, 22, 24, 25, 26, 27, 30, 32]:
        page.evaluate(f"show({n - 1})")
        page.wait_for_timeout(180)
        if n == 6:
            page.click('[data-sp="1"]')
            page.wait_for_timeout(600)
        if n == 10:
            page.click('[data-vf="1"]')
            page.wait_for_timeout(600)
        if n == 17:
            page.click('[data-asm="4"]')
            page.wait_for_timeout(200)
        page.screenshot(path=str(out / f"slide_{n:02d}.png"))
        print(f"shot HTML slide {n:02d}")
    b.close()
