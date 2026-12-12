"""Gera as capturas do MapForge em assets/ usando Playwright."""
import asyncio
import functools
import hashlib
import http.server
import threading
from pathlib import Path

from PIL import Image
from playwright.async_api import async_playwright

ROOT=Path(__file__).resolve().parent
ASSETS=ROOT/"assets"


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self,format,*args):
        pass


def serve():
    handler=functools.partial(QuietHandler,directory=str(ROOT))
    server=http.server.ThreadingHTTPServer(("127.0.0.1",0),handler)
    thread=threading.Thread(target=server.serve_forever,daemon=True)
    thread.start()
    return server,thread


async def main():
    ASSETS.mkdir(exist_ok=True)
    server,thread=serve()
    url=f"http://127.0.0.1:{server.server_address[1]}/index.html"
    errors,browser=[],None
    try:
        async with async_playwright() as pw:
            browser=await pw.chromium.launch()
            page=await browser.new_page(viewport={"width":1600,"height":1000})
            page.on("console",lambda m:errors.append(m.text) if m.type=="error" and "Failed to load resource" not in m.text else None)
            page.on("pageerror",lambda e:errors.append(str(e)))
            page.on("dialog",lambda d:asyncio.create_task(d.accept()))
            await page.goto(url)
            await page.wait_for_timeout(300)
            await page.evaluate("() => window.scrollTo(0,0)")
            await page.screenshot(path=str(ASSETS/"gif-editor.png"))

            await page.locator("#btnTravel").click()
            await page.locator("#travelFrom").select_option("l1")
            await page.locator("#travelTo").select_option("l3")
            await page.locator("#btnCalcRoute").click()
            await page.screenshot(path=str(ASSETS/"gif-viagem.png"))
            await page.locator("#btnStartTravel").click()
            await page.locator("#btnStep").click()
            await page.locator("#btnStep").click()
            await page.screenshot(path=str(ASSETS/"gif-andando.png"))

            await page.locator("#btnBackEditor").click()
            await page.locator("#locList .loc:nth-child(2)").click()
            await page.screenshot(path=str(ASSETS/"gif-cidade.png"))

            await page.evaluate("() => {localStorage.clear();location.reload();}")
            await page.wait_for_timeout(300)
            await page.screenshot(path=str(ASSETS/"print-editor.png"))
            await page.locator("#btnTravel").click()
            await page.locator("#travelFrom").select_option("l1")
            await page.locator("#travelTo").select_option("l3")
            await page.locator("#btnCalcRoute").click()
            await page.screenshot(path=str(ASSETS/"print-viagem.png"))
            await browser.close()
            browser=None
    finally:
        if browser is not None:
            await browser.close()
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)

    frames=[]
    for name in ("gif-editor.png","gif-viagem.png","gif-andando.png","gif-cidade.png"):
        img=Image.open(ASSETS/name).convert("RGB")
        img.thumbnail((800,800))
        frames.append(img)
    hashes=[hashlib.md5(frame.tobytes()).hexdigest()[:8] for frame in frames]
    if len(set(hashes))!=4:
        raise RuntimeError("Os quatro frames da demonstração precisam ser distintos.")
    frames[0].save(ASSETS/"demo.gif",save_all=True,append_images=frames[1:],duration=1400,loop=0)
    if errors:
        raise RuntimeError("Erros de JavaScript durante as capturas: "+"; ".join(errors[:3]))
    print("Capturas atualizadas em assets/. Frames distintos:",hashes)


if __name__=="__main__":
    asyncio.run(main())
