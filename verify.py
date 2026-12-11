"""Verificação headless do MapForge: mapa, rotas, viagem, JSON, biblioteca."""
import asyncio
import functools
import http.server
import json
import threading
from pathlib import Path

from playwright.async_api import async_playwright

ROOT = Path("/home/hatch/workspace/mapforge")
CHROME = "/home/hatch/workspace/mazora-run/chrome-headless-shell-linux64/chrome-headless-shell"
PORT = 8341
URL = f"http://127.0.0.1:{PORT}/index.html"

CHECKS = []


def check(name, ok, detail=""):
    CHECKS.append((name, ok, detail))
    print(("PASS " if ok else "FAIL ") + name + (f" — {detail}" if detail else ""))


def serve():
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(ROOT))
    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


async def state(page):
    return await page.evaluate("() => window.MF.getState()")


async def mascot_px(page):
    return await page.evaluate("""() => {
      const c = document.getElementById('mascot');
      const d = c.getContext('2d').getImageData(0,0,16,16).data;
      let n=0; for(let i=3;i<d.length;i+=4) if(d[i]>0) n++;
      return n; }""")


async def icon_hash(page, canvas_sel):
    return await page.evaluate("""(sel) => {
      const c = document.querySelector(sel);
      if(!c) return 'missing';
      const d = c.getContext('2d').getImageData(0,0,16,16).data;
      let h=0; for(let i=0;i<d.length;i++) h=(h*31+d[i])>>>0;
      return h; }""", canvas_sel)


