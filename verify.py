"""Verificação end-to-end do MapForge com Playwright e Chromium."""
import asyncio
import functools
import http.server
import json
import threading
from pathlib import Path

from playwright.async_api import async_playwright

ROOT = Path(__file__).resolve().parent
CHECKS = []


def check(name, ok, detail=""):
    CHECKS.append((name, bool(ok), detail))
    print(("PASS " if ok else "FAIL ") + name + (f" — {detail}" if detail else ""))


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format, *args):
        pass


def serve():
    handler = functools.partial(QuietHandler, directory=str(ROOT))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, thread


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


async def upload_json(page, name, value):
    payload = value if isinstance(value, bytes) else json.dumps(value).encode("utf-8")
    await page.locator("#importFile").set_input_files({
        "name": name, "mimeType": "application/json", "buffer": payload,
    })


async def main():
    server, server_thread = serve()
    url = f"http://127.0.0.1:{server.server_address[1]}/index.html"
    errors, browser = [], None
    try:
        async with async_playwright() as pw:
            browser = await pw.chromium.launch()
            page = await browser.new_page(viewport={"width":1600,"height":1000})
            page.on("console", lambda m: errors.append(m.text) if m.type=="error" and "Failed to load resource" not in m.text else None)
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.on("dialog", lambda d: asyncio.create_task(d.accept()))
            await page.goto(url)
            await page.wait_for_timeout(200)

            st=await state(page)
            check("mapa de exemplo com 7 locais",st["markerCount"]==7 and st["name"]=="Reino de Aurel",f'{st["markerCount"]} locais')
            check("exemplo tem 8 rotas",st["routeCount"]==8)
            check("nenhum local sem rota no exemplo",st["orphanCount"]==0)
            check("maior caminho simples exato no exemplo",st["longestPathComplete"] and st["longestPathKm"]==1927,
                  f'completo={st["longestPathComplete"]}, km={st["longestPathKm"]}')
            check("mascote Lia desenhado",await mascot_px(page)==166)
            stats=await page.locator("#statsBar").inner_text()
            check("estatísticas do exemplo","7" in stats and "8" in stats,stats.replace("\n"," | "))
            check("lista mostra 7 locais",await page.locator("#locList .loc").count()==7)

            hashes=set()
            for i in range(7):
                hashes.add(await icon_hash(page,f"#locList .loc:nth-child({i+1}) canvas"))
            check("ícones desenhados e distintos",len(hashes)==7,f"{len(hashes)} hashes distintos")

            await page.locator("#filterType").select_option("cidade")
            check("filtro por tipo cidade",await page.locator("#locList .loc").count()==1)
            await page.locator("#filterType").select_option("")
            await page.locator("#searchBox").fill("lago")
            check("busca por lago",await page.locator("#locList .loc").count()==1)
            await page.locator("#searchBox").fill("")

            # Dijkstra and travel simulation.
            await page.locator("#btnTravel").click()
            await page.locator("#travelFrom").select_option("l1")
            await page.locator("#travelTo").select_option("l3")
            await page.locator("#btnCalcRoute").click()
            st=await state(page)
            check("rota mais curta Vila do Porto -> Masmorra do Eco",
                  st["travel"]["path"]==["l1","l2","l5","l6","l3"],f'path={st["travel"]["path"]}')
            check("distância de 1.150 km e 29 dias",
                  st["travel"]["dist"]==1150 and st["travel"]["days"]==29,
                  f'dist={st["travel"]["dist"]}, days={st["travel"]["days"]}')
            await page.locator("#btnStartTravel").click()
            for _ in range(4):
                await page.locator("#btnStep").click()
            st=await state(page)
            check("viagem chega ao destino",st["travel"]["arrived"] and st["travel"]["idx"]==4)
            check("status mostra chegada","chegou" in (await page.locator("#travelStatus").inner_text()).lower())

            # Editor, markers and route operations.
            await page.locator("#btnBackEditor").click()
            await page.locator("#modeAdd").click()
            await page.locator("#mapCanvas").scroll_into_view_if_needed()
            box=await page.locator("#mapCanvas").bounding_box()
            await page.mouse.click(box["x"]+box["width"]*0.25,box["y"]+box["height"]*0.75)
            st=await state(page)
            check("clique no mapa adiciona local",st["markerCount"]==8)
            check("local novo é órfão",st["orphanCount"]==1,f'órfãos={st["orphans"]}')
            check("aviso de local sem rota aparece","sem rota" in await page.locator("#orphanBox").inner_text())

            await page.locator("#f-name").fill("Posto do Vale")
            await page.locator("#f-name").dispatch_event("change")
            st=await state(page)
            check("editar nome do local",any(m["name"]=="Posto do Vale" for m in st["markers"]))
            h_before=await icon_hash(page,"#previewIcon")
            await page.locator("#f-type").select_option("lago")
            h_after=await icon_hash(page,"#previewIcon")
            check("trocar tipo altera o desenho",h_before!=h_after)
            await page.locator("#btnDelLoc").click()
            st=await state(page)
            check("excluir local remove suas rotas",st["markerCount"]==7 and st["orphanCount"]==0)

            await page.locator("#btnRandom").click()
            st=await state(page)
            check("local aleatório criado",st["markerCount"]==8 and st["orphanCount"]==1)
            random_id=st["markers"][-1]["id"]
            await page.locator("#routeFrom").select_option(random_id)
            await page.locator("#routeTo").select_option("l2")
            await page.locator("#btnAddRoute").click()
            st=await state(page)
            check("ligar rota pelos seletores",st["routeCount"]==9 and st["orphanCount"]==0)
            await page.locator("#btnAddRoute").click()
            st=await state(page)
            check("rota duplicada rejeitada",st["routeCount"]==9)
            check("toast explica rota duplicada","já existe" in await page.locator("#toast").inner_text())
            await page.locator("#routeList .routeline:last-child button").click()
            st=await state(page)
            check("excluir rota",st["routeCount"]==8 and st["orphanCount"]==1)

            # Export and strict JSON validation.
            async with page.expect_download() as dl_info:
                await page.locator("#btnExport").click()
            download=await dl_info.value
            path=ROOT/".mapforge-export-test.json"
            await download.save_as(path)
            exported=json.loads(path.read_text(encoding="utf-8"))
            check("export JSON real e válido",exported.get("app")=="mapforge" and exported.get("version")=="1.1.0"
                  and len(exported["markers"])==8)
            path.unlink(missing_ok=True)

            before=await state(page)
            await upload_json(page,"other.json",{"app":"questforge","version":"1.0.0","name":"X","markers":[],"routes":[]})
            await page.wait_for_function("() => document.getElementById('toast').textContent.includes('Esse JSON não é do MapForge.')",timeout=5000)
            st=await state(page)
            check("JSON de outro app rejeitado sem alterar mapa",st["markerCount"]==before["markerCount"] and st["name"]==before["name"])
            check("toast identifica app incompatível","não é do MapForge" in await page.locator("#toast").inner_text())

            await upload_json(page,"broken.json","isto não é um JSON {".encode("utf-8"))
            await page.wait_for_function("() => document.getElementById('toast').textContent.includes('Esse arquivo não é um JSON válido.')",timeout=5000)
            st=await state(page)
            check("JSON malformado rejeitado",st["markerCount"]==before["markerCount"])
            check("toast identifica JSON inválido","JSON válido" in await page.locator("#toast").inner_text())

            invalid_type={"app":"mapforge","version":"1.1.0","name":"Mapa ruim","markers":[
                {"id":"a","name":"Local","type":"vulcao-inexistente","desc":"","x":10,"y":10}],"routes":[]}
            await upload_json(page,"invalid-type.json",invalid_type)
            await page.wait_for_function("() => document.getElementById('toast').textContent.includes('Tipo de local inválido')",timeout=5000)
            check("tipo de local desconhecido rejeitado",(await state(page))["markerCount"]==before["markerCount"])

            duplicate_ids={"app":"mapforge","version":"1.1.0","name":"Mapa duplicado","markers":[
                {"id":"a","name":"Um","type":"vila","desc":"","x":10,"y":10},
                {"id":"a","name":"Dois","type":"cidade","desc":"","x":20,"y":20}],"routes":[]}
            await upload_json(page,"duplicate-ids.json",duplicate_ids)
            await page.wait_for_function("() => document.getElementById('toast').textContent.includes('Identificador de local duplicado')",timeout=5000)
            check("IDs duplicados rejeitados",(await state(page))["markerCount"]==before["markerCount"])

            invalid_route={"app":"mapforge","version":"1.1.0","name":"Rota órfã","markers":[
                {"id":"a","name":"Um","type":"vila","desc":"","x":10,"y":10}],
                "routes":[{"id":"r1","a":"a","b":"nao-existe"}]}
            await upload_json(page,"invalid-route.json",invalid_route)
            await page.wait_for_function("() => document.getElementById('toast').textContent.includes('aponta para um local inexistente')",timeout=5000)
            check("rotas com referências inexistentes rejeitadas",(await state(page))["markerCount"]==before["markerCount"])

            invalid_coordinates={"app":"mapforge","version":"1.1.0","name":"Coordenada ruim","markers":[
                {"id":"a","name":"Um","type":"vila","desc":"","x":9999,"y":10}],"routes":[]}
            await upload_json(page,"invalid-coordinates.json",invalid_coordinates)
            await page.wait_for_function("() => document.getElementById('toast').textContent.includes('Coordenadas inválidas')",timeout=5000)
            check("coordenadas fora do mapa rejeitadas",(await state(page))["markerCount"]==before["markerCount"])

            future_version={"app":"mapforge","version":"2.0.0","name":"Futuro","markers":[],"routes":[]}
            await upload_json(page,"future-version.json",future_version)
            await page.wait_for_function("() => document.getElementById('toast').textContent.includes('Versão do arquivo incompatível')",timeout=5000)
            check("versão principal incompatível rejeitada",(await state(page))["markerCount"]==before["markerCount"])

            valid_map={
                "app":"mapforge","version":"1.1.0","name":"Reino de Teste","counter":4,
                "markers":[
                    {"id":"t1","name":"Vila Teste","type":"vila","desc":"Vila de teste.","x":100,"y":100},
                    {"id":"t2","name":"Cidade Teste","type":"cidade","desc":"Cidade de teste.","x":400,"y":300},
                    {"id":"t3","name":"Lago Teste","type":"lago","desc":"Lago de teste.","x":700,"y":500}],
                "routes":[{"id":"tr1","a":"t1","b":"t2"},{"id":"tr2","a":"t2","b":"t3"}]}
            await upload_json(page,"valid-map.json",valid_map)
            await page.wait_for_function("() => document.getElementById('toast').textContent.includes('Mapa importado: Reino de Teste')",timeout=5000)
            st=await state(page)
            check("import válido cria mapa",st["name"]=="Reino de Teste" and st["markerCount"]==3)

            # Any map edit invalidates a previously calculated trip.
            await page.locator("#btnTravel").click()
            await page.locator("#travelFrom").select_option("t1")
            await page.locator("#travelTo").select_option("t3")
            await page.locator("#btnCalcRoute").click()
            st=await state(page)
            check("viagem no mapa importado calculada",st["travel"]["path"]==["t1","t2","t3"])
            await page.locator("#btnBackEditor").click()
            await page.locator("#f-desc").fill("Descrição alterada após calcular a viagem.")
            await page.locator("#f-desc").dispatch_event("change")
            st=await state(page)
            check("alteração no mapa invalida viagem antiga",not st["travel"]["path"] and not st["travel"]["active"])

            # Library and autosave.
            await page.locator("#libName").fill("Meu mundo")
            await page.locator("#btnSaveLib").click()
            check("biblioteca salva mapa","Meu mundo" in await page.locator("#libraryList").inner_text())
            await page.reload()
            st=await state(page)
            check("autosave sobrevive a reload",st["name"]=="Reino de Teste" and st["markerCount"]==3)
            await page.locator("#btnNewSet").click()
            st=await state(page)
            check("novo mapa criado vazio",st["name"]=="Novo mapa" and st["markerCount"]==0)

            # Bound the exponential longest-simple-path search.
            dense_map={
                "app":"mapforge","version":"1.1.0","name":"Grafo denso","counter":20,
                "markers":[{"id":f"n{i}","name":f"Local {i}","type":"vila","desc":"","x":(i%10)*90,"y":(i//10)*300} for i in range(20)],
                "routes":[{"id":f"r{i}_{j}","a":f"n{i}","b":f"n{j}"} for i in range(20) for j in range(i+1,20)]}
            await upload_json(page,"dense-map.json",dense_map)
            await page.wait_for_function("() => document.getElementById('toast').textContent.includes('Mapa importado: Grafo denso')",timeout=5000)
            st=await state(page)
            check("grafo denso não dispara busca exponencial",st["longestPathLimited"] and not st["longestPathComplete"],f'nome={st["name"]}, locais={st["markerCount"]}, limitado={st["longestPathLimited"]}, completo={st["longestPathComplete"]}, toast={await page.locator("#toast").inner_text()}')

            await page.evaluate("""() => {
              localStorage.setItem('mapforge_sets_v1','{json quebrado');
              localStorage.removeItem('mapforge_current_v1');
            }""")
            await page.reload()
            await page.wait_for_function("() => window.MF && window.MF.getState().name === 'Reino de Aurel'",timeout=5000)
            st=await state(page)
            check("armazenamento local corrompido recupera mapa de exemplo",
                  st["name"]=="Reino de Aurel" and st["markerCount"]==7,f'nome={st["name"]}, locais={st["markerCount"]}')

            await page.set_viewport_size({"width":390,"height":844})
            overflow=await page.evaluate("() => document.documentElement.scrollWidth-document.documentElement.clientWidth")
            check("sem overflow horizontal no editor em 390 px",overflow==0,f"overflow={overflow}px")
            await page.locator("#btnTravel").click()
            overflow2=await page.evaluate("() => document.documentElement.scrollWidth-document.documentElement.clientWidth")
            check("sem overflow horizontal na viagem em 390 px",overflow2==0,f"overflow={overflow2}px")
            check("zero erros de JavaScript",len(errors)==0,"; ".join(errors[:3]))

            await browser.close()
            browser=None
    finally:
        if browser is not None:
            await browser.close()
        server.shutdown()
        server.server_close()
        server_thread.join(timeout=2)

    passed=sum(1 for _,ok,_ in CHECKS if ok)
    failed=[name for name,ok,_ in CHECKS if not ok]
    print(f"\n{passed}/{len(CHECKS)} verificações aprovadas — erros de JS: {len(errors)}")
    if failed:
        raise SystemExit("Falhas: "+", ".join(failed))
    print("TUDO OK — bateria end-to-end concluída.")


if __name__=="__main__":
    asyncio.run(main())
