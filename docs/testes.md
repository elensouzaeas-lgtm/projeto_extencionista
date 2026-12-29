# Testes e validação

Este documento registra o que foi testado, como repetir os testes e o que não foi validado.
Nenhuma compatibilidade é declarada para navegador que não tenha sido executado.

## Resumo

| Item | Situação |
| --- | --- |
| Builds geradas | chrome, edge, brave, opera, firefox e safari; só Chromium e Edge foram executados |
| Extensão 2.1.0 | **45/45** casos no Chromium e **45/45** no Edge (27/12/2026) na suíte completa; **8/8** casos novos ou ajustados de cadastro e exclusão em cada navegador (28/12/2026), contra um Supabase Auth simulado |
| Página de confirmação de e-mail | **17/17** no Chromium e **17/17** no Edge (28/12/2026): 1 verificação estática e 16 casos de navegador contra um Supabase Auth simulado em memória |
| Página de recuperação de senha | **25/25** no total (28/12/2026): 1 verificação estática e 12 casos em cada navegador (Chromium e Edge) contra um Supabase Auth simulado em memória |
| Páginas publicadas | Abertas no Chromium e no Edge contra o Supabase real: sem link, a confirmação mostrou "Link de confirmação não encontrado" e a recuperação, "Link de recuperação não encontrado"; com token inválido, as duas mostraram "Link inválido ou expirado" |
| Página Como instalar a Integra | **615/615** verificações no Chromium (28/12/2026), em tela de computador e de celular: tela inicial com Windows, macOS (Mac) e Linux e aviso em destaque de que o `.exe` só funciona no Windows; os 15 tutoriais (3 sistemas × 5 navegadores) com a extração certa de cada sistema, link direto do `.zip` na Release v2.1.0, link opcional do gerenciador 1.2.0 só no Windows, caixa do Safari no Mac, botões Voltar aos navegadores e Voltar ao início, Escape em dois níveis, foco, alvos de 44 px, ausência de rolagem horizontal e link na página de boas-vindas; a página publicada no GitHub Pages também foi aberta no Chromium, com os três sistemas e os quinze tutoriais funcionando e os downloads respondendo 200 |
| Gerenciador para Windows 1.2.0 | **150/150** verificações com os cinco navegadores simulados (28/12/2026): tela inicial, guia manual de cada navegador, botão Voltar aos navegadores, nenhum navegador aberto, nenhum perfil ou seleção, extração da extensão, atalhos, Como usar, nenhum navegador encontrado, `--abrir` e remoção |
| Antivírus (Microsoft Defender) | **Sem detecções** (28/12/2026) em `src/popup.html`, nos seis pacotes `.zip`, no executável do gerenciador, no `.zip` do gerenciador, no pacote do repositório, no `.zip` do `main` baixado do GitHub e nos nove arquivos baixados das Releases `v2.1.0` e `gerenciador-v1.2.0`, depois de simplificar os comentários HTML que geravam o falso positivo `Trojan:Script/Wacatac.B!ml` |
| Gerenciador para Windows 1.1.0 (histórico) | Validado no Windows com Edge 159 e Chrome 159: telas, instalação no Edge em pasta isolada, abertura pelo atalho e remoção; carregamento manual da extensão validado no Edge 159 e no Chrome 159 |
| Não validado | Firefox, Brave, Opera e Safari em execução; os passo a passos da página em computadores com macOS ou Linux reais; envio real de e-mail (SMTP); ciclo completo de confirmação e de recuperação de senha com e-mail real; exclusão de conta no projeto real |

## O que foi testado

- **Extensão (51 casos nos testes de ponta a ponta; 8/8 dos casos de cadastro e exclusão
  repetidos em 28/12/2026 em cada navegador):** login, criação de conta, recuperação de
  senha, sessão (renovação, expiração e saída), bloqueio dos recursos sem login, tamanho da
  página, alto contraste, cursor personalizado, leitura em voz alta com fala simulada, modo de
  leitura, restauração das configurações, página restrita do navegador e exclusão de conta
  contra o Supabase simulado (confirmação, cancelamento, sucesso, servidor sem a função e nova
  conta com o mesmo e-mail). Os casos de cadastro também cobrem limite de e-mails, endereço
  não autorizado, erro do servidor, e-mail já cadastrado e criação de contas por e-mail
  desativada.
