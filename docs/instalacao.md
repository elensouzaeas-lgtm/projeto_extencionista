# Instalação

Os pacotes em `dist/packages/` já estão gerados com o Supabase do projeto. Cada `.zip` pode
ser descompactado em uma pasta fixa e carregado como extensão sem compactação. As pastas
equivalentes ficam em `dist/<navegador>/`.

> **Importante:** o `IntegraGerenciador.exe` **só funciona no Windows**. No **macOS** e no
> **Linux**, a instalação é feita somente com o `.zip` da extensão. Os mesmos `.zip` servem
> para Windows, macOS e Linux.

## Opção mais simples: página Como instalar a Integra

A forma mais rápida e sem baixar programa é abrir a página
[Como instalar a Integra](https://elensouzaeas-lgtm.github.io/projeto_extencionista/gerenciador/como-instalar.html).
Ela pergunta primeiro o sistema (**Windows**, **macOS (Mac)** ou **Linux**) e depois mostra os
cinco navegadores (Edge, Chrome, Brave, Opera e Firefox) com o passo a passo de descompactação
de cada sistema e o link direto do `.zip` da extensão. No fim, o botão **Voltar aos
navegadores** retorna à lista do sistema. O `.exe` do gerenciador só funciona no Windows; no
Mac e no Linux, a instalação é só com o `.zip`. No Mac, quem usa o Safari precisa converter o
pacote no Xcode (veja abaixo). A página não usa executável e pode ser aberta no computador ou
no celular.

## Baixar o `.zip` para macOS ou Linux

No **macOS** e no **Linux**, baixe apenas o `.zip` do navegador que você usa. Não é preciso
baixar `.exe`. O mesmo pacote funciona no Windows, no macOS e no Linux.

| Navegador | Download direto | Pasta no repositório |
| --- | --- | --- |
| Microsoft Edge | [integra-2.1.0-edge.zip](https://github.com/elensouzaeas-lgtm/projeto_extencionista/releases/download/v2.1.0/integra-2.1.0-edge.zip) | `dist/edge` |
| Google Chrome | [integra-2.1.0-chrome.zip](https://github.com/elensouzaeas-lgtm/projeto_extencionista/releases/download/v2.1.0/integra-2.1.0-chrome.zip) | `dist/chrome` |
| Brave | [integra-2.1.0-brave.zip](https://github.com/elensouzaeas-lgtm/projeto_extencionista/releases/download/v2.1.0/integra-2.1.0-brave.zip) | `dist/brave` |
| Opera | [integra-2.1.0-opera.zip](https://github.com/elensouzaeas-lgtm/projeto_extencionista/releases/download/v2.1.0/integra-2.1.0-opera.zip) | `dist/opera` |
| Mozilla Firefox | [integra-2.1.0-firefox.zip](https://github.com/elensouzaeas-lgtm/projeto_extencionista/releases/download/v2.1.0/integra-2.1.0-firefox.zip) | `dist/firefox` |

No **Mac**, quem usa o **Safari** precisa converter o pacote no Xcode; veja
[Safari (macOS + Xcode)](#safari-macos--xcode).

### Como descompactar

- **macOS:** dê dois cliques no `.zip` no Finder. O Mac cria uma pasta com o nome do arquivo.
  Guarde essa pasta; não apague nem mova depois.
- **Linux:** crie uma pasta nova na pasta Downloads (por exemplo, `integra-chrome`) e escolha
  **Extrair para…** no menu do botão direito, selecionando essa pasta. Pelo Terminal, o
  comando é `unzip integra-2.1.0-chrome.zip -d integra-chrome` (troque `chrome` pelo navegador
  que você baixou). Guarde a pasta; não apague nem mova depois.
- **Windows:** clique com o botão direito no `.zip`, escolha **Extrair tudo...** e depois
  **Extrair**. Guarde a pasta criada.

Depois de descompactar, siga a [instalação manual por navegador](#instalação-manual-por-navegador)
ou use a página [Como instalar a Integra](https://elensouzaeas-lgtm.github.io/projeto_extencionista/gerenciador/como-instalar.html).

## Gerenciador para Windows (opcional, só funciona no Windows)

**Só para Windows.** O `IntegraGerenciador.exe` não abre no macOS nem no Linux. Nesses
sistemas, use o `.zip` da seção anterior.

O gerenciador é um programa pequeno que mostra o mesmo passo a passo em uma janela, para quem
tem pouca prática com computador. Ele não instala nada sozinho, não cria perfis separados e
não abre o navegador.

1. Baixe o
   [`IntegraGerenciador.exe`](https://github.com/elensouzaeas-lgtm/projeto_extencionista/releases/download/gerenciador-v1.2.0/IntegraGerenciador.exe)
   e dê dois cliques.
2. Se aparecer o aviso azul do Windows, clique em **Mais informações** e depois em
   **Executar assim mesmo** (o programa ainda não tem assinatura digital paga).
3. Na janela da Integra aparecem os navegadores encontrados neste computador. Clique no
   navegador que você usa para ver o passo a passo manual. A Integra não instala nada sozinha.
4. Siga os passos na tela: abra a página de extensões do navegador, ligue o **Modo do
   desenvolvedor**, clique em **Carregar sem compactação** e escolha a pasta da extensão. O
   gerenciador guarda a extensão em `%LOCALAPPDATA%\Integra\Extensao`; o botão **Abrir a
   pasta da extensão** mostra onde ela fica.
5. No fim, clique em **Voltar aos navegadores** para ver o passo a passo de outro navegador,
   se quiser. No Firefox, repita os passos quando abrir o navegador de novo.

O gerenciador copia a extensão (build do Edge) e ele mesmo para `%LOCALAPPDATA%\Integra` e cria
o atalho **Integra** na área de trabalho e no menu Iniciar, que abre a mesma tela inicial. Não
cria perfis separados nem abre o navegador. Para desfazer, abra o gerenciador e clique em
**Remover a Integra**. Ele não mexe nas configurações dos navegadores que a pessoa já usa e não
pede senha de administrador. Funciona no Windows 10 e 11 e não é assinado digitalmente.

| Navegador | O que o gerenciador mostra |
| --- | --- |
| Microsoft Edge | Passo a passo manual; a pessoa carrega a extensão no Edge |
| Google Chrome | Passo a passo manual; a pessoa carrega a extensão no Chrome |
| Mozilla Firefox | Passo a passo manual; o complemento temporário precisa ser carregado de novo ao reabrir |
| Brave | Passo a passo manual; a pessoa carrega a extensão no Brave |
| Opera | Passo a passo manual; a pessoa carrega a extensão no Opera |

Se o antivírus ou o Windows bloquearem o `.exe`, use a página **Como instalar a Integra** ou a
instalação manual abaixo; nenhuma das duas precisa de executável. Mais detalhes em
[`gerenciador/README.md`](../gerenciador/README.md).

## Instalação manual por navegador

Vale para **Windows**, **macOS** e **Linux**. Baixe o `.zip` na tabela de
[download direto](#baixar-o-zip-para-macos-ou-linux) ou use o pacote em `dist/packages/`.

| Navegador | Pasta | Pacote no repositório |
| --- | --- | --- |
| Google Chrome | `dist/chrome` | `dist/packages/integra-2.1.0-chrome.zip` |
| Microsoft Edge | `dist/edge` | `dist/packages/integra-2.1.0-edge.zip` |
| Brave | `dist/brave` | `dist/packages/integra-2.1.0-brave.zip` |
| Opera | `dist/opera` | `dist/packages/integra-2.1.0-opera.zip` |
| Mozilla Firefox | `dist/firefox` | `dist/packages/integra-2.1.0-firefox.zip` |
| Safari | `dist/safari` | `dist/packages/integra-2.1.0-safari.zip` (fonte) |

### Chrome, Edge, Brave e Opera

1. Abra `chrome://extensions`, `edge://extensions`, `brave://extensions` ou
   `opera://extensions`. No Opera, use **Carregar extensão sem compactação**.
2. Ative o **Modo do desenvolvedor**.
3. Clique em **Carregar sem compactação** e escolha a pasta descompactada (ou `dist/chrome`,
   `dist/edge`, `dist/brave`, `dist/opera`). Descompacte o `.zip` antes.
4. Fixe o ícone **Integra** na barra do navegador e clique nele para entrar ou criar uma conta.

Para atualizar depois de um build novo, substitua os arquivos da pasta e clique em
**Recarregar** no cartão da extensão. Para publicar nas lojas, envie o `.zip` como item na
Chrome Web Store ou no Edge Add-ons.

### Firefox 140 ou mais recente

1. Abra `about:debugging#/runtime/this-firefox`.
2. Clique em **Carregar add-on temporário…**.
3. Escolha o `manifest.json` dentro de `dist/firefox`.
4. O add-on fica ativo até fechar o Firefox. Ao reabrir, repita os passos 2 e 3.

Para instalação permanente, envie `dist/packages/integra-2.1.0-firefox.zip` para o
[addons.mozilla.org](https://addons.mozilla.org/) e instale pela loja.

### Safari (macOS + Xcode)

1. Gere a build do Safari: `python3 scripts/build.py --apenas safari --sem-zip`.
2. Rode `chmod +x scripts/build-safari.sh` e depois `./scripts/build-safari.sh`.
3. Abra o `.xcodeproj` gerado em `dist/safari-xcode`, escolha seu time em
   **Signing & Capabilities** e execute o app com ⌘R.
4. Ative a extensão em **Safari → Ajustes → Extensões**.

Para distribuir, arquive e envie pelo App Store Connect.

## Depois de instalar

- O popup abre na tela de login. Sem sessão ativa, nenhum recurso é aplicado às páginas.
- Em páginas internas do navegador (`chrome://`, `edge://`, `about:`, etc.) a extensão não pode
  agir; o popup mostra um aviso e mantém os ajustes da conta.
- A leitura em voz alta depende das vozes instaladas no sistema. Sem voz em português, a
  extensão usa a voz padrão; sem nenhuma voz, o popup avisa que a leitura está indisponível.

## Confirmar o e-mail

Com a confirmação de e-mail ligada no Supabase, quem cria uma conta pela extensão recebe um
e-mail com um botão de confirmação. Ao clicar:

1. O navegador abre a página de confirmação publicada no GitHub Pages, primeiro com
   "Estamos verificando seu e-mail...".
2. Se o link for válido, a página mostra "E-mail confirmado com sucesso!", o e-mail cadastrado
   e o botão **Continuar para a Integra**.
3. **Ficar nesta página** cancela o redirecionamento automático, que acontece após 15 segundos.
4. Se o link estiver expirado, já tiver sido usado ou for inválido, a página mostra "Link
   inválido ou expirado" e um formulário para receber um novo link. Se a falha for de rede ou
   do servidor, mostra "Não foi possível confirmar agora", com **Tentar novamente** e o mesmo
   formulário.

Endereços usados:

- confirmação: `https://elensouzaeas-lgtm.github.io/projeto_extencionista/supabase/confirmacao.html`
- nova senha: `https://elensouzaeas-lgtm.github.io/projeto_extencionista/supabase/recovery.html`

No painel do Supabase, a **Site URL** deve ser a página de confirmação e as **Redirect URLs**
devem ter as duas páginas. Se o editor do modelo de e-mail não estiver disponível, o modelo
padrão do Supabase funciona com a Site URL correta. Configuração e teste passo a passo em
[`supabase/README.md`](../supabase/README.md).

## Recuperar a senha

1. No popup da Integra, clique em **Esqueci minha senha**, informe o e-mail da conta e peça o
   link.
2. Abra o link recebido. A página de recuperação valida o link e mostra o formulário
   **Crie uma nova senha**, com o e-mail da conta.
3. Digite a nova senha e repita no campo de confirmação. Use pelo menos 6 caracteres, de
   preferência com letras e números, e uma senha diferente da anterior. O botão
   **Mostrar senhas** ajuda a conferir o que foi digitado.
4. Clique em **Salvar nova senha**. Quando aparecer **Senha alterada com sucesso!**, volte para
   a extensão e entre com a nova senha.
5. Se o link estiver expirado ou já tiver sido usado, a página explica o que aconteceu e
   oferece o formulário **Receber um novo link**. Links de recuperação que caiam na página de
   confirmação são encaminhados para a página de recuperação.

## Excluir a conta

1. Entre na conta e role até o bloco **Excluir conta**.
2. Clique em **Excluir conta** e leia a confirmação.
3. Digite `EXCLUIR` e clique em **Sim, excluir**. Para desistir, clique em **Cancelar** ou
   aperte Esc.
4. Se der certo, o popup volta para o login com a mensagem de que a conta foi excluída.

As preferências de acessibilidade guardadas neste navegador continuam. Se a mensagem for que a
exclusão ainda não foi ativada no servidor, falta rodar o `schema.sql` atualizado no SQL Editor
do Supabase. A conta só pode ser apagada por quem está logado nela; para apagar manualmente,
use **Authentication → Users** no painel.
