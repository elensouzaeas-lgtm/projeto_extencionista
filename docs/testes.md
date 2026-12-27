# Testes e validação — Integra 2.0.0

Este documento registra o que foi testado de verdade, como repetir os testes e o que
**não** foi validado. Nenhuma compatibilidade é declarada para navegador que não tenha
sido executado.

## Resumo

| Item | Situação |
| --- | --- |
| Builds geradas | chrome, edge, brave, opera, firefox, safari (28 arquivos e 1 `.zip` cada) |
| Validado em execução real | **Chromium** (Chromium do Playwright 1.66.1) e **Microsoft Edge** (canal `msedge` do Playwright, Edge instalado no Windows) |
| Não validado em execução | Firefox, Brave, Opera, Safari (gerados e revisados, mas não executados) |
| Leitura em voz alta | Lógica validada com `speechSynthesis` simulado (fila, voz pt-BR, eventos, destaque, pausa/retomada, velocidade, erros). **Áudio real e vozes do sistema operacional não foram testados.** |
| Login | Validado contra um Supabase Auth simulado local (`tests/mock_supabase.py`), não contra um projeto Supabase real. |
| Resultado | **42/42** casos no Chromium e **42/42** no Edge (27/12/2026) |
| Gerenciador (Windows) | Instalação, atalhos, perfil com botão fixado, popup real do Supabase, abertura seguinte e remoção validados no Edge 159 (veja abaixo) |

## O que os testes cobrem

Os testes ficam em `tests/`, usam Playwright (somente desenvolvimento) e sobem dois
servidores locais: um site de teste (artigo com menu, anúncio, banner de cookies,
formulário, imagem preguiçosa, links e comentários; página de destino; painel com
formulário; página sem texto) e um Supabase Auth simulado.

São 42 casos, separados por assunto:

- **Login e sessão (17 casos — `tests/casos_auth.py`):** tela inicial (nome **Integra**,
  slogan **Tecnologia que inclui.** e título do popup), login não configurado, validação de
  campos, credenciais inválidas, login com sucesso, mostrar/ocultar
  senha, criar conta (sucesso, aguardando confirmação, validação de senha, e-mail já
  cadastrado), recuperar senha (fluxo e validação), sessão renovada ao abrir, sessão
  expirada sem refresh, refresh inválido encerra a sessão, falta de rede mantém a sessão,
  logout limpa sessão e página, sessão removida em outra janela.
- **Página e recursos originais (4 casos — `tests/casos_pagina.py`):** bloqueio de todos os
  recursos sem login, cinco níveis de tamanho da página (persistência, recarga, limites,
  remoção), alto contraste (fundo preto, texto branco, links amarelos, imagens intactas,
  persistência, desligar), cursor personalizado (3 estilos, imagens 48×48 acessíveis,
  seta/mão/texto, vitória sobre `cursor !important` da página, não bloquear cliques,
  páginas novas, combinação com contraste, desligar, popup não afetado).
- **Leitura em voz alta (7 casos — `tests/casos_fala.py`):** iniciar e concluir, destaque
  acompanhando o trecho e popup atualizado, pausar/continuar/parar, velocidades, erro e
  recuperação, sem suporte no navegador, sem texto na página.
- **Modo de leitura (7 casos — `tests/casos_leitor.py`):** abrir e conferir estrutura,
  conteúdo, limpeza, tipografia, contraste e DOM original preservado; tamanho do texto
  (16–36 px, A−/A+, persistência); fechar por botão, Esc e foco; formas de fechar e
  armadilha de foco; cooperação com zoom, contraste e cursor; página sem conteúdo; leitura
  em voz alta dentro do leitor; leitor e fala exclusivos entre si.