- **Página de confirmação de e-mail (16 casos de navegador):** os dois formatos de retorno do
  Supabase (link direto com `token_hash` e redirecionamento padrão com tokens no `#`);
  verificação, sucesso com redirecionamento automático e cancelamento, já confirmado, link
  inválido ou expirado, página sem link, erros de rede, de servidor e excesso de tentativas,
  nova tentativa, formulário de novo link (incluindo limite de e-mails, limite de requisições,
  endereço não autorizado e falhas do servidor), limpeza da URL, armazenamento local sem
  tokens ou e-mail, acessibilidade (foco, contraste, alvos de toque, movimento reduzido) e
  telas de 390 px e 320 px sem rolagem horizontal.
- **Página de recuperação de senha (12 casos de navegador):** os dois formatos de retorno do
  Supabase (link direto com `token_hash` e redirecionamento padrão com tokens no `#`), criação
  da nova senha, senha curta ou diferente, erros de senha fraca ou igual à antiga, erros de
  rede, servidor e excesso de tentativas, nova tentativa, sessão expirada, links inválidos,
  expirados, usados, de outro tipo ou ausentes, pedido de novo link (incluindo limite de
  e-mails, limite de requisições e endereço não autorizado), limpeza da URL, armazenamento
  local sem tokens ou cookies, encerramento da sessão temporária, encaminhamento de links de
  recuperação que caem na página de confirmação, acessibilidade (foco, contraste, alvos de
  toque, movimento reduzido) e telas de 390 px e 320 px sem rolagem horizontal.
- **Páginas publicadas:** as URLs do GitHub Pages foram abertas no Chromium e no Edge. Sem
  link, a confirmação mostrou "Link de confirmação não encontrado" e a recuperação, "Link de
  recuperação não encontrado". Com um token falso, o Supabase real respondeu recusando o token
  e as páginas mostraram "Link inválido ou expirado" com o formulário de novo link, a URL limpa
  e sem erro de JavaScript.
- **Página Como instalar publicada:** em 28/12/2026, a URL do GitHub Pages foi aberta no
  Chromium: ícone carregado, os três sistemas e os quinze tutoriais abrindo e voltando pelos
  botões **Voltar aos navegadores** e **Voltar ao início** e por Escape, sem erros de
  JavaScript. Os cinco links de `.zip` da Release `v2.1.0` e os dois arquivos do gerenciador
  `1.2.0` responderam 200; os arquivos baixados foram verificados com o Microsoft Defender,
  sem detecções. As páginas `boas-vindas.html` e a inicial do projeto também responderam 200.
- **Página Como instalar a Integra (615 verificações no Chromium):** tela inicial com os três
  sistemas e o aviso em destaque de que o `.exe` só funciona no Windows; para cada sistema
  (Windows, macOS e Linux), a lista com os cinco navegadores, os avisos do `.exe` no Mac e no
  Linux, o link opcional do gerenciador 1.2.0 e a caixa do Safari (Xcode) no Mac; para cada um
  dos 15 tutoriais, só a extração daquele sistema visível (Windows com **Extrair tudo...**,
  Mac com dois cliques no `.zip`, Linux com **Extrair para…** em uma pasta nova ou `unzip`), endereço certo do
  navegador, link direto do `.zip` na Release v2.1.0, aviso do Firefox temporário, título da
  aba, foco no tutorial e volta pelo botão **Voltar aos navegadores** para a lista do mesmo
  sistema com o foco no botão certo; Escape em dois níveis (tutorial → navegadores → tela
  inicial), contorno de foco visível, tela de celular de 390 px sem rolagem horizontal e com
  alvos de pelo menos 44 px em todos os sistemas e tutoriais, e link da página de boas-vindas
  abrindo a página nova.
- **Gerenciador 1.2.0 (150 verificações com os cinco navegadores simulados):** tela inicial
  com os navegadores encontrados, abertura do guia manual de cada um e volta pela tela inicial
  pelo botão **Voltar aos navegadores**, textos e endereços de cada navegador, nenhum navegador
  aberto, nenhum perfil separado nem arquivo de seleção, extração da extensão e do executável,
  atalhos da área de trabalho e do menu Iniciar, **Como usar a Integra**, aviso quando nenhum
  navegador é encontrado, `--abrir` abrindo a tela inicial sem abrir navegador e remoção
  apagando todos os arquivos e a pasta da Integra.
