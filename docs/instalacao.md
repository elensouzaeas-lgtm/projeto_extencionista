# Instalação

Os pacotes em `dist/packages/` já estão gerados com o Supabase do projeto. Cada `.zip` pode
ser descompactado em uma pasta fixa e carregado como extensão sem compactação. As pastas
equivalentes ficam em `dist/<navegador>/`.

## Opção mais simples no Windows: gerenciador

Para quem tem pouca prática com computador, o gerenciador instala a extensão no Microsoft Edge
sem precisar entrar na página de extensões. Nos outros navegadores instalados, ele mostra um
passo a passo na tela:

1. Baixe o
   [`IntegraGerenciador.exe`](https://github.com/elensouzaeas-lgtm/projeto_extencionista/releases/download/gerenciador-v1.1.0/IntegraGerenciador.exe)
   e dê dois cliques.
2. Se aparecer o aviso azul do Windows, clique em **Mais informações** e depois em
   **Executar assim mesmo**.
3. Na janela da Integra, aparecem os navegadores encontrados neste computador. O Edge já vem
   marcado. Marque os outros que você usa ou clique em **Marcar todos**.
4. Clique no botão grande **Instalar e abrir a Integra** e siga o que aparecer na tela.

O gerenciador guarda a extensão em `%LOCALAPPDATA%\Integra\Extensao`, usa um perfil separado
só para a Integra (com o nome **Integra**) em cada navegador que aceita instalação automática
(Edge, e em teste Brave e Opera) e cria o atalho **Integra** na área de trabalho e no menu
Iniciar. O atalho abre o navegador automático principal marcado. Nas próximas vezes, basta
clicar nesse atalho. Para desfazer, abra o gerenciador e clique em **Remover a Integra** no
canto de baixo da janela.

| Navegador | O que o gerenciador faz |
| --- | --- |
| Microsoft Edge | Instalação automática em perfil separado (validada) |
| Google Chrome | Passo a passo manual na tela: abre `chrome://extensions` e a pasta da extensão |
| Mozilla Firefox | Passo a passo manual na tela: abre `about:debugging`, add-on temporário; repetir ao reabrir |
| Brave | Tenta instalação automática em perfil separado (em teste) e, se a extensão não aparecer no perfil, mostra o passo a passo |
| Opera | Igual ao Brave: tentativa automática (em teste) com passo a passo de reserva |

No Chrome e no Firefox a pessoa carrega a extensão no perfil normal do navegador; o gerenciador
não mexe nas configurações desses navegadores. O perfil separado do Edge (e o de Brave e
Opera, quando usado) não mostra os favoritos, as abas e as senhas dos navegadores que a pessoa
já usa. O gerenciador funciona no Windows 10 e 11 e não é assinado digitalmente. Mais detalhes,
limitações e o que foi testado em [`gerenciador/README.md`](../gerenciador/README.md).

## Instalação manual por navegador

Use este caminho para Chrome, Firefox, Safari, ou para instalar a extensão no perfil comum do
Edge, do Brave ou do Opera.

| Navegador | Pasta | Pacote |
| --- | --- | --- |
| Google Chrome | `dist/chrome` | `dist/packages/integra-2.1.0-chrome.zip` |
| Microsoft Edge | `dist/edge` | `dist/packages/integra-2.1.0-edge.zip` |
| Brave | `dist/brave` | `dist/packages/integra-2.1.0-brave.zip` |
| Opera | `dist/opera` | `dist/packages/integra-2.1.0-opera.zip` |
| Mozilla Firefox | `dist/firefox` | `dist/packages/integra-2.1.0-firefox.zip` |
| Safari | `dist/safari` | `dist/packages/integra-2.1.0-safari.zip` (fonte) |

Chrome e Edge passaram pelos testes automatizados. Brave, Opera, Firefox e Safari usam a mesma
base de código, mas não foram executados nos testes; trate esses pacotes como beta até testar
no seu navegador. O Firefox 140+ tem manifesto próprio e o Safari precisa ser convertido no
macOS com o Xcode.

## Chrome, Edge, Brave e Opera

O procedimento é o mesmo nos quatro navegadores; muda só o endereço da página de extensões.

1. Abra `chrome://extensions`, `edge://extensions`, `brave://extensions` ou
   `opera://extensions`. No Opera, use **Carregar extensão sem compactação**.
2. Ative o **Modo do desenvolvedor**.
3. Clique em **Carregar sem compactação** e escolha a pasta descompactada (ou
   `dist/chrome`, `dist/edge`, `dist/brave`, `dist/opera`). Descompacte o `.zip` antes; não
   selecione o arquivo `.zip` diretamente.
4. Fixe o ícone **Integra** na barra do navegador (menu de peças → fixar).
5. Clique no ícone, entre com e-mail e senha ou crie uma conta.

Para atualizar depois de um build novo, substitua os arquivos da pasta e clique em
**Recarregar** no cartão da extensão. As preferências e a sessão continuam salvas.

Para publicar nas lojas oficiais, envie o `.zip` como item na Chrome Web Store ou no Edge
Add-ons. O arquivo já tem o `manifest.json` na raiz, no formato aceito pelas duas lojas.

## Firefox 140 ou mais recente

O manifesto do Firefox usa `background.scripts` e traz o identificador
`integra@integra-tecnologia-que-inclui.org` e a declaração de coleta de dados exigida pela
Mozilla (`personallyIdentifyingInfo` e `authenticationInfo`, só para o e-mail e os tokens da
conta).

Instalação temporária:

1. Abra `about:debugging#/runtime/this-firefox`.
2. Clique em **Carregar add-on temporário…**.
3. Escolha o `manifest.json` dentro de `dist/firefox` (ou da pasta descompactada do zip).
4. O add-on fica ativo até fechar o Firefox. Ao reabrir, repita o passo 2.

Para instalação permanente, envie `dist/packages/integra-2.1.0-firefox.zip` para o
[addons.mozilla.org](https://addons.mozilla.org/) e instale pela loja. Extensões sem
assinatura não ficam instaladas no Firefox comum.

## Safari (macOS + Xcode)

O Safari não carrega uma pasta solta; ele precisa de um app assinado. A pasta `dist/safari`
é uma WebExtension comum com manifesto MV3. No Mac:

1. Gere a build do Safari:

   ```bash
   python3 scripts/build.py --apenas safari --sem-zip
   ```

2. Rode o script de conversão, que chama `xcrun safari-web-extension-packager`:

   ```bash
   chmod +x scripts/build-safari.sh
   ./scripts/build-safari.sh
   # opcional: INTEGRA_BUNDLE_ID=com.suaempresa.integra ./scripts/build-safari.sh
   ```

3. Abra o `.xcodeproj` gerado em `dist/safari-xcode` e escolha seu time em
   **Signing & Capabilities** (ou *Sign to Run Locally*).
4. Execute o app com ⌘R e ative a extensão em **Safari → Ajustes → Extensões**. Se precisar,
   autorize em **Safari → Ajustes → Avançado → Mostrar recursos para desenvolvedores**.
5. Clique no ícone da extensão e entre na conta.

Para distribuir, arquive e envie pelo App Store Connect. O Safari não foi validado em
execução neste projeto, porque não havia macOS nem Xcode no ambiente de desenvolvimento.

## Depois de instalar

- O popup abre na tela de login. Sem sessão ativa, nenhum recurso é aplicado às páginas.
- Em páginas internas do navegador (`chrome://`, `edge://`, `about:`, etc.) a extensão não pode
  agir; o popup mostra um aviso e mantém os ajustes da conta.
- A leitura em voz alta depende de `speechSynthesis` e de vozes instaladas no sistema. Sem voz
  em português, a extensão usa a voz padrão com `lang="pt-BR"`; sem nenhuma voz, o popup avisa
  que a leitura está indisponível e o restante continua funcionando.
- A recuperação de senha usa a página
  `https://elensouzaeas-lgtm.github.io/projeto_extencionista/supabase/recovery.html`. Ela
  precisa estar cadastrada em **Authentication → URL Configuration → Redirect URLs** no
  Supabase.
- A confirmação de e-mail usa a página
  `https://elensouzaeas-lgtm.github.io/projeto_extencionista/supabase/confirmacao.html`. Ela
  precisa ser a **Site URL** e estar também em **Redirect URLs**; a página de recuperação
  continua em **Redirect URLs**. Veja a seção abaixo.

## Confirmar o e-mail

Com a confirmação de e-mail ligada no Supabase, quem cria uma conta pela extensão recebe um
e-mail com um botão de confirmação. Ao clicar:

1. O navegador abre a página `confirmacao.html` publicada no GitHub Pages, primeiro com
   "Estamos verificando seu e-mail...".
2. Se o link for válido, a página mostra "E-mail confirmado com sucesso!", o e-mail cadastrado
   e o botão **Continuar para a Integra**, que abre a página de boas-vindas.
3. A página também oferece **Ficar nesta página** para cancelar o redirecionamento automático,
   que acontece depois de 15 segundos.
4. Se o link estiver expirado, já tiver sido usado ou for inválido, a página mostra "Link
   inválido ou expirado" e um formulário para receber um novo link no e-mail cadastrado. Se a
   falha for de rede ou do servidor, mostra "Não foi possível confirmar agora", sem detalhes
   técnicos, com **Tentar novamente** e o mesmo formulário.

Depois de confirmar, entre na extensão com o e-mail e a senha. Para a página funcionar no
projeto real, o painel do Supabase precisa estar assim:

- **Authentication → URL Configuration → Site URL:**
  `https://elensouzaeas-lgtm.github.io/projeto_extencionista/supabase/confirmacao.html`
- **Authentication → URL Configuration → Redirect URLs:** a URL de `confirmacao.html` e a URL
  de `recovery.html`.

O modelo de e-mail pode usar o link direto
`...confirmacao.html?token_hash={{ .TokenHash }}&type=email` (recomendado) ou o
`ConfirmationURL` padrão, que redireciona para a Site URL. O passo a passo e o modelo pronto
estão em [`supabase/README.md`](../supabase/README.md).

## Excluir a conta

A exclusão fica no fim da tela do aplicativo, dentro do bloco **Excluir conta**:

1. Entre na conta e, na tela inicial do popup, role até o bloco **Excluir conta**.
2. Clique em **Excluir conta**. Vai abrir uma caixa de confirmação explicando que a conta, o
   perfil e as sessões são apagados e que as preferências de acessibilidade guardadas neste
   navegador continuam.
3. Digite `EXCLUIR` (em letras maiúsculas) e clique em **Sim, excluir**. Para desistir, clique
   em **Cancelar** ou aperte Esc.
4. Se der certo, o popup volta para a tela de login com a mensagem "Sua conta foi excluída.
   Você pode criar outra conta quando quiser.".

Se a mensagem for "A exclusão de conta ainda não foi ativada neste servidor. Fale com quem
cuida da Integra.", falta rodar o `schema.sql` atualizado no SQL Editor do Supabase. Se a
sessão tiver expirado, o popup volta para o login pedindo para entrar de novo.

O botão apaga a conta de quem está logado, e só ela: a função no Supabase usa o token da
sessão (`auth.uid()`) e não aceita chamada sem login. A chave `service_role` não é usada. Se
alguém precisar apagar uma conta manualmente, o caminho no painel continua sendo
**Authentication → Users**.
