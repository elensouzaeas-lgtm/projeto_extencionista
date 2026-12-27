# Integra — Tecnologia que inclui.

Extensão de acessibilidade para navegador, feita para pessoas idosas e para quem tem
dificuldade de enxergar ou acompanhar textos na web. A versão 2.0.0 parte da extensão
original (tamanho da página e alto contraste) e acrescenta login, leitura em voz alta,
cursor personalizado, modo de leitura e restauração das configurações.

Os pacotes em `dist/packages/` já estão gerados e configurados para o Supabase do projeto.
Eles também ficam disponíveis na página de
[Releases](https://github.com/elensouzaeas-lgtm/projeto_extencionista/releases).

## Usar sem complicação no Windows

Para quem só quer usar a Integra, sem instalar nada à mão, baixe o gerenciador:
[**IntegraGerenciador.exe**](https://github.com/elensouzaeas-lgtm/projeto_extencionista/releases/download/gerenciador-v1.0.0/IntegraGerenciador.exe)

1. Baixe o arquivo e dê dois cliques.
2. Se o Windows mostrar o aviso azul "O Windows protegeu o computador", clique em
   **Mais informações** e depois em **Executar assim mesmo**. O programa ainda não tem
   assinatura digital paga; por isso o aviso aparece.
3. Na janela da Integra, clique no botão grande **Instalar e abrir a Integra**.

O gerenciador copia a extensão para `%LOCALAPPDATA%\Integra`, cria o atalho **Integra** na
área de trabalho e abre o Microsoft Edge com a extensão carregada e o botão A+ já fixado no
alto do navegador. Na primeira vez abre também uma página com os primeiros passos. Depois,
basta dar dois cliques no atalho **Integra**.

Ele usa um perfil separado do Edge, só para a Integra, então não mexe no Edge que a pessoa
já usa. Funciona no Windows 10 e 11 com o Microsoft Edge; para Chrome, Brave, Opera, Firefox
e Safari, use a instalação manual abaixo. Detalhes, limitações e como compilar estão em
[`gerenciador/README.md`](gerenciador/README.md).

## Recursos

- Login com e-mail e senha pelo Supabase Auth. Os recursos só são liberados com uma sessão ativa.
- Leitura em voz alta do conteúdo principal da página, com voz pt-BR preferencial, pausa,
  continuação, parada, três velocidades e destaque do trecho que está sendo lido.
- Cursor personalizado em três estilos: amarelo ampliado, preto com contorno branco e branco
  com contorno preto.
- Modo de leitura com título e conteúdo principal, sem menus nem anúncios, botões A−/A+ e
  saída por botão ou Esc.
- Restaurar configurações com confirmação, sem deslogar a conta.
- Tamanho da página em cinco níveis e alto contraste, mantidos da versão 1.0.0.

## Instalar manualmente

Os pacotes para Chrome, Edge, Brave e Opera são carregados como extensão sem compactação.
Baixe o `.zip` do navegador em `dist/packages/` ou na Release, descompacte em uma pasta fixa
e não mova nem apague essa pasta depois.

1. Abra `chrome://extensions`, `edge://extensions`, `brave://extensions` ou
   `opera://extensions`.
2. Ative o **Modo do desenvolvedor**.
3. Clique em **Carregar sem compactação** e escolha a pasta descompactada (aquela que tem o
   `manifest.json`).
4. Fixe o ícone **Integra** na barra do navegador e clique nele para entrar ou criar uma conta.

O Firefox 140+ usa `about:debugging#/runtime/this-firefox` → **Carregar add-on temporário** →
`manifest.json` da pasta `dist/firefox` (ou do zip `integra-2.0.0-firefox.zip`). O add-on fica
ativo até fechar o navegador; para instalação permanente é preciso assinar o pacote na AMO.
O Safari precisa ser convertido em app no macOS com Xcode (`scripts/build-safari.sh`).

Mais detalhes em [`docs/instalacao.md`](docs/instalacao.md).

## Login e recuperação de senha

O projeto Supabase usado é `https://nelyowcijjiiequezkdx.supabase.co`. A chave
`sb_publishable_...` é pública e já está em `config/supabase.json` e em
`supabase/recovery.html`; a chave `service_role` não é usada em nenhum lugar.

O cadastro está aberto e a confirmação de e-mail está ligada. Quem criar uma conta precisa
abrir o link enviado pelo Supabase antes de entrar.

A página de nova senha está no repositório em `supabase/recovery.html` e é publicada pelo
GitHub Pages em:

<https://elensouzaeas-lgtm.github.io/projeto_extencionista/supabase/recovery.html>

Essa URL completa está em `recoveryRedirectUrl` no `config/supabase.json`, porque o Supabase
não aceita caminho relativo no `redirect_to`. Para a recuperação funcionar, ela também precisa
estar cadastrada em **Authentication → URL Configuration → Redirect URLs** no painel do
Supabase, junto com a URL do site. O caminho relativo no repositório continua sendo
`supabase/recovery.html`.

O script `supabase/schema.sql` cria a tabela `public.profiles` com Row Level Security. Ele
pode ser executado de novo sem erro. Os usuários são criados e removidos em
**Authentication → Users** no painel do Supabase.

## Gerar novamente

O build usa apenas Python 3.9 ou mais recente, sem Node nem bibliotecas externas:

```bash
python scripts/build.py
```

O script lê `config/supabase.json`, copia `src/`, monta o `manifest.json` de cada navegador,
gera `shared/config.js`, autoriza somente o host do Supabase em `host_permissions` e cria as
pastas `dist/<navegador>` e os zips em `dist/packages/`. As variáveis `INTEGRA_SUPABASE_URL`,
`INTEGRA_SUPABASE_ANON_KEY` e `INTEGRA_RECOVERY_REDIRECT_URL` substituem os valores do arquivo
quando definidas.

Para trocar de projeto Supabase, edite `config/supabase.json` e as duas variáveis no início do
`<script>` de `supabase/recovery.html`, rode o build e atualize a página de recuperação.

## Estrutura

```
config/          configuração do Supabase e exemplo
manifests/       manifestos de Chromium, Firefox e Safari
scripts/         build, conversão do Safari e geração dos cursores
src/             código da extensão
supabase/        schema.sql, recovery.html e instruções do Supabase
docs/            instalação, privacidade e relatório de testes
tests/           testes ponta a ponta com Playwright
gerenciador/     código, página de boas-vindas e executável do gerenciador para Windows
dist/            build final e pacotes por navegador
```

Para gerar o gerenciador de novo, depois do build da extensão:

```powershell
powershell -ExecutionPolicy Bypass -File gerenciador\compilar.ps1
```

## Testes

Os testes ficam em `tests/` e usam Playwright com um site local e um Supabase Auth simulado.
Resultado da última execução: 42/42 casos no Chromium e 42/42 no Edge. O relatório completo,
incluindo o que não foi validado, está em [`docs/testes.md`](docs/testes.md).

```powershell
$env:INTEGRA_SUPABASE_URL="http://127.0.0.1:8787"
$env:INTEGRA_SUPABASE_ANON_KEY="test-anon-key-0123456789abcdefghijklmnop"
$env:INTEGRA_RECOVERY_REDIRECT_URL="http://127.0.0.1:8787/recovery.html"
python scripts/build.py --out "$env:TEMP\integra-build-teste"
python -u tests/e2e_playwright.py --ext-dir "$env:TEMP\integra-build-teste" --navegadores chromium,msedge
```

## Limitações

Chrome e Edge foram executados nos testes automatizados. Firefox, Brave, Opera e Safari foram
gerados e revisados, mas ainda não foram testados em execução. A leitura em voz alta foi
validada com fala simulada; o áudio real depende das vozes instaladas no sistema. A
identificação do conteúdo principal é heurística e pode variar em páginas fora do padrão.

O gerenciador para Windows foi testado no Edge 159, em uma instalação nova e na abertura
seguinte, incluindo o popup de login e a remoção. Ele não é assinado digitalmente e ainda não
foi testado em outros computadores ou versões do Windows. Veja
[`gerenciador/README.md`](gerenciador/README.md).

## Privacidade

A extensão guarda apenas preferências no navegador e a sessão em `storage.local`. Páginas
visitadas, histórico e texto lido não são enviados ao Supabase nem a terceiros. O Supabase
recebe somente os dados necessários para login, cadastro e recuperação de senha. Veja
[`docs/privacidade.md`](docs/privacidade.md).

## Créditos

Projeto derivado da versão original 1.0.0, com a mesma identidade visual, os mesmos ícones e
os recursos de tamanho de página e alto contraste. Consulte quem forneceu o projeto original
antes de redistribuir.
