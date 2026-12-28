# Integra — Tecnologia que inclui.

Extensão de acessibilidade para navegador, feita para pessoas idosas e para quem tem
dificuldade de enxergar ou acompanhar textos na web. A versão 2.1.0 mantém login, leitura em
voz alta, cursor personalizado, modo de leitura e restauração das configurações, com o ícone
novo da Integra (a letra I amarela em um quadrado azul-marinho) e a exclusão da própria conta
pelo popup.

Os pacotes em `dist/packages/` já estão gerados e configurados para o Supabase do projeto.
Eles também ficam disponíveis na página de
[Releases](https://github.com/elensouzaeas-lgtm/projeto_extencionista/releases).

## Usar no Windows (gerenciador passo a passo)

> **Atenção — Somente Windows:** O executável `IntegraGerenciador.exe` funciona **apenas no Windows**. Ele **não tem suporte para macOS (MacBook) nem Linux**. Se você usa Mac ou Linux, clique aqui para ir direto ao [**passo a passo de instalação manual**](#instalar-manualmente-windows-macos-e-linux).

No Windows, o gerenciador facilita a extração da extensão e mostra o passo a passo manual na tela para cada navegador:

[**⬇️ Baixar IntegraGerenciador.exe (somente Windows)**](https://github.com/elensouzaeas-lgtm/projeto_extencionista/raw/main/gerenciador/IntegraGerenciador.exe)

1. Clique no link acima para baixar o `IntegraGerenciador.exe` e dê dois cliques nele.
2. Se o Windows mostrar o aviso azul "O Windows protegeu o computador", clique em
   **Mais informações** e depois em **Executar assim mesmo**. O programa ainda não tem
   assinatura digital paga; por isso o aviso aparece.
3. Na janela da Integra aparecem os navegadores suportados (Edge, Chrome, Brave, Opera,
   Firefox e Safari), com caixas de marcar.
4. Marque os navegadores desejados e clique em **Instalar e ver passo a passo**. O
   gerenciador extrai a extensão para `%LOCALAPPDATA%\Integra\Extensao`, cria o atalho
   **Integra** na área de trabalho e exibe as instruções manuais de cada navegador (com botão
   **Voltar** para retornar à lista).

Ao clicar no atalho **Integra** da área de trabalho depois, o gerenciador abre na mesma tela
inicial. Detalhes em [`gerenciador/README.md`](gerenciador/README.md).

## Recursos

- Login com e-mail e senha. Os recursos só são liberados com uma sessão ativa e o e-mail
  confirmado.
- Leitura em voz alta do conteúdo principal da página, com voz pt-BR preferencial, pausa,
  continuação, parada, três velocidades e destaque do trecho que está sendo lido.
- Cursor personalizado em três estilos: amarelo ampliado, preto com contorno branco e branco
  com contorno preto.
- Modo de leitura com título e conteúdo principal, sem menus nem anúncios, botões A−/A+ e
  saída por botão ou Esc.
- Tamanho da página em cinco níveis, alto contraste e restauração das configurações com
  confirmação.
- Excluir a própria conta pelo popup, com confirmação em duas etapas: é preciso digitar
  `EXCLUIR`.

## Instalar manualmente (Windows, macOS e Linux)

Se você usa **macOS (MacBook)**, **Linux**, ou prefere instalar direto pelo navegador no **Windows**, siga os passos abaixo.

Primeiro, baixe e descompacte o pacote `.zip` do seu navegador em [`dist/packages/`](dist/packages/) (ou na página de [Releases](https://github.com/elensouzaeas-lgtm/projeto_extencionista/releases)) em uma pasta fixa — **não mova nem apague essa pasta depois**:

| Navegador | Pacote para baixar | Onde abrir no navegador |
| --- | --- | --- |
| **Google Chrome** | [`integra-2.1.0-chrome.zip`](dist/packages/integra-2.1.0-chrome.zip) | `chrome://extensions` |
| **Microsoft Edge** | [`integra-2.1.0-edge.zip`](dist/packages/integra-2.1.0-edge.zip) | `edge://extensions` |
| **Brave** | [`integra-2.1.0-brave.zip`](dist/packages/integra-2.1.0-brave.zip) | `brave://extensions` |
| **Opera** | [`integra-2.1.0-opera.zip`](dist/packages/integra-2.1.0-opera.zip) | `opera://extensions` |
| **Mozilla Firefox** | [`integra-2.1.0-firefox.zip`](dist/packages/integra-2.1.0-firefox.zip) | `about:debugging#/runtime/this-firefox` |
| **Safari (macOS)** | [`integra-2.1.0-safari.zip`](dist/packages/integra-2.1.0-safari.zip) | Xcode + `Safari → Ajustes → Extensões` |

### Google Chrome
1. Abra `chrome://extensions` na barra de endereços.
2. Ative o **Modo do desenvolvedor** (canto superior direito).
3. Clique em **Carregar sem compactação** e selecione a pasta descompactada (a que contém o `manifest.json`).
4. Clique no ícone de quebra-cabeça na barra do Chrome e fixe a **Integra** no alfinete.

### Microsoft Edge
1. Abra `edge://extensions` na barra de endereços.
2. Ative o **Modo de desenvolvedor** (menu lateral esquerdo ou canto superior).
3. Clique em **Carregar sem compactação** e selecione a pasta descompactada (`manifest.json`).
4. Clique no ícone de quebra-cabeça na barra do Edge e fixe a **Integra**.

### Brave
1. Abra `brave://extensions` na barra de endereços.
2. Ative o **Modo do desenvolvedor** (canto superior direito).
3. Clique em **Carregar sem compactação** e selecione a pasta descompactada (`manifest.json`).
4. Clique no ícone de quebra-cabeça na barra do Brave e fixe a **Integra**.

### Opera
1. Abra `opera://extensions` na barra de endereços.
2. Ative o **Modo do desenvolvedor** (canto superior direito).
3. Clique em **Carregar extensão sem compactação** e selecione a pasta descompactada (`manifest.json`).
4. Fixe o ícone da **Integra** na barra do Opera pelo menu de extensões.

### Mozilla Firefox (140+)
1. Abra `about:debugging#/runtime/this-firefox` na barra de endereços.
2. Clique em **Carregar add-on temporário…** (ou **Carregar complemento temporário…**).
3. Entre na pasta descompactada e selecione o arquivo `manifest.json`.
4. Como é um complemento temporário, o Firefox o remove ao fechar; basta repetir esses passos ao reabrir o navegador.

### Safari (somente macOS / MacBook)
1. Com o Xcode instalado no Mac, gere o projeto a partir do código:
   ```bash
   python3 scripts/build.py --apenas safari --sem-zip
   chmod +x scripts/build-safari.sh
   ./scripts/build-safari.sh
   ```
2. Abra o `.xcodeproj` gerado em `dist/safari-xcode`, selecione seu time em **Signing & Capabilities** e execute com `⌘R`.
3. Ative a extensão em **Safari → Ajustes → Extensões** marcando **Integra**.

Mais detalhes em [`docs/instalacao.md`](docs/instalacao.md).

## Login, confirmação de e-mail e recuperação de senha

O projeto Supabase está configurado em `config/supabase.json`. A extensão não guarda nenhuma
chave secreta. As duas páginas de autenticação ficam em `supabase/` e são publicadas pelo
GitHub Pages:

- nova senha: <https://elensouzaeas-lgtm.github.io/projeto_extencionista/supabase/recovery.html>
- confirmação de e-mail: <https://elensouzaeas-lgtm.github.io/projeto_extencionista/supabase/confirmacao.html>

Quem cria uma conta precisa abrir o link enviado pelo Supabase antes de entrar. A página de
confirmação valida o link no Supabase antes de mostrar sucesso, oferece o botão **Continuar
para a Integra** e, se o link estiver inválido ou tiver expirado, permite pedir um novo link
por e-mail.

Na recuperação de senha, a página de nova senha aceita o redirecionamento padrão do Supabase e
o link direto com `token_hash`, valida o link antes de mostrar o formulário e só altera a senha
depois de falar com o Supabase. Ela tem campos de nova senha e confirmação, botão para mostrar
as senhas, estados de sucesso, link inválido e erro sem detalhes técnicos, e um formulário para
pedir um novo link quando o anterior expira. Links de recuperação que caiam na página de
confirmação são encaminhados para a página de nova senha.

Para o administrador do projeto, o painel do Supabase precisa de:

- **Site URL:** `https://elensouzaeas-lgtm.github.io/projeto_extencionista/supabase/confirmacao.html`
- **Redirect URLs:** a URL de `confirmacao.html` e a URL de `recovery.html`
- **Confirm email** ligado em Authentication → Providers → Email.
- **SMTP próprio** em Authentication → Emails → SMTP Settings (recomendado): o envio padrão do
  Supabase só entrega para membros da equipe do projeto e tem limite de 2 e-mails por hora.

O modelo de e-mail pode continuar sendo o padrão do Supabase. Se quiser usar o link direto
com `token_hash` na confirmação ou na recuperação de senha, os modelos estão em
[`supabase/README.md`](supabase/README.md).

O script `supabase/schema.sql` prepara o banco para os perfis e para a exclusão de conta. Quem
já usava uma versão anterior precisa rodá-lo de novo no SQL Editor do Supabase; sem isso, o
popup avisa que a exclusão ainda não foi ativada no servidor. Instruções em
[`supabase/README.md`](supabase/README.md).

## Excluir a conta

A exclusão fica no fim da tela do aplicativo, no bloco **Excluir conta**. Ao clicar, aparece
uma caixa pedindo para digitar `EXCLUIR`; o botão **Sim, excluir** só fica ativo com a palavra
certa. Ao confirmar, a conta e o perfil são apagados, a sessão é encerrada e o popup volta
para o login. As preferências de acessibilidade guardadas no navegador continuam.

A exclusão só funciona para a própria conta de quem está logado. Se a mensagem for que a
exclusão ainda não foi ativada no servidor, rode o `supabase/schema.sql` atualizado no SQL
Editor.

## Gerar novamente

O build usa apenas Python 3.9 ou mais recente, sem Node nem bibliotecas externas:

```bash
python scripts/build.py
```

O script lê `config/supabase.json`, copia `src/`, monta o `manifest.json` de cada navegador,
gera `shared/config.js` e cria as pastas `dist/<navegador>` e os zips em `dist/packages/`. Para
trocar de projeto Supabase, edite `config/supabase.json`, atualize também as páginas em
`supabase/` e rode o build.

Para gerar o gerenciador de novo, depois do build da extensão:

```powershell
powershell -ExecutionPolicy Bypass -File gerenciador\compilar.ps1
```

## Estrutura

```
config/          configuração do Supabase e exemplo
manifests/       manifestos de Chromium, Firefox e Safari
scripts/         build, conversão do Safari e geração dos ícones e cursores
src/             código da extensão
supabase/        schema.sql, páginas de confirmação e de nova senha, instruções do Supabase
docs/            instalação, privacidade e relatório de testes
tests/           testes ponta a ponta com Playwright
gerenciador/     código, página de boas-vindas e executável do gerenciador para Windows
dist/            build final e pacotes por navegador
```

## Testes

Os testes ficam em `tests/` e usam Playwright com um site local e um Supabase Auth simulado.
Resultado da última execução: 45/45 casos no Chromium e 45/45 no Edge na suíte completa da
extensão (27/12/2026) e 8/8 casos novos ou ajustados de cadastro e exclusão em cada navegador
(28/12/2026), 17/17 no Chromium e 17/17 no Edge na página de confirmação de e-mail, 25/25 na
página de recuperação de senha (uma verificação estática e 12 casos em cada navegador) e 63/63
verificações do gerenciador 1.1.1 com navegadores simulados (28/12/2026). O relatório e as
limitações estão em [`docs/testes.md`](docs/testes.md).

```powershell
python -u tests/e2e_confirmacao.py --navegadores chromium,msedge
python -u tests/e2e_recuperacao.py --navegadores chromium,msedge
```

## Limitações

Chrome e Edge foram executados nos testes automatizados; Firefox, Brave, Opera e Safari foram
gerados, mas não testados em execução. A leitura em voz alta foi validada com fala simulada; o
áudio real depende das vozes instaladas no sistema.

A exclusão de conta, a confirmação de e-mail e a recuperação de senha foram validadas contra o
Supabase simulado. Para funcionar no projeto real, o `supabase/schema.sql` atualizado precisa
ser executado no SQL Editor e o painel precisa estar configurado com a Site URL, as Redirect
URLs e o envio de e-mail (SMTP). O ciclo completo de confirmação e de recuperação com um e-mail
real ainda não foi validado.

O gerenciador para Windows 1.1.1 foi testado no Windows com navegadores simulados (instalação
nova, adicionar outro navegador, atalhos, abertura e remoção). A instalação real no Edge 159 e
a carga manual no Chrome 159 foram validadas na versão 1.1.0. Ele não é assinado digitalmente.
Veja [`gerenciador/README.md`](gerenciador/README.md).

## Privacidade

A extensão guarda apenas preferências no navegador e a sessão local. Páginas visitadas,
histórico e texto lido não são enviados ao Supabase nem a terceiros. As páginas de confirmação
e de recuperação de senha não guardam tokens nem e-mail. Veja
[`docs/privacidade.md`](docs/privacidade.md).

## Créditos

Projeto derivado da versão original 1.0.0, com a mesma paleta de cores (creme, azul-marinho,
verde e âmbar), os recursos de tamanho de página e alto contraste e o ícone novo com a letra
I. Consulte quem forneceu o projeto original antes de redistribuir.
