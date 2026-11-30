import asyncio, os
from playwright.async_api import async_playwright

URL = "https://wolhyong.github.io/2026/11/30/codex-exec-ci-api-key-environment/"
OUT = "/workspace/verify-blog-2026-11-30-3ho/"
os.makedirs(OUT, exist_ok=True)


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage"])
        for name, w, h, dsf in [("desktop-1440", 1440, 900, 1), ("mobile-390", 390, 844, 2)]:
            pg = await b.new_page(viewport={"width": w, "height": h}, device_scale_factor=dsf)
            r = await pg.goto(URL, wait_until="networkidle", timeout=60000)
            m = await pg.evaluate("()=>({sw:document.documentElement.scrollWidth,cw:document.documentElement.clientWidth})")
            print(name, "status", r.status, "metrics", m)
            # find horizontally overflowing elements
            over = await pg.evaluate("""()=>{
              const out=[];
              document.querySelectorAll('body *').forEach(e=>{
                const r=e.getBoundingClientRect();
                if(r.width>0 && (r.right > document.documentElement.clientWidth+1 || r.left < -1))
                  out.push(e.tagName+'.'+(e.className||'').toString().slice(0,40)+' right='+Math.round(r.right));
              });
              return out.slice(0,12);
            }""")
            print(name, "overflow:", over)
            await pg.screenshot(path=OUT + f"post-{name}-full.png", full_page=True)
            await pg.screenshot(path=OUT + f"post-{name}-top.png")
            tables = await pg.query_selector_all("table")
            print(name, "tables:", len(tables))
            for i, t in enumerate(tables):
                await t.screenshot(path=OUT + f"post-{name}-table{i+1}.png")
            img = await pg.query_selector("article img, .post-content img, img[src*='codex-ci-key']")
            if img:
                await img.scroll_into_view_if_needed()
                await pg.wait_for_timeout(300)
                await pg.screenshot(path=OUT + f"post-{name}-image.png")
            await pg.close()
        await b.close()

asyncio.run(main())