async def main():
    serve()
    errors = []
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(executable_path=CHROME, args=["--no-sandbox"])
        page = await browser.new_page(viewport={"width": 1600, "height": 1000})
        page.on("console", lambda m: errors.append(m.text) if m.type == "error" and "Failed to load resource" not in m.text else None)
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("dialog", lambda d: asyncio.ensure_future(d.accept()))
        await page.goto(URL)
        await page.wait_for_timeout(600)

        # 1. mapa de exemplo abre com 7 locais e 8 rotas
        st = await state(page)
        check("mapa de exemplo com 7 locais", st["markerCount"] == 7 and st["name"] == "Reino de Aurel",
              f"{st['markerCount']} locais, nome={st['name']}")
        check("exemplo tem 8 rotas", st["routeCount"] == 8, f"{st['routeCount']} rotas")
        check("nenhum local sem rota no exemplo", st["orphanCount"] == 0)

        # 2. mascote Lia desenhado (166 px opacos)
        px = await mascot_px(page)
        check("mascote Lia desenhado", px == 166, f"{px} pixels opacos")

        # 3. estatísticas batem
        stats = await page.locator("#statsBar").inner_text()
        check("estatísticas do exemplo", "7" in stats and "8" in stats,
              stats.replace("\n", " | "))

        # 4. lista mostra 7 locais
        check("lista com 7 locais", await page.locator("#locList .loc").count() == 7)

        # 5. cada ícone desenha pixels e ícones diferentes têm hashes diferentes
        hashes = set()
        for i in range(7):
            h = await icon_hash(page, f"#locList .loc:nth-child({i+1}) canvas")
            hashes.add(h)
        check("ícones desenhados e distintos", len(hashes) == 7, f"{len(hashes)} hashes distintos")

        # 6. filtro por tipo
        await page.locator("#filterType").select_option("cidade")
        await page.wait_for_timeout(200)
        check("filtro por tipo cidade", await page.locator("#locList .loc").count() == 1)
        await page.locator("#filterType").select_option("")
        # 7. busca por texto
        await page.locator("#searchBox").fill("lago")
        await page.wait_for_timeout(200)
        check("busca por 'lago'", await page.locator("#locList .loc").count() == 1)
        await page.locator("#searchBox").fill("")
        await page.wait_for_timeout(200)

        # ---------- Viagem ----------
        await page.locator("#btnTravel").click()
        await page.wait_for_timeout(300)
        await page.locator("#travelFrom").select_option("l1")
        await page.locator("#travelTo").select_option("l3")
        await page.locator("#btnCalcRoute").click()
        await page.wait_for_timeout(300)
        st = await state(page)
        check("rota mais curta Vila do Porto -> Masmorra do Eco",
              st["travel"]["path"] == ["l1", "l2", "l5", "l6", "l3"],
              f"path={st['travel']['path']}")
        check("distância da rota 1150 km e 29 dias",
              st["travel"]["dist"] == 1150 and st["travel"]["days"] == 29,
              f"dist={st['travel']['dist']}, days={st['travel']['days']}")
        # 8. iniciar viagem e avançar até chegar
        await page.locator("#btnStartTravel").click()
        await page.wait_for_timeout(200)
        for _ in range(4):
            await page.locator("#btnStep").click()
            await page.wait_for_timeout(200)
        st = await state(page)
        check("viagem chega ao destino", st["travel"]["arrived"] and st["travel"]["idx"] == 4,
              f"idx={st['travel']['idx']}, arrived={st['travel']['arrived']}")
        status = await page.locator("#travelStatus").inner_text()
        check("status mostra chegada", "chegou" in status.lower(), status)

        # ---------- Editor: adicionar por clique no mapa ----------
        await page.locator("#btnBackEditor").click()
        await page.wait_for_timeout(300)
        await page.locator("#modeAdd").click()
        await page.wait_for_timeout(200)
        await page.locator("#mapCanvas").scroll_into_view_if_needed()
        box = await page.locator("#mapCanvas").bounding_box()
        await page.mouse.click(box["x"] + box["width"] * 0.25, box["y"] + box["height"] * 0.75)
        await page.wait_for_timeout(300)
        st = await state(page)
        check("clique no mapa adiciona local", st["markerCount"] == 8, f"{st['markerCount']} locais")
        check("local novo é órfão (sem rota)", st["orphanCount"] == 1, f"órfãos={st['orphans']}")
        warn = await page.locator("#orphanBox").inner_text()
        check("aviso de local sem rota aparece", "sem rota" in warn, warn[:80])

        # 9. editar nome pelo formulário
        await page.locator("#f-name").fill("Posto do Vale")
        await page.locator("#f-name").dispatch_event("change")
        await page.wait_for_timeout(300)
        st = await state(page)
        check("editar nome do local", any(m["name"] == "Posto do Vale" for m in st["markers"]))

        # 10. trocar tipo altera o desenho da prévia
        h_before = await icon_hash(page, "#previewIcon")
        await page.locator("#f-type").select_option("lago")
        await page.wait_for_timeout(200)
        h_after = await icon_hash(page, "#previewIcon")
        check("trocar tipo altera o desenho", h_before != h_after, f"{h_before} -> {h_after}")

        # 11. excluir local (dialog aceito) remove também as rotas dele
        await page.locator("#btnDelLoc").click()
        await page.wait_for_timeout(300)
        st = await state(page)
        check("excluir local", st["markerCount"] == 7 and st["orphanCount"] == 0,
              f"{st['markerCount']} locais")

        # 12. local aleatório
        await page.locator("#btnRandom").click()
        await page.wait_for_timeout(200)
        st = await state(page)
        check("local aleatório criado", st["markerCount"] == 8 and st["orphanCount"] == 1,
              f"{st['markerCount']} locais")
        random_id = st["markers"][-1]["id"]

        # 13. ligar rota pelos selects
        await page.locator("#routeFrom").select_option(random_id)
        await page.locator("#routeTo").select_option("l2")
        await page.locator("#btnAddRoute").click()
        await page.wait_for_timeout(200)
        st = await state(page)
        check("ligar rota pelos selects", st["routeCount"] == 9 and st["orphanCount"] == 0,
              f"{st['routeCount']} rotas")

        # 14. rota duplicada é rejeitada
        await page.locator("#btnAddRoute").click()
        await page.wait_for_timeout(200)
        st = await state(page)
        check("rota duplicada rejeitada", st["routeCount"] == 9)
        toast = await page.locator("#toast").inner_text()
        check("toast explica a rejeição", "já existe" in toast, toast)

        # 15. excluir rota
        await page.locator("#routeList .routeline:last-child button").click()
        await page.wait_for_timeout(200)
        st = await state(page)
        check("excluir rota", st["routeCount"] == 8 and st["orphanCount"] == 1,
              f"{st['routeCount']} rotas")

        # ---------- JSON ----------
        async with page.expect_download() as dl_info:
            await page.locator("#btnExport").click()
        dl = await dl_info.value
        path = "/tmp/mapforge-export.json"
        await dl.save_as(path)
        data = json.loads(Path(path).read_text())
        check("export JSON real e válido", data.get("app") == "mapforge" and len(data["markers"]) == 8,
              f"{len(data['markers'])} locais no JSON")

        # 16. importar JSON de outro app é rejeitado sem alterar nada
        before = await state(page)
        await page.set_input_files("#importFile", "/tmp/mapforge-other.json")
        await page.wait_for_timeout(400)
        st = await state(page)
        check("JSON de outro app rejeitado", st["markerCount"] == before["markerCount"]
              and st["name"] == before["name"])
        toast = await page.locator("#toast").inner_text()
        check("toast explica a rejeição", "não é do MapForge" in toast, toast)

        # 17. texto que não é JSON é rejeitado
        await page.set_input_files("#importFile", "/tmp/mapforge-bad.txt")
        await page.wait_for_timeout(400)
        st = await state(page)
        check("texto não-JSON rejeitado", st["markerCount"] == before["markerCount"])

        # 18. importar JSON válido cria o mapa
        await page.set_input_files("#importFile", "/tmp/mapforge-valid.json")
        await page.wait_for_timeout(400)
        st = await state(page)
        check("import válido cria mapa", st["name"] == "Reino de Teste" and st["markerCount"] == 3,
              f"nome={st['name']}, locais={st['markerCount']}")

        # 19. biblioteca salva e sobrevive a reload
        await page.locator("#libName").fill("Meu mundo")
        await page.locator("#btnSaveLib").click()
        await page.wait_for_timeout(200)
        lib_txt = await page.locator("#libraryList").inner_text()
        check("biblioteca salva mapa", "Meu mundo" in lib_txt, lib_txt[:100])

        # 20. autosave sobrevive a reload
        await page.reload()
        await page.wait_for_timeout(600)
        st = await state(page)
        check("autosave sobrevive a reload", st["name"] == "Reino de Teste" and st["markerCount"] == 3,
              f"nome={st['name']}")

        # 21. novo mapa
        await page.locator("#btnNewSet").click()
        await page.wait_for_timeout(200)
        st = await state(page)
        check("novo mapa criado vazio", st["name"] == "Novo mapa" and st["markerCount"] == 0)

        # 22. layout sem overflow em 390 px
        await page.set_viewport_size({"width": 390, "height": 844})
        await page.wait_for_timeout(300)
        overflow = await page.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth")
        check("sem overflow horizontal em 390 px", overflow == 0, f"overflow={overflow}px")
        await page.locator("#btnTravel").click()
        await page.wait_for_timeout(300)
        overflow2 = await page.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth")
        check("viagem sem overflow em 390 px", overflow2 == 0, f"overflow={overflow2}px")

        # 23. zero erros de JS
        check("zero erros de JS", len(errors) == 0, "; ".join(errors[:3]))

        await browser.close()

    passed = sum(1 for _, ok, _ in CHECKS if ok)
    print(f"\n{passed}/{len(CHECKS)} checks OK — erros de JS: {len(errors)}")
    if passed != len(CHECKS):
        raise SystemExit(1)
    print("TUDO OK — zero erros de JS")


if __name__ == "__main__":
    # arquivos de teste de importação
    Path("/tmp/mapforge-other.json").write_text(json.dumps({"app": "questforge", "version": "1.0.0", "name": "X", "markers": [], "routes": []}))
    Path("/tmp/mapforge-bad.txt").write_text("isto não é json {")
    Path("/tmp/mapforge-valid.json").write_text(json.dumps({
        "app": "mapforge", "version": "1.0.0", "name": "Reino de Teste", "counter": 4,
        "markers": [
            {"id": "t1", "name": "Vila Teste", "type": "vila", "desc": "Vila de teste.", "x": 100, "y": 100},
            {"id": "t2", "name": "Cidade Teste", "type": "cidade", "desc": "Cidade de teste.", "x": 400, "y": 300},
            {"id": "t3", "name": "Lago Teste", "type": "lago", "desc": "Lago de teste.", "x": 700, "y": 500}
        ],
        "routes": [
            {"id": "tr1", "a": "t1", "b": "t2"},
            {"id": "tr2", "a": "t2", "b": "t3"}
        ]}))
    asyncio.run(main())
