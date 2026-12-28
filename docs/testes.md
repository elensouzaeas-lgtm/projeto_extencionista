# Testes e validação — Integra 2.1.0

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
| Exclusão de conta | Validada contra o Supabase simulado (confirmar e cancelar, sucesso com volta ao login, servidor ainda sem a função). **Não validada contra o projeto real**, porque isso depende de rodar o `schema.sql` atualizado no painel do Supabase. |
| Resultado | **45/45** casos no Chromium e **45/45** no Edge (27/12/2026) |
| Gerenciador (Windows) | Versão 1.1.0: lista de navegadores, passo a passo de Chrome/Firefox/Brave, nenhum navegador encontrado, instalação e abertura no Edge real e remoção validados no Edge 159 e com Chrome 159 na máquina (veja abaixo) |

## O que os testes cobrem

Os testes ficam em `tests/`, usam Playwright (somente desenvolvimento) e sobem dois
servidores locais: um site de teste (artigo com menu, anúncio, banner de cookies,
formulário, imagem preguiçosa, links e comentários; página de destino; painel com
formulário; página sem texto) e um Supabase Auth simulado.

São 45 casos, separados por assunto:

- **Login e sessão (20 casos — `tests/casos_auth.py`):** tela inicial (nome **Integra**,
  slogan **Tecnologia que inclui.** e título do popup), login não configurado, validação de
  campos, credenciais inválidas, login com sucesso, mostrar/ocultar
  senha, criar conta (sucesso, aguardando confirmação, validação de senha, e-mail já
  cadastrado), recuperar senha (fluxo e validação), sessão renovada ao abrir, sessão
  expirada sem refresh, refresh inválido encerra a sessão, falta de rede mantém a sessão,
  logout limpa sessão e página, sessão removida em outra janela; exclusão de conta com
  confirmação digitada (palavra errada não libera, `EXCLUIR` libera, cancelar fecha), exclusão
  com sucesso (conta some do Supabase simulado, sessão local apagada, recursos desligados na
  página, popup volta ao login com a mensagem de conta excluída) e servidor sem a função
  `delete_own_account` (erro amigável, sessão mantida, nada apagado).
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
  página restrita do navegador (`about:blank`), build não configurada (o teste copia
  `scripts/`, `src/` e `manifests/` para uma pasta temporária sem `config/supabase.json`,
  roda o build lá e confere o popup mostrando "Login ainda não configurado"), navegação para
  outra página cancela a fala.

Além disso, cada caso falha se aparecer erro de JavaScript não esperado na página ou no
popup. Respostas HTTP 4xx do Supabase simulado nos casos de erro esperado (credenciais
inválidas, sessão expirada, refresh inválido e servidor sem a função de exclusão) não contam
como erro de JavaScript.

## Gerenciador para Windows

O gerenciador 1.1.0 (`gerenciador/IntegraGerenciador.exe`) foi validado à parte dos 45 casos,
em 27/12/2026, no Windows com Edge 159.0.4402.78 e Chrome 159.0.8154.113. Os testes de tela
usaram uma pasta isolada no lugar de `%LOCALAPPDATA%\Integra`, as variáveis
`INTEGRA_GERENCIADOR_BASE`, `INTEGRA_GERENCIADOR_URL`, `INTEGRA_GERENCIADOR_NAVEGADORES` e
`INTEGRA_GERENCIADOR_NAO_ABRIR=1` (para não abrir navegador nem o Explorer de verdade), e o
teste real do Edge abriu o navegador de verdade com um perfil separado de teste.

