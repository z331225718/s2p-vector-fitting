"""Screenshot chosen slides of the HTML deck (correct index handling)."""
import pathlib

from playwright.sync_api import sync_playwright

PROJ = pathlib.Path(r"C:\Users\z3312\code\workspace\sparam-vf-training")
SRC = PROJ / "slides" / "s2p-vector-fitting.html"
OUT = PROJ / "out" / "html_preview"
OUT.mkdir(parents=True, exist_ok=True)

WANT = [1, 3, 6, 7, 15, 23, 24, 30, 35]


def main():
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 1600, "height": 900})
        pg.goto(SRC.as_uri())
        pg.wait_for_timeout(900)
        cur = 1
        for n in WANT:
            for _ in range(n - cur):
                pg.keyboard.press("ArrowRight")
                pg.wait_for_timeout(120)
            cur = n
            pg.wait_for_timeout(250)
            pg.screenshot(path=str(OUT / f"slide{n:02d}.png"))
            print("shot", n)
        b.close()


if __name__ == "__main__":
    main()
