# Instalação

Os pacotes em `dist/packages/` já estão gerados com o Supabase do projeto. Cada `.zip` pode
ser descompactado em uma pasta fixa e carregado como extensão sem compactação. As pastas
equivalentes ficam em `dist/<navegador>/`.

## Opção mais simples no Windows: gerenciador

Para quem tem pouca prática com computador, o gerenciador faz a instalação no Microsoft Edge
sem precisar entrar na página de extensões:

1. Baixe o
   [`IntegraGerenciador.exe`](https://github.com/elensouzaeas-lgtm/projeto_extencionista/releases/download/gerenciador-v1.0.0/IntegraGerenciador.exe)
   e dê dois cliques.
2. Se aparecer o aviso azul do Windows, clique em **Mais informações** e depois em
   **Executar assim mesmo**.
3. Clique no botão grande **Instalar e abrir a Integra**.

O gerenciador guarda a extensão em `%LOCALAPPDATA%\Integra\Extensao`, usa um perfil do Edge
só para a Integra (com o nome **Integra**) e cria o atalho **Integra** na área de trabalho e
no menu Iniciar. Nas próximas vezes, basta clicar nesse atalho. Para desfazer, abra o
gerenciador e clique em **Remover a Integra** no canto de baixo da janela.

O perfil aberto pelo atalho Integra é separado do Edge comum: favoritos, abas e senhas de
sites do Edge que a pessoa já usava não aparecem nele. O gerenciador funciona só com o Edge
no Windows 10 e 11 e não é assinado digitalmente. Mais detalhes em
[`gerenciador/README.md`](../gerenciador/README.md).

## Instalação manual por navegador

Use este caminho para Chrome, Brave, Opera, Firefox, Safari, ou para instalar a extensão no
Edge comum que você já usa.

| Navegador | Pasta | Pacote |
| --- | --- | --- |
| Google Chrome | `dist/chrome` | `dist/packages/integra-2.0.0-chrome.zip` |
| Microsoft Edge | `dist/edge` | `dist/packages/integra-2.0.0-edge.zip` |
| Brave | `dist/brave` | `dist/packages/integra-2.0.0-brave.zip` |
| Opera | `dist/opera` | `dist/packages/integra-2.0.0-opera.zip` |
| Mozilla Firefox | `dist/firefox` | `dist/packages/integra-2.0.0-firefox.zip` |
| Safari | `dist/safari` | `dist/packages/integra-2.0.0-safari.zip` (fonte) |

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

Para instalação permanente, envie `dist/packages/integra-2.0.0-firefox.zip` para o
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
