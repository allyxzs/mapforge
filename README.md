# 🗺️ MapForge — Editor de mapa-múndi para jogos

![CI](https://github.com/allyxzs/mapforge/actions/workflows/ci.yml/badge.svg) ![HTML](https://img.shields.io/badge/HTML-5-orange) ![CSS](https://img.shields.io/badge/CSS-3-blue) ![JS](https://img.shields.io/badge/JS-puro-yellow) ![zero dependências](https://img.shields.io/badge/dependências-zero-brightgreen) ![pt-BR](https://img.shields.io/badge/idioma-pt--BR-green) ![arquivo único](https://img.shields.io/badge/arquivo_único-index.html-blueviolet) ![versão](https://img.shields.io/badge/versão-1.1.0-blue) ![MIT](https://img.shields.io/badge/licença-MIT-green)

Desenhe o mapa-múndi do seu jogo direto no navegador — vilas, cidades, masmorras, florestas e portais com rotas ligando tudo — e viaje por ele: o MapForge calcula a rota mais curta e você atravessa o mundo passo a passo. Sem instalar nada, sem servidor.

![Demonstração](assets/demo.gif)

## ✨ O que ele faz

- **Mapa do mundo** — canvas 960×600 com grade (cada quadrado vale 40 km) e bússola; clique para colocar locais, arraste os marcadores para mover, clique para selecionar e editar.
- **8 tipos de local** — vila, cidade, masmorra, floresta, lago, montanha, portal e tesouro, cada um com ícone pixel art 16×16 desenhado por código e cor própria.
- **Rotas** — ligue dois locais clicando neles no mapa (modo “Ligar rota”) ou pelos seletores; cada rota mostra a distância em km e os dias de viagem; rota duplicada é rejeitada; excluir um local remove as rotas dele.
- **Estatísticas do mapa** — total de locais e rotas, km totais de rotas, maior caminho simples sem repetir locais (busca limitada para manter a interface responsiva) e aviso de locais sem rota.
- **Viajar (simulação)** — escolha origem e destino: o MapForge calcula a rota mais curta (algoritmo de Dijkstra), mostra as paradas, a distância e os dias (40 km por dia); inicie a viagem e avance passo a passo até chegar, com o caminho destacado no mapa.
- **Lista com filtros** — filtre os locais por tipo, busque por nome; crie, edite, exclua ou gere um local aleatório (🎲).
- **Vários mapas** — salve quantos mapas quiser com nome, duplique ou exclua; tudo com autosave no navegador.
- **Biblioteca de mapas** — guarde mapas com nome e carregue quando quiser.
- **Exportar / importar** — JSON no formato próprio do MapForge (`{app, version, name, markers, routes}`) com validação estrutural: IDs duplicados, tipos desconhecidos, coordenadas fora do mapa, rotas inválidas e arquivos incompatíveis são rejeitados sem alterar o mapa atual.
- **Mapa de exemplo** — "Reino de Aurel": 7 locais genéricos (Vila do Porto, Cidade de Aurel, Masmorra do Eco, Floresta Verdejante, Lago Espelhado, Pico Nevado e Portal Antigo) e 8 rotas, só para mostrar como tudo funciona. É um exemplo genérico, não faz parte da história canônica do Lia Adventure.

## 🚀 Como usar

1. Abra o site (ou o `index.html` direto no navegador — não precisa de servidor)
2. O mapa de exemplo já abre pronto — clique num marcador para editar nome, tipo e descrição, ou arraste para mover
3. Clique em **🧭 Viajar**, escolha Vila do Porto → Masmorra do Eco, calcule a rota e viaje passo a passo
4. Salve o mapa na biblioteca e exporte em JSON quando quiser guardar

![Editor com o mapa de exemplo](assets/print-editor.png)
![Viagem calculada no mapa](assets/print-viagem.png)

## ⌨️ Atalhos

| Tecla / ação | O que faz |
|---|---|
| Clique num marcador (Selecionar) | Selecionar o local para editar |
| Arrastar marcador | Mover o local no mapa |
| Clique no mapa (Adicionar local) | Colocar um local do tipo escolhido naquele ponto |
| Clique em dois marcadores (Ligar rota) | Criar uma rota entre eles |
| 🎲 Aleatório | Criar um local com nome e tipo sorteados |
| 📏 Calcular rota (Viajar) | Rota mais curta entre origem e destino |
| ➡️ Avançar (Viajar) | Andar um passo da viagem |

## 🛠️ Como funciona

- **Arquivo único** (`index.html`), HTML + CSS + JS puro, **zero dependências**
- Cada mapa é uma lista de locais: `id`, `name`, `desc`, `type` (vila/cidade/masmorra/floresta/lago/montanha/portal/tesouro), `x`, `y` (0–960, 0–600) — e uma lista de rotas: `id`, `a`, `b` (ids dos dois locais)
- A distância de uma rota é a distância em linha reta entre os marcadores, em km (1 px = 1 km); a viagem anda 40 km por dia
- A rota mais curta usa Dijkstra sobre as rotas ligadas; a maior rota simples é calculada por DFS com cache e orçamento de processamento. Acima de 18 locais, essa estatística é suspensa; quando o orçamento termina, o resultado é identificado como parcial
- Os ícones são mapas 16×16 desenhados por código num canvas, com a cor de cada tipo; a Lia usa o mesmo mapa 16×16 do PaletteForge/PixelForge
- Mapas, biblioteca e autosave vivem em `localStorage` (`mapforge_sets_v1`, `mapforge_current_v1` e `mapforge_library_v1`); falhas de armazenamento são informadas e os dados persistidos são validados na inicialização
- Nada é enviado para servidor nenhum — tudo acontece no seu navegador

## ✅ Verificação

Testado com Playwright + Chromium headless. A bateria automatizada cobre editor, rotas, importação validada, persistência, limites de processamento e layout responsivo; ela roda no GitHub Actions:

- mapa de exemplo abre com 7 locais e 8 rotas (2.352 km de rotas no total, maior rota de ponta a ponta com 1.927 km) e nenhum local sem rota;
- mascote Lia desenhado (166 pixels opacos); os 7 ícones do exemplo desenham e são todos diferentes;
- filtro por tipo e busca por nome;
- viagem: rota mais curta Vila do Porto → Masmorra do Eco passa por Cidade de Aurel, Lago Espelhado e Pico Nevado (1.150 km, 29 dias); iniciar a viagem e avançar 4 passos chega ao destino;
- clique no mapa adiciona local (vira órfão e o aviso aparece); editar nome; trocar o tipo altera o desenho; excluir local; local aleatório; ligar rota pelos seletores; rota duplicada rejeitada; excluir rota;
- export JSON válido (download real); JSON de outro app e texto que não é JSON rejeitados sem alterar nada; import de JSON válido cria o mapa;
- biblioteca salva e sobrevive a reload; autosave sobrevive a reload; novo mapa criado vazio;
- layout sem overflow horizontal em 390 px de largura, no editor e na viagem.

Prints e GIF acima são capturas reais do app rodando.

## 🧪 Desenvolvimento e testes

- Requisitos de desenvolvimento: Python 3.12+, Playwright e Chromium (veja `requirements-dev.txt`).
- Execute `python -m pip install -r requirements-dev.txt`, `python -m playwright install chromium` e `python verify.py`.
- `capture.py` gera novamente o GIF e as capturas em `assets/`.
- O workflow do GitHub Actions instala o navegador e executa a bateria real do Playwright em cada push e pull request para `main`.

## ⚠️ Limites honestos

- O JSON é o **formato próprio do MapForge 1.x** — não é o formato de uma engine específica (Godot, Unity, RPG Maker); para usar numa engine é preciso converter. A importação limita arquivos a 2 MB, 500 locais e 2.000 rotas.
- Os dados vivem **só nesse navegador** (localStorage) — trocar de navegador ou limpar os dados apaga tudo. Use o JSON para guardar.
- As distâncias são **em linha reta** entre marcadores — não há terreno, relevo ou obstáculos desviando a rota; a viagem é uma simulação simples, sem encontros ou eventos.
- Os ícones são **desenhos simples em código**, não sprites originais — servem para visualizar o local, não para usar direto no jogo.
- O mapa de exemplo é genérico e não faz parte da história canônica do Lia Adventure.

## 💜 Feito com

MapForge é parte da família Forge — feito para o fluxo de pixel art e música do Lia Adventure, junto com o [BeatForge](https://allyxzs.github.io/beatforge/) (beat maker), o [PixelForge](https://allyxzs.github.io/pixelforge/) (editor de pixel art), o [PaletteForge](https://allyxzs.github.io/paletteforge/) (extrator de paletas), o [TileForge](https://allyxzs.github.io/tileforge/) (mapas em tiles), o [SfxForge](https://allyxzs.github.io/sfxforge/) (efeitos sonoros), o [StoryForge](https://allyxzs.github.io/storyforge/) (diálogos e histórias), o [AnimForge](https://allyxzs.github.io/animforge/) (animações de sprites), o [QuestForge](https://allyxzs.github.io/questforge/) (quests) e o [ItemForge](https://allyxzs.github.io/itemforge/) (itens).

Versão 1.1.0 — endurecimento da importação, persistência mais segura, invalidação de viagens após alterações e proteção contra buscas de caminhos excessivamente caras.

Feito com ♥ e JavaScript puro — seus mapas nunca saem do seu navegador.
