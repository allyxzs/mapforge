# Changelog — MapForge

Todas as mudanças notáveis deste projeto são registradas aqui, em pt-BR.
O formato segue o [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/).

> Registro retrospectivo da versão atual a partir do `README.md`: o README não
> informa a data de lançamento da 1.0.0, por isso nenhuma data é inventada aqui.

## [Não publicado]

### Acessibilidade

- Foco visível ao navegar por teclado (`:focus-visible` com contorno de 3px),
  para deixar claro qual controle está selecionado sem usar o mouse.

## [1.0.0]

### Adicionado

- Mapa do mundo em canvas 960×600 com grade (cada quadrado vale 40 km) e
  bússola: clicar para colocar locais, arrastar marcadores e selecionar para
  editar.
- 8 tipos de local (vila, cidade, masmorra, floresta, lago, montanha, portal
  e tesouro), cada um com ícone pixel art 16×16 desenhado por código.
- Rotas ligando locais pelo mapa ou pelos seletores, com distância em km e
  dias de viagem; rota duplicada é rejeitada e excluir um local remove as
  rotas dele.
- Estatísticas do mapa: total de locais e rotas, km totais, maior rota de
  ponta a ponta e aviso de locais sem rota.
- Viajar em simulação: rota mais curta por Dijkstra, com paradas, distância
  e dias (40 km por dia), avançando passo a passo com o caminho destacado.
- Lista com filtro por tipo e busca por nome; criar, editar, excluir e gerar
  local aleatório (🎲).
- Vários mapas salvos com nome, com autosave no navegador, e biblioteca de
  mapas.
- Exportar/importar JSON próprio (`{app, version, name, markers, routes}`)
  com validação: JSON inválido ou de outro app é rejeitado sem alterar nada.
- Mapa de exemplo genérico "Reino de Aurel", com 7 locais e 8 rotas.
- Arquivo único (`index.html`), zero dependências, sem servidor.

### Verificação registrada no README

- Playwright + headless Chromium: 35/35 verificações, zero erros de JS.
