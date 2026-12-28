# Integra — Tecnologia que inclui.

Extensão de acessibilidade para navegador, feita para pessoas idosas e para quem tem
dificuldade de enxergar ou acompanhar textos na web. A versão 2.1.0 parte da extensão
original (tamanho da página e alto contraste) e mantém login, leitura em voz alta, cursor
personalizado, modo de leitura e restauração das configurações. Nesta versão entraram o ícone
novo da Integra (a letra I amarela em um quadrado azul-marinho) e a exclusão da própria conta
pelo popup.

Os pacotes em `dist/packages/` já estão gerados e configurados para o Supabase do projeto.
Eles também ficam disponíveis na página de
[Releases](https://github.com/elensouzaeas-lgtm/projeto_extencionista/releases).

## Usar sem complicação no Windows

Para quem só quer usar a Integra, sem instalar nada à mão, baixe o gerenciador:
[**IntegraGerenciador.exe**](https://github.com/elensouzaeas-lgtm/projeto_extencionista/releases/download/gerenciador-v1.1.0/IntegraGerenciador.exe)

1. Baixe o arquivo e dê dois cliques.
2. Se o Windows mostrar o aviso azul "O Windows protegeu o computador", clique em
   **Mais informações** e depois em **Executar assim mesmo**. O programa ainda não tem
   assinatura digital paga; por isso o aviso aparece.
3. Na janela da Integra aparecem os navegadores instalados, com caixas de marcar. O Edge já
   vem marcado; marque outros que você usa ou clique em **Marcar todos**.
4. Clique no botão grande **Instalar e abrir a Integra** e siga o que aparecer na tela.

O gerenciador copia a extensão para `%LOCALAPPDATA%\Integra`, cria o atalho **Integra** na
área de trabalho e prepara um perfil separado para cada navegador que aceita instalação
automática. No Microsoft Edge (e, em teste, no Brave e no Opera) a extensão entra sozinha, com
o botão da letra I já fixado no alto do navegador. No Google Chrome e no Mozilla Firefox, que
não aceitam esse tipo de instalação automática fora da loja, aparece um passo a passo na tela
com letras grandes; no Firefox ele precisa ser repetido quando o navegador é fechado. Na
primeira vez abre também uma página com os primeiros passos. Depois, basta dar dois cliques no
atalho **Integra**.

O perfil separado não mexe nos navegadores que a pessoa já usa. Funciona no Windows 10 e 11.
Detalhes, limitações, o que foi testado e como compilar estão em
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
- Excluir a própria conta pelo popup, com confirmação em duas etapas: é preciso digitar
  `EXCLUIR` e clicar em **Sim, excluir**. A conta, o perfil e a sessão são apagados; as
  preferências locais do navegador continuam guardadas.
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
`manifest.json` da pasta `dist/firefox` (ou do zip `integra-2.1.0-firefox.zip`). O add-on fica
ativo até fechar o navegador; para instalação permanente é preciso assinar o pacote na AMO.
O Safari precisa ser convertido em app no macOS com Xcode (`scripts/build-safari.sh`).

Mais detalhes em [`docs/instalacao.md`](docs/instalacao.md).

## Login, confirmação de e-mail e recuperação de senha

O projeto Supabase usado é `https://nelyowcijjiiequezkdx.supabase.co`. A chave
`sb_publishable_...` é pública e já está em `config/supabase.json`, em
`supabase/recovery.html` e em `supabase/confirmacao.html`; a chave `service_role` não é usada
em nenhum lugar.

O cadastro está aberto e a confirmação de e-mail está ligada. Quem criar uma conta precisa
abrir o link enviado pelo Supabase antes de entrar.

As duas páginas de autenticação ficam em `supabase/` e são publicadas pelo GitHub Pages:

- nova senha: <https://elensouzaeas-lgtm.github.io/projeto_extencionista/supabase/recovery.html>
- confirmação de e-mail: <https://elensouzaeas-lgtm.github.io/projeto_extencionista/supabase/confirmacao.html>

A página de recuperação usa a URL completa em `recoveryRedirectUrl` no `config/supabase.json`,
porque o Supabase não aceita caminho relativo no `redirect_to`. A página de confirmação é o
destino do link de confirmação do cadastro: ela valida o token no Supabase, só mostra
"E-mail confirmado com sucesso!" depois que o usuário está realmente confirmado e oferece o
botão **Continuar para a Integra**, que abre a página de boas-vindas. Se o link estiver
expirado, já tiver sido usado ou a confirmação falhar, a página explica o que fazer e permite
pedir um novo link por e-mail.

Para as duas funcionarem no projeto real, o painel do Supabase precisa estar configurado em
**Authentication → URL Configuration**:

- **Site URL:** `https://elensouzaeas-lgtm.github.io/projeto_extencionista/supabase/confirmacao.html`
- **Redirect URLs:** a URL de `confirmacao.html` e a URL de `recovery.html`.

O modelo de e-mail de confirmação pode usar o link direto recomendado
`https://elensouzaeas-lgtm.github.io/projeto_extencionista/supabase/confirmacao.html?token_hash={{ .TokenHash }}&type=email`
ou continuar com o `ConfirmationURL` padrão do Supabase, que redireciona para a **Site URL**.
O passo a passo completo, incluindo o que fazer se o editor de modelos estiver bloqueado no
plano gratuito, está em [`supabase/README.md`](supabase/README.md).

O script `supabase/schema.sql` cria a tabela `public.profiles` com Row Level Security e a
função `public.delete_own_account()`, que só o usuário autenticado pode chamar para apagar a
própria conta. Ele pode ser executado de novo sem erro. **Quem já tinha rodado a versão
anterior do schema precisa rodá-lo de novo no SQL Editor do Supabase** para a exclusão de
conta passar a funcionar na extensão; enquanto isso, o popup mostra que a exclusão ainda não
foi ativada no servidor. O painel **Authentication → Users** continua servindo para conferir
contas e apagar alguma conta manualmente.

## Excluir a conta

A exclusão fica no fim da tela do aplicativo, no bloco **Excluir conta**. Ao clicar em
**Excluir conta**, aparece uma caixa pedindo para digitar `EXCLUIR`. O botão **Sim, excluir**
só fica ativo com a palavra certa. Ao confirmar, a extensão chama
`POST /rest/v1/rpc/delete_own_account` com o token da própria pessoa; o banco confere quem é
pelo token e apaga o usuário em `auth.users`, o que remove junto o perfil em
`public.profiles` (chave estrangeira em cascata). Em seguida a extensão limpa a sessão e volta
para a tela de login com a mensagem "Sua conta foi excluída. Você pode criar outra conta
quando quiser.".

A chave `service_role` não é usada em nenhum lugar: a função roda com `security definer`,
fica no schema `public`, tem execução revogada de `public` e `anon` e liberada só para
`authenticated`, e usa `auth.uid()` para apagar apenas a conta de quem chamou. As preferências
locais de acessibilidade não são apagadas junto; se a pessoa criar outra conta no mesmo
navegador, elas continuam lá.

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
`<script>` de `supabase/recovery.html` e de `supabase/confirmacao.html`, rode o build e
atualize as páginas publicadas.

## Estrutura

```
config/          configuração do Supabase e exemplo
manifests/       manifestos de Chromium, Firefox e Safari
scripts/         build, conversão do Safari e geração dos cursores
src/             código da extensão
supabase/        schema.sql, recovery.html, confirmacao.html e instruções do Supabase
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
Resultado da última execução: 45/45 casos no Chromium e 45/45 no Edge na extensão, e 17/17 no
Chromium e 17/17 no Edge na página de confirmação de e-mail. O relatório completo, incluindo o
que não foi validado, está em [`docs/testes.md`](docs/testes.md).

```powershell
$env:INTEGRA_SUPABASE_URL="http://127.0.0.1:8787"
$env:INTEGRA_SUPABASE_ANON_KEY="test-anon-key-0123456789abcdefghijklmnop"
$env:INTEGRA_RECOVERY_REDIRECT_URL="http://127.0.0.1:8787/recovery.html"
python scripts/build.py --out "$env:TEMP\integra-build-teste"
python -u tests/e2e_playwright.py --ext-dir "$env:TEMP\integra-build-teste" --navegadores chromium,msedge
python -u tests/e2e_confirmacao.py --navegadores chromium,msedge
```

## Limitações

Chrome e Edge foram executados nos testes automatizados. Firefox, Brave, Opera e Safari foram
gerados e revisados, mas ainda não foram testados em execução. A leitura em voz alta foi
validada com fala simulada; o áudio real depende das vozes instaladas no sistema. A
identificação do conteúdo principal é heurística e pode variar em páginas fora do padrão.

A exclusão de conta foi validada contra o Supabase simulado. Para funcionar no projeto real,
o `supabase/schema.sql` atualizado precisa ser executado no SQL Editor do Supabase (a chave
publishable não tem permissão para criar a função). O envio real de e-mail de confirmação e
recuperação também depende da configuração de SMTP do projeto no painel do Supabase.

A página de confirmação de e-mail foi validada nos dois fluxos (link com `token_hash` e
redirecionamento padrão com tokens no `#`) contra o Supabase simulado, e a página publicada no
GitHub Pages foi aberta contra o Supabase real com um token inválido, mostrando "Link inválido
ou expirado". O ciclo completo com um e-mail de verdade (cadastro na extensão, chegada da
mensagem e clique no link) ainda não foi executado: depende de configurar a **Site URL**, as
**Redirect URLs**, o modelo de e-mail e o SMTP no painel do Supabase, o que a chave publishable
não altera.

O gerenciador para Windows 1.1.0 foi testado no Edge 159 (instalação nova, abertura pelo atalho
e remoção) e com Chrome 159 presente na máquina; o passo a passo de Chrome, Firefox e Brave e
a lista de navegadores foram conferidos na tela. A instalação automática em Brave e Opera e a
carga manual da extensão pelo passo a passo não foram executadas em execução real. Ele não é
assinado digitalmente e ainda não foi testado em outros computadores ou versões do Windows.
Veja [`gerenciador/README.md`](gerenciador/README.md).

## Privacidade

A extensão guarda apenas preferências no navegador e a sessão em `storage.local`. Páginas
visitadas, histórico e texto lido não são enviados ao Supabase nem a terceiros. O Supabase
recebe somente os dados necessários para login, cadastro, confirmação de e-mail, recuperação de
senha e exclusão da conta. Ao excluir a conta, o e-mail, o perfil, o hash da senha e as sessões
são apagados do Supabase; as preferências locais continuam apenas no navegador. A página de
confirmação não guarda tokens nem e-mail: para lembrar que o link já foi usado naquele
navegador, guarda apenas o hash do token, o id do usuário e a data, por até 30 dias. Veja
[`docs/privacidade.md`](docs/privacidade.md).

## Créditos

Projeto derivado da versão original 1.0.0, com a mesma paleta de cores (creme, azul-marinho,
verde e âmbar), os recursos de tamanho de página e alto contraste e um ícone novo com a letra
I. Consulte quem forneceu o projeto original antes de redistribuir.
