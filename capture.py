"""Capturas do MapForge: demo.gif (4 frames reais e distintos) + 2 prints."""
import asyncio
import functools
import hashlib
import http.server
import threading
from pathlib import Path

from PIL import Image
from playwright.async_api import async_playwright

ROOT = Path("/home/hatch/workspace/mapforge")
CAP = ROOT / "capturas"
CHROME = "/home/hatch/workspace/mazora-run/chrome-headless-shell-linux64/chrome-headless-shell"
PORT = 8343
URL = f"http://127.0.0.1:{PORT}/index.html"


def serve():
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(ROOT))
    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


async def main():
    serve()
    CAP.mkdir(exist_ok=True)
    errors = []
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(executable_path=CHROME, args=["--no-sandbox"])
        page = await browser.new_page(viewport={"width": 1600, "height": 1000})
        page.on("console", lambda m: errors.append(m.text) if m.type == "error" and "Failed to load resource" not in m.text else None)
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("dialog", lambda d: asyncio.ensure_future(d.accept()))
        await page.goto(URL)
        await page.wait_for_timeout(600)
        await page.evaluate("() => window.scrollTo(0,0)")

        # Frame 1: editor com o mapa de exemplo
        await page.screenshot(path=str(CAP / "gif-editor.png"))
        # Frame 2: viagem calculada (Vila do Porto -> Masmorra do Eco)
        await page.locator("#btnTravel").click()
        await page.wait_for_timeout(300)
        await page.locator("#travelFrom").select_option("l1")
        await page.locator("#travelTo").select_option("l3")
        await page.locator("#btnCalcRoute").click()
        await page.wait_for_timeout(300)
        await page.evaluate("() => window.scrollTo(0,0)")
        await page.screenshot(path=str(CAP / "gif-viagem.png"))
        # Frame 3: viagem em andamento (2 passos andados)
        await page.locator("#btnStartTravel").click()
        await page.wait_for_timeout(200)
        await page.locator("#btnStep").click()
        await page.wait_for_timeout(200)
        await page.locator("#btnStep").click()
        await page.wait_for_timeout(200)
        await page.evaluate("() => window.scrollTo(0,0)")
        await page.screenshot(path=str(CAP / "gif-andando.png"))
        # Frame 4: editor com local selecionado (Cidade de Aurel)
        await page.locator("#btnBackEditor").click()
        await page.wait_for_timeout(300)
        await page.locator("#locList .loc:nth-child(2)").click()
        await page.wait_for_timeout(300)
        await page.evaluate("() => window.scrollTo(0,0)")
        await page.screenshot(path=str(CAP / "gif-cidade.png"))

        # Prints finais (estado limpo, sem viagem do GIF)
        await page.evaluate("() => { localStorage.clear(); location.reload(); }")
        await page.wait_for_timeout(600)
        await page.evaluate("() => window.scrollTo(0,0)")
        await page.screenshot(path=str(CAP / "print-editor.png"))
        await page.locator("#btnTravel").click()
        await page.wait_for_timeout(300)
        await page.locator("#travelFrom").select_option("l1")
        await page.locator("#travelTo").select_option("l3")
        await page.locator("#btnCalcRoute").click()
        await page.wait_for_timeout(300)
        await page.evaluate("() => window.scrollTo(0,0)")
        await page.screenshot(path=str(CAP / "print-viagem.png"))

        await browser.close()

    # GIF com os 4 frames (redimensionados para 800 px)
    frames = []
    for name in ["gif-editor.png", "gif-viagem.png", "gif-andando.png", "gif-cidade.png"]:
        img = Image.open(CAP / name).convert("RGB")
        img.thumbnail((800, 800))
        frames.append(img)
    md5s = [hashlib.md5(f.tobytes()).hexdigest()[:8] for f in frames]
    print("MD5 dos frames:", md5s, "distintos:", len(set(md5s)))
    assert len(set(md5s)) == 4, "frames do GIF não são distintos!"
    frames[0].save(CAP / "demo.gif", save_all=True, append_images=frames[1:], duration=1400, loop=0)
    print("demo.gif:", (CAP / "demo.gif").stat().st_size, "bytes")
    print("erros de JS durante as capturas:", len(errors), errors[:3])
    assert not errors, "houve erros de JS nas capturas"


if __name__ == "__main__":
    asyncio.run(main())