| Verificação | Resultado |
| --- | --- |
| Janela inicial com Edge e Chrome detectados, caixas de marcar, **Marcar todos**, **Desmarcar todos**, botão principal, **Como usar a Integra** e **Remover a Integra** | OK (capturas de tela conferidas) |
| Lista com os cinco navegadores (Edge, Chrome, Brave, Opera e Firefox simulados) e marcação de todos | OK (captura de tela conferida) |
| Só Chrome marcado: passo a passo do Chrome, mensagem "Pronto! Siga o passo a passo para instalar a Integra." e fechamento automático | OK (captura de tela conferida) |
| Chrome e Firefox marcados com Edge: passo a passo do Chrome e depois o do Firefox, um após o outro, e depois o Edge | OK (capturas de tela conferidas) |
| Brave simulado com o caminho do Chrome: tentativa automática não encontra a extensão no registro do perfil, cai no passo a passo do Brave e mantém a pasta `Navegador-brave` | OK (captura de tela conferida) |
| Nenhum navegador encontrado (`nenhum`): mensagem explicando, botão principal desligado e link para baixar o Edge | OK (captura de tela conferida) |
| Instalação nova no Edge real em pasta isolada: cópia da extensão (28 arquivos), do executável e do ícone, atalhos, perfil `Navegador` com o nome **Integra** e o botão da letra I fixado na barra | OK |
| Edge real aberto maximizado na página de boas-vindas publicada no GitHub Pages, com o ícone e os textos novos | OK (captura de tela conferida depois de publicar a página: URL do GitHub Pages, ícone da letra I na página e na barra do navegador, textos novos) |
| Executável instalado chamado com `--abrir` (mesmo comando do atalho) no Edge real | OK (abriu em menos de 1 s) |
| `--abrir` com só o Chrome marcado | OK (mostrou o passo a passo do Chrome e saiu com código 0 ao fechar) |
| Janela **Como usar a Integra** | OK (captura de tela conferida) |
| Remoção pelo botão **Remover a Integra** com confirmação | OK (apagou `Navegador`, `Navegador-brave`, `Navegador-opera`, `selecao.txt`, extensão e atalhos) |
| Popup de login com a configuração real do Supabase aberto pelo botão da extensão | Validado na versão 1.0.0 do gerenciador (ainda com o ícone antigo "A+"); não repetido na 1.1.0 |

Limitações desse teste: foi usado um caminho isolado no mesmo computador, não uma instalação
em outra máquina; o caminho de produção (`%LOCALAPPDATA%\Integra` e os atalhos reais da área
de trabalho e do menu Iniciar) tem o mesmo código, mas os atalhos reais não foram acionados
por clique. No lugar deles, o executável instalado na pasta de teste foi chamado com
`--abrir`, que é o comando gravado no atalho. A instalação automática em Brave e Opera de
verdade não foi executada (não havia esses navegadores na máquina); o Brave foi simulado com
o executável do Chrome só para provocar o caminho de reserva. Os botões **Abrir o Google
Chrome** e **Abrir o Mozilla Firefox** do passo a passo não abriram o navegador de verdade
por causa de `INTEGRA_GERENCIADOR_NAO_ABRIR=1`; a carga da extensão pelo passo a passo dentro
do Chrome e do Firefox também não foi executada. O aviso do SmartScreen em um download real,
antivírus de terceiros, Windows 7/8, Edge Insider e versões futuras que mudem o suporte a
`--load-extension` não foram testados.

Na versão 1.0.0, no mesmo Windows com Edge 159, também tinham sido validados: a página de
boas-vindas aberta pela URL publicada, o clique no botão da extensão abrindo o popup de login
com o Supabase real e a abertura seguinte pelo perfil já criado.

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

Execução final em 27/12/2026, já com o ícone novo e a exclusão de conta, usando a build de
teste apontando para o Supabase simulado (`--navegadores chromium,msedge`, 45 casos em cada
navegador):

| Navegador | Versão usada | Casos | Resultado | Tempo total |
| --- | --- | --- | --- | --- |
| Chromium (Playwright 1.66.1, `channel="chromium"`) | Chromium empacotado com o Playwright | 45 | **45/45** | 11 min 39 s (698,9 s de testes) |
| Microsoft Edge (`channel="msedge"`) | Edge 159.0.4402.78 (Windows) | 45 | **45/45** | 11 min 36 s (695,8 s de testes) |

A execução inteira levou 23 min 17 s (22:55 às 23:18). A soma das durações dos casos é um
pouco menor que o relógio de parede por causa da preparação e do fechamento de cada caso.