- **Restauração e situações finais (7 casos — `tests/casos_finais.py`):** cancelar
  restauração, restaurar tudo desligado (preferências, página, fala, cursor, contraste,
  tamanho, sessão preservada), restaurar com o leitor aberto, restaurar em várias abas,
  página restrita do navegador (`about:blank`), build não configurada (popup mostra "Login
  ainda não configurado"), navegação para outra página cancela a fala.

Além disso, cada caso falha se aparecer erro de JavaScript não esperado na página ou no
popup. Respostas HTTP 4xx do Supabase simulado nos casos de erro de login são esperadas e
não contam como erro de JavaScript.

## Gerenciador para Windows

O gerenciador (`gerenciador/IntegraGerenciador.exe`) foi validado à parte dos 42 casos, em
27/12/2026, no Windows com Edge 159:

| Verificação | Resultado |
| --- | --- |
| Janela inicial com botão **Instalar e abrir a Integra** | OK (captura de tela conferida) |
| Instalação nova pelo clique no botão principal | OK |
| Cópia da extensão, do executável e do ícone para a pasta isolada de teste | OK (28 arquivos da extensão) |
| Atalhos `Integra.lnk` na área de trabalho e no menu Iniciar | OK |
| Perfil do Edge criado com nome **Integra** e botão A+ fixado | OK |
| Edge aberto maximizado na página de boas-vindas | OK |
| Página publicada no GitHub Pages aberta com a URL real | OK (HTTP 200 na página e no ícone, captura de tela conferida) |
| Clique no botão A+ abrindo o popup com a configuração real do Supabase | OK (tela de login da Integra, na página local e na publicada) |
| Abertura seguinte pelo botão **Abrir a Integra** com o perfil já existente | OK |
| Executável instalado chamado com `--abrir` (mesmo comando do atalho) | OK (abriu em menos de 1 s com o perfil já criado) |
| Janela **Como usar a Integra** | OK (captura de tela conferida) |
| Remoção pelo botão **Remover a Integra** com confirmação | OK (pasta apagada após fechar) |

Limitações desse teste: foi usado um caminho isolado no mesmo computador, não uma instalação
em outra máquina; o caminho de produção (`%LOCALAPPDATA%\Integra` e os atalhos reais da área
de trabalho e do menu Iniciar) tem o mesmo código, mas os atalhos reais não foram acionados
por clique. No lugar deles, o executável instalado na pasta de teste foi chamado com
`--abrir`, que é o comando gravado no atalho. O aviso do SmartScreen em um download real,
antivírus de terceiros, Windows 7/8, Edge Insider e versões futuras do Edge que mudem o
suporte a `--load-extension` não foram testados.

## Como repetir

Requisitos: Python 3.9+ e, para os testes, `pip install playwright pillow` e
`python -m playwright install chromium` (o Edge usa a instalação do Windows).

```powershell
# 1. Build de teste apontando para o Supabase simulado (porta 8787)
$env:INTEGRA_SUPABASE_URL="http://127.0.0.1:8787"
$env:INTEGRA_SUPABASE_ANON_KEY="test-anon-key-0123456789abcdefghijklmnop"
$env:INTEGRA_RECOVERY_REDIRECT_URL="http://127.0.0.1:8787/recovery.html"
python scripts/build.py --out "$env:TEMP\integra-build-teste"

# 2. Executar (chromium = Chromium do Playwright; msedge = Edge instalado)
python -u tests/e2e_playwright.py --ext-dir "$env:TEMP\integra-build-teste" --navegadores chromium,msedge

# Opcional: um navegador só ou alguns casos
python -u tests/e2e_playwright.py --ext-dir "$env:TEMP\integra-build-teste" --navegadores chromium --caso cursor_personalizado,leitor
```

Screenshots e o `relatorio.json` da execução ficam em `%TEMP%\integra-e2e-artefatos`
(ou na pasta indicada em `--artefatos`). O executor sobe o site de teste em
`127.0.0.1:8765` e o Supabase simulado em `127.0.0.1:8787`.

## Resultado da execução

Execução final em 27/12/2026, já com o nome **Integra — Tecnologia que inclui.**, usando a
build de teste apontando para o Supabase simulado (`--navegadores chromium` e depois
`--navegadores msedge`, 42 casos em cada):

| Navegador | Versão usada | Casos | Resultado | Tempo total |
| --- | --- | --- | --- | --- |
| Chromium (Playwright 1.66.1, `channel="chromium"`) | Chromium empacotado com o Playwright | 42 | **42/42** | ~10 min 57 s |
| Microsoft Edge (`channel="msedge"`) | Edge 159.0.4402.78 (Windows) | 42 | **42/42** | ~10 min 47 s |

- Nenhum caso produziu erro de JavaScript inesperado na página ou no popup.
- Os 42 casos passaram individualmente nos dois navegadores, incluindo o novo nome e
  slogan no popup, login/sessão, bloqueio sem login, tamanho da página, alto contraste,
  cursor personalizado nos três estilos, leitura em voz alta (simulada), modo de leitura
  (conteúdo, tamanho, foco, combinações), restauração em uma e em várias abas, página
  restrita, build sem configuração e cancelamento da fala ao navegar.
- Screenshots gerados durante os testes (popup nas telas de login, criar conta, recuperar
  senha, não configurado, aplicativo, confirmação de restauração, restaurado, leitor aberto
  e sem conteúdo, fala lendo/erro/sem suporte; página com contraste, cursor, leitor, leitor
  em alto contraste e fala) ficam na pasta de artefatos da execução
  (`%TEMP%\integra-e2e-artefatos`), com prefixo `chromium-` ou `msedge-`.
- `relatorio.json` na mesma pasta traz caso, duração e erro de cada execução.

A execução acima usa o Supabase simulado. A build final em `dist/` foi gerada com o projeto
Supabase real (`https://nelyowcijjiiequezkdx.supabase.co`). O caso `build_nao_configurada`
continua validando o comportamento de uma build sem configuração.

## Limitações e o que não foi validado

- **Firefox, Brave, Opera e Safari:** as builds foram geradas e os manifestos conferidos
  pelo script de build, mas nenhum deles foi executado. Brave e Opera são Chromium e usam
  a mesma build-base do Chrome, porém não foram abertos; Firefox tem manifesto próprio
  (event page, `gecko.id`, declaração de dados) e Safari precisa ser convertido em app no
  macOS com Xcode (`scripts/build-safari.sh`), o que não foi feito neste ambiente.
- **Voz real:** os testes instalam um `speechSynthesis` falso no mundo isolado do script
  de conteúdo. Eles validam a lógica da extensão, não o áudio, a qualidade da voz nem a
  existência de vozes pt-BR no sistema operacional.
- **Supabase real:** os testes usam um servidor local que imita os endpoints de
  autenticação. Confirmação de e-mail, SMTP, RLS e a página `recovery.html` hospedada
  precisam ser conferidos no seu projeto Supabase (veja `supabase/README.md`).
- **Cursor:** foram conferidos o CSS computado (caminho da imagem e fallback) e o acesso
  HTTP às imagens 48×48. O desenho real do cursor pelo sistema operacional e o
  comportamento em campos nativos/iframes de terceiros não foram verificados.
- **Páginas reais:** o site de teste é controlado. A identificação do conteúdo principal é
  heurística e pode variar em páginas reais muito diferentes.
- **Não validado:** leitores de tela reais (NVDA, VoiceOver, Orca), zoom do navegador
  combinado com o zoom da extensão, instaladores de loja (Chrome Web Store, Edge Add-ons,
  AMO, App Store), Firefox/Safari em dispositivos físicos e sincronização entre
  dispositivos (`storage.sync` com conta do navegador).
