# Integra — Tecnologia que inclui.

Extensão de acessibilidade para navegador, feita para pessoas idosas e para quem tem
dificuldade de enxergar ou acompanhar textos na web. A versão 2.1.0 mantém login, leitura em
voz alta, cursor personalizado, modo de leitura e restauração das configurações, com o ícone
novo da Integra (a letra I amarela em um quadrado azul-marinho) e a exclusão da própria conta
pelo popup.

Os pacotes em `dist/packages/` já estão gerados e configurados para o Supabase do projeto.
Eles também ficam disponíveis na página de
[Releases](https://github.com/elensouzaeas-lgtm/projeto_extensionista/releases).

> **Importante:** o `IntegraGerenciador.exe` **só funciona no Windows**. No **macOS** e no
> **Linux**, use somente o `.zip` da extensão para o seu navegador. Os mesmos `.zip` servem para
> Windows, macOS e Linux.

## Instalar sem baixar programa (recomendado)

A forma mais simples e sem avisos de antivírus é abrir a página
[**Como instalar a Integra**](https://elensouzaeas-lgtm.github.io/projeto_extensionista/gerenciador/como-instalar.html):
escolha o sistema do seu computador (**Windows**, **macOS (Mac)** ou **Linux**), depois o
navegador, e siga o passo a passo na tela. A página baixa só o `.zip` da extensão, não precisa
de executável e tem o botão **Voltar aos navegadores** para ver as instruções de outro
navegador. O `.exe` do gerenciador só funciona no Windows; no Mac e no Linux, use apenas o
`.zip`.

### Baixar o `.zip` para macOS ou Linux

No **macOS** e no **Linux**, não é preciso baixar nenhum `.exe`: baixe só o `.zip` do navegador
que você usa. O mesmo pacote funciona no Windows, no macOS e no Linux.

| Navegador | Download direto do `.zip` |
| --- | --- |
| Microsoft Edge | [integra-2.1.0-edge.zip](https://github.com/elensouzaeas-lgtm/projeto_extensionista/releases/download/v2.1.0/integra-2.1.0-edge.zip) |
| Google Chrome | [integra-2.1.0-chrome.zip](https://github.com/elensouzaeas-lgtm/projeto_extensionista/releases/download/v2.1.0/integra-2.1.0-chrome.zip) |
| Brave | [integra-2.1.0-brave.zip](https://github.com/elensouzaeas-lgtm/projeto_extensionista/releases/download/v2.1.0/integra-2.1.0-brave.zip) |
| Opera | [integra-2.1.0-opera.zip](https://github.com/elensouzaeas-lgtm/projeto_extensionista/releases/download/v2.1.0/integra-2.1.0-opera.zip) |
| Mozilla Firefox | [integra-2.1.0-firefox.zip](https://github.com/elensouzaeas-lgtm/projeto_extensionista/releases/download/v2.1.0/integra-2.1.0-firefox.zip) |

No **Mac**, quem usa o **Safari** precisa converter o pacote no Xcode; veja
[Safari (macOS + Xcode)](docs/instalacao.md#safari-macos--xcode).

Depois de baixar:

- **macOS:** dê dois cliques no `.zip` para descompactar e guarde a pasta criada. Não apague nem
  mova essa pasta depois.
- **Linux:** crie uma pasta nova (por exemplo, `integra-chrome`) e use **Extrair para…** no menu
  do botão direito ou, no Terminal, `unzip integra-2.1.0-chrome.zip -d integra-chrome`. Guarde
  essa pasta; não apague nem mova depois.
- **Windows:** clique com o botão direito no `.zip`, escolha **Extrair tudo...** e depois
  **Extrair**. Guarde a pasta criada.

Depois de extrair, siga o passo a passo do navegador em
[Instalar manualmente](#instalar-manualmente).

## Gerenciador para Windows (opcional, só funciona no Windows)

**Só para Windows.** O `IntegraGerenciador.exe` não abre no macOS nem no Linux. Nesses
sistemas, use os `.zip` acima.

Para quem prefere um programa que mostra o passo a passo em uma janela, baixe o gerenciador:
[**IntegraGerenciador.exe**](https://github.com/elensouzaeas-lgtm/projeto_extensionista/releases/download/gerenciador-v1.2.0/IntegraGerenciador.exe)

1. Baixe o arquivo e dê dois cliques.
2. Se o Windows mostrar o aviso azul "O Windows protegeu o computador", clique em
   **Mais informações** e depois em **Executar assim mesmo**. O programa ainda não tem
   assinatura digital paga; por isso o aviso aparece.
3. Na janela da Integra aparecem os navegadores encontrados neste computador. Clique no
   navegador que você usa para ver o passo a passo. A Integra não instala nada sozinha.
4. Siga os passos na tela. O gerenciador guarda os arquivos da extensão em
   `%LOCALAPPDATA%\Integra\Extensao`; o botão **Abrir a pasta da extensão** mostra onde ela
   fica. No fim, clique em **Voltar aos navegadores** para ver as instruções de outro navegador,
   se quiser.

O gerenciador só mostra os tutoriais: não instala nada no navegador, não cria perfis separados
e não abre o navegador. Ele cria o atalho **Integra** na área de trabalho e no menu Iniciar e
pode ser removido pelo botão **Remover a Integra**. Detalhes em
[`gerenciador/README.md`](gerenciador/README.md).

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

## Instalar manualmente

O mesmo passo a passo, com links de download, está na página
[Como instalar a Integra](https://elensouzaeas-lgtm.github.io/projeto_extensionista/gerenciador/como-instalar.html).

Vale para **Windows**, **macOS** e **Linux**. Os pacotes para Chrome, Edge, Brave e Opera são
carregados como extensão sem compactação. Baixe o `.zip` do navegador na tabela acima (ou em
`dist/packages/`), descompacte em uma pasta fixa e não mova nem apague essa pasta depois.

1. Abra `chrome://extensions`, `edge://extensions`, `brave://extensions` ou
   `opera://extensions`.
2. Ative o **Modo do desenvolvedor**.
3. Clique em **Carregar sem compactação** e escolha a pasta descompactada (aquela que tem o
   `manifest.json`).
4. Fixe o ícone **Integra** na barra do navegador e clique nele para entrar ou criar uma conta.

O Firefox 140+ usa `about:debugging#/runtime/this-firefox` → **Carregar add-on temporário**.
O Safari precisa ser convertido em app no macOS com Xcode. Mais detalhes em
[`docs/instalacao.md`](docs/instalacao.md).

## Login, confirmação de e-mail e recuperação de senha

O projeto Supabase está configurado em `config/supabase.json`. A extensão não guarda nenhuma
chave secreta. As duas páginas de autenticação ficam em `supabase/` e são publicadas pelo
GitHub Pages:

- nova senha: <https://elensouzaeas-lgtm.github.io/projeto_extensionista/supabase/recovery.html>
- confirmação de e-mail: <https://elensouzaeas-lgtm.github.io/projeto_extensionista/supabase/confirmacao.html>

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

- **Site URL:** `https://elensouzaeas-lgtm.github.io/projeto_extensionista/supabase/confirmacao.html`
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
gerenciador/     código, páginas de boas-vindas e Como instalar, gerenciador para Windows
dist/            build final e pacotes por navegador
```

## Testes

Os testes ficam em `tests/` e usam Playwright com um site local e um Supabase Auth simulado.
Resultado da última execução: 45/45 casos no Chromium e 45/45 no Edge na suíte completa da
extensão (27/12/2026) e 8/8 casos novos ou ajustados de cadastro e exclusão em cada navegador
(28/12/2026), 17/17 no Chromium e 17/17 no Edge na página de confirmação de e-mail, 25/25 na
página de recuperação de senha (uma verificação estática e 12 casos em cada navegador), 150/150
verificações do gerenciador 1.2.0 com navegadores simulados e 615/615 verificações da página
Como instalar a Integra no Chromium (computador e celular, com os três sistemas e os quinze
tutoriais) (28/12/2026). O relatório e as limitações estão em [`docs/testes.md`](docs/testes.md).

```powershell
python -u tests/e2e_confirmacao.py --navegadores chromium,msedge
python -u tests/e2e_recuperacao.py --navegadores chromium,msedge
python -u tests/e2e_como_instalar.py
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

O gerenciador para Windows 1.2.0 foi testado no Windows com navegadores simulados (tela inicial,
guias manuais, botão **Voltar aos navegadores**, atalhos, `--abrir` e remoção) e não instala nada
sozinho. A página **Como instalar a Integra** foi testada no Chromium em tela de computador e de
celular; os passo a passos de Mac e Linux não foram executados nesses sistemas. O carregamento
manual no Edge 159 e no Chrome 159 foi validado na versão 1.1.0. O executável não é assinado
digitalmente. Veja [`gerenciador/README.md`](gerenciador/README.md).

## Privacidade

A extensão guarda apenas preferências no navegador e a sessão local. Páginas visitadas,
histórico e texto lido não são enviados ao Supabase nem a terceiros. As páginas de confirmação
e de recuperação de senha não guardam tokens nem e-mail. Veja
[`docs/privacidade.md`](docs/privacidade.md).

## Créditos

Projeto derivado da versão original 1.0.0, com a mesma paleta de cores (creme, azul-marinho,
verde e âmbar), os recursos de tamanho de página e alto contraste e o ícone novo com a letra
I. Consulte quem forneceu o projeto original antes de redistribuir.