- **Antivírus:** o Microsoft Defender atualizado neste computador acusava
  `Trojan:Script/Wacatac.B!ml` em `popup.html`, nos pacotes `.zip`, no executável do gerenciador
  e no pacote do repositório que continham o arquivo. Depois de simplificar os comentários HTML
  de `src/popup.html` e gerar de novo os pacotes, o executável, o `.zip` do gerenciador, o
  pacote do repositório e os arquivos da Release, a varredura não teve detecções.
- **Gerenciador 1.1.0 (histórico):** janela com a lista de navegadores, passo a passo simulado,
  nenhum navegador encontrado, instalação no Edge real em pasta isolada, atalhos, abertura pelo
  atalho e remoção; carregamento manual da extensão no Edge 159 e no Chrome 159.

## Como repetir

Requisitos: Python 3.9+ e, para os testes, `pip install playwright pillow` e
`python -m playwright install chromium`. O Edge usa a instalação do Windows.

```powershell
# Extensão: build de teste apontando para o Supabase simulado (porta 8787)
$env:INTEGRA_SUPABASE_URL="http://127.0.0.1:8787"
$env:INTEGRA_SUPABASE_ANON_KEY="test-anon-key-0123456789abcdefghijklmnop"
$env:INTEGRA_RECOVERY_REDIRECT_URL="http://127.0.0.1:8787/recovery.html"
python scripts/build.py --out "$env:TEMP\integra-build-teste"
python -u tests/e2e_playwright.py --ext-dir "$env:TEMP\integra-build-teste" --navegadores chromium,msedge

# Páginas de confirmação de e-mail e de recuperação de senha (não precisam de build)
python -u tests/e2e_confirmacao.py --navegadores chromium,msedge
python -u tests/e2e_recuperacao.py --navegadores chromium,msedge

# Página Como instalar a Integra (não precisa de build)
python -u tests/e2e_como_instalar.py
```

Os testes da extensão usam `tests/mock_supabase.py` e gravam capturas e `relatorio.json` em
`%TEMP%\integra-e2e-artefatos`. Os das páginas de confirmação e de recuperação usam
`tests/confirmacao_apoio.py` e gravam em `%TEMP%\integra-confirmacao-artefatos` e
`%TEMP%\integra-recuperacao-artefatos`; as chamadas ao domínio do Supabase são interceptadas
pelo próprio Playwright. As execuções podem receber `--navegadores chromium` ou
`--navegadores msedge` para rodar um navegador só. O teste `tests/e2e_como_instalar.py` abre a
página local `gerenciador/como-instalar.html` no Chromium e grava capturas em
`%TEMP%\integra-como-instalar-artefatos`; ele confere os links, mas não baixa os `.zip`.

## Limitações

- **Supabase simulado:** login, exclusão de conta e as páginas de confirmação e de recuperação
  de senha foram validados contra servidores simulados. O projeto real precisa das
  configurações descritas em `supabase/README.md` (Site URL, Redirect URLs, `schema.sql` e
  SMTP).
- **E-mail real:** o envio de e-mail pelo Supabase e os ciclos completos de confirmação e de
  recuperação de senha com um e-mail de verdade não foram executados. Os testes nas páginas
  publicadas cobriram apenas os estados sem link e de link inválido contra o servidor real. O
  envio padrão do Supabase tem limite de 2 e-mails por hora no projeto inteiro e só entrega
  para membros da equipe; para atender qualquer pessoa, configure um SMTP próprio.
- **Navegadores:** somente Chromium e Edge foram executados. Firefox, Brave, Opera e Safari
  foram gerados e revisados, mas não testados em execução.
- **Voz e acessibilidade:** a leitura em voz alta foi testada com fala simulada, não com áudio
  real. Leitores de tela, zoom do navegador e lojas de aplicativos não foram testados.
- **Gerenciador:** a versão 1.2.0 foi testada em um computador com Windows e os cinco
  navegadores simulados; Brave, Opera e Firefox não foram executados de verdade. O
  carregamento manual da extensão no Edge 159 e no Chrome 159 foi validado na versão 1.1.0. O
  executável não é assinado digitalmente; o SmartScreen pode mostrar aviso na primeira execução.
- **Página Como instalar a Integra:** testada no Chromium em tela de computador e de celular;
  os passo a passos de Mac e Linux não foram executados nesses sistemas; não foi executada em
  Firefox, Safari nem com leitores de tela. Os downloads da Release foram verificados à parte
  com o Microsoft Defender.
- **Antivírus:** a verificação foi feita com o Microsoft Defender atualizado neste computador
  em 28/12/2026; outros antivírus e versões futuras do Defender não foram testados.