- Nenhum caso produziu erro de JavaScript inesperado na página ou no popup.
- Os 45 casos passaram individualmente nos dois navegadores, incluindo os três casos novos de
  exclusão de conta, o popup com o ícone novo, login/sessão, bloqueio sem login, tamanho da
  página, alto contraste, cursor personalizado nos três estilos, leitura em voz alta
  (simulada), modo de leitura (conteúdo, tamanho, foco, combinações), restauração em uma e em
  várias abas, página restrita, build sem configuração e cancelamento da fala ao navegar.
- Screenshots gerados durante os testes (popup nas telas de login, criar conta, recuperar
  senha, não configurado, aplicativo, exclusão de conta com confirmação, confirmação de
  restauração, restaurado, leitor aberto e sem conteúdo, fala lendo/erro/sem suporte; página
  com contraste, cursor, leitor, leitor em alto contraste e fala) ficam na pasta de artefatos
  da execução (`%TEMP%\integra-e2e-artefatos`), com prefixo `chromium-` ou `msedge-`.
- `relatorio.json` na mesma pasta traz caso, duração e erro de cada execução.

A execução acima usa o Supabase simulado. A build final em `dist/` foi gerada com o projeto
Supabase real (`https://nelyowcijjiiequezkdx.supabase.co`). O caso `build_nao_configurada`
continua validando o comportamento de uma build sem configuração.

## Limitações e o que não foi validado

- **Exclusão de conta no projeto real:** a função `public.delete_own_account()` e o fluxo do
  popup foram validados contra o mock. O projeto real só terá a função depois de rodar o
  `supabase/schema.sql` atualizado no SQL Editor; até lá o popup mostra que a exclusão ainda
  não foi ativada. A exclusão real de uma conta de teste, com o token real, não foi feita.
- **Confirmação de e-mail e recuperação de senha reais:** o envio de e-mail pelo Supabase
  (SMTP), a página `recovery.html` publicada e as URLs de redirecionamento no painel precisam
  ser conferidos no projeto real. Não foram validados.
- **Firefox, Brave, Opera e Safari:** as builds foram geradas e os manifestos conferidos
  pelo script de build, mas nenhum deles foi executado. Brave e Opera são Chromium e usam
  a mesma build-base do Chrome, porém não foram abertos; Firefox tem manifesto próprio
  (event page, `gecko.id`, declaração de dados) e Safari precisa ser convertido em app no
  macOS com Xcode (`scripts/build-safari.sh`), o que não foi feito neste ambiente.
- **Voz real:** os testes instalam um `speechSynthesis` falso no mundo isolado do script
  de conteúdo. Eles validam a lógica da extensão, não o áudio, a qualidade da voz nem a
  existência de vozes pt-BR no sistema operacional.
- **Supabase real:** os testes usam um servidor local que imita os endpoints de
  autenticação e a RPC de exclusão. RLS, SMTP e a página `recovery.html` hospedada precisam
  ser conferidos no seu projeto Supabase (veja `supabase/README.md`).
- **Cursor:** foram conferidos o CSS computado (caminho da imagem e fallback) e o acesso
  HTTP às imagens 48×48. O desenho real do cursor pelo sistema operacional e o
  comportamento em campos nativos/iframes de terceiros não foram verificados.
- **Páginas reais:** o site de teste é controlado. A identificação do conteúdo principal é
  heurística e pode variar em páginas reais muito diferentes.
- **Gerenciador:** a instalação automática em Brave e Opera, a carga da extensão pelo passo a
  passo dentro do Chrome e do Firefox e o uso em outro computador ou versão do Windows não
  foram validados (veja a seção do gerenciador e `gerenciador/README.md`).
- **Não validado:** leitores de tela reais (NVDA, VoiceOver, Orca), zoom do navegador
  combinado com o zoom da extensão, instaladores de loja (Chrome Web Store, Edge Add-ons,
  AMO, App Store), Firefox/Safari em dispositivos físicos e sincronização entre
  dispositivos (`storage.sync` com conta do navegador).
