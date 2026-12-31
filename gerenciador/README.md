# Gerenciador Integra para Windows

O Gerenciador Integra é um programa pequeno e opcional para quem tem pouca prática com
computador. Ele mostra, em letras grandes, o passo a passo para instalar a extensão à mão em
cada navegador encontrado no Windows. **Ele não instala nada sozinho, não cria perfis separados
e não abre o navegador.**

Se você prefere não baixar nenhum programa, use a página
[Como instalar a Integra](https://elensouzaeas-lgtm.github.io/projeto_extensionista/gerenciador/como-instalar.html):
ela mostra o passo a passo manual para **Windows**, **macOS (Mac)** e **Linux** e baixa só o
`.zip` da extensão. O gerenciador `.exe` desta página só funciona no Windows.

Baixe o gerenciador pronto na Release:
[IntegraGerenciador.exe](https://github.com/elensouzaeas-lgtm/projeto_extensionista/releases/download/gerenciador-v1.2.0/IntegraGerenciador.exe)
(também disponível em `IntegraGerenciador-1.2.0.zip`, com o `LEIA-ME.txt`).

## Como usar

1. Baixe o `IntegraGerenciador.exe` e dê dois cliques nele.
2. Se o Windows mostrar o aviso azul "O Windows protegeu o computador", clique em **Mais
   informações** e depois em **Executar assim mesmo**. O aviso aparece porque o programa ainda
   não tem assinatura digital paga.
3. Na janela da Integra aparecem os navegadores encontrados neste computador. Clique no
   navegador que você usa para ver o passo a passo. A Integra não instala nada sozinha.
4. Siga os passos na tela: abra a página de extensões do navegador, ligue o **Modo do
   desenvolvedor**, clique em **Carregar sem compactação** e escolha a pasta da extensão. O
   gerenciador guarda os arquivos em `%LOCALAPPDATA%\Integra\Extensao`; o botão **Abrir a
   pasta da extensão** mostra onde ela fica.
5. No fim, clique em **Voltar aos navegadores** para voltar à tela inicial e ver o passo a
   passo de outro navegador, se quiser.
6. No alto do navegador, o botão da Integra é o quadradinho azul com a letra **I** amarela.
   Clique nele para entrar na sua conta.

O botão **Como usar a Integra** mostra como abrir o botão e usar os recursos. O botão
**Remover a Integra** apaga os atalhos, a extensão copiada e a pasta da Integra.

### Firefox

O Firefox apaga o complemento temporário quando é fechado. Ao abrir o Firefox de novo, repita
o passo a passo do **Mozilla Firefox** no gerenciador.

## Navegadores

| Navegador | O que o gerenciador mostra |
| --- | --- |
| Microsoft Edge | Passo a passo manual; a pessoa carrega a extensão no Edge |
| Google Chrome | Passo a passo manual; a pessoa carrega a extensão no Chrome |
| Brave | Passo a passo manual; a pessoa carrega a extensão no Brave |
| Opera | Passo a passo manual; a pessoa carrega a extensão no Opera |
| Mozilla Firefox | Passo a passo manual do complemento temporário |

Em todos eles a instalação é feita por você, à mão, uma vez só. O gerenciador não mexe nas
configurações nem nos perfis dos navegadores que você já usa.

## O que ele faz

- Copia a extensão (build do Edge, já configurada com o Supabase) para
  `%LOCALAPPDATA%\Integra\Extensao`.
- Copia o próprio programa para `%LOCALAPPDATA%\Integra\IntegraGerenciador.exe` e cria o atalho
  `Integra` na área de trabalho e no menu Iniciar. O atalho abre a mesma tela inicial com a
  lista de navegadores.
- Não cria perfis separados, não guarda seleção de navegadores e não abre nem instala nada no
  navegador. O botão **Abrir a pasta da extensão** só abre o Explorador quando você clica nele.
- Não tem telemetria nem atualização automática. A única conexão com a internet é o
  carregamento da página de boas-vindas e o login no Supabase, feito pela própria extensão
  quando você a usa no navegador.

## Antivírus e assinatura

O executável não é assinado digitalmente. Por isso o Windows SmartScreen pode mostrar um aviso
na primeira execução. A versão 1.2.0 foi verificada com o Microsoft Defender atualizado neste
computador, sem detecções, e os pacotes `.zip` da extensão também foram gerados novamente. Se
o seu antivírus reclamar de um arquivo baixado antes, apague-o e baixe de novo. Se preferir não
usar executável, use a página
[Como instalar a Integra](https://elensouzaeas-lgtm.github.io/projeto_extensionista/gerenciador/como-instalar.html).

## Limitações

- Funciona só no Windows 10 e 11.
- O gerenciador 1.2.0 foi testado no Windows com navegadores simulados (tela inicial, os cinco
  guias, botão Voltar aos navegadores, atalhos, `--abrir` e remoção). O carregamento manual da
  extensão no Edge 159 e no Chrome 159 foi validado na versão 1.1.0; Brave, Opera e Firefox não
  foram executados de verdade.
- A página **Como instalar a Integra** foi testada no Chromium em tela de computador e de
  celular; os passo a passos de Mac e Linux não foram executados nesses sistemas. O pacote do
  Safari continua dependendo do macOS com Xcode, como em
  [`../docs/instalacao.md`](../docs/instalacao.md).
- O executável não é assinado digitalmente.

## Compilar

O executável é gerado com o compilador do .NET Framework 4 que já vem no Windows. Antes, é
preciso gerar a extensão do Edge com a configuração real do Supabase:

```powershell
python scripts/build.py
powershell -ExecutionPolicy Bypass -File gerenciador\compilar.ps1
```

Arquivos usados:

- `gerenciador\IntegraGerenciador.cs`: código do programa (WinForms, C# 5);
- `gerenciador\boas-vindas.html`: página de primeiros passos embutida no programa;
- `gerenciador\como-instalar.html`: página pública "Como instalar a Integra", publicada pelo
  GitHub Pages;
- `gerenciador\compilar.ps1`: script de compilação;
- `gerenciador\app.manifest`: DPI e compatibilidade com Windows 10/11;
- `gerenciador\icone.ico` e `gerenciador\icone.png`: ícone da Integra.

Ao mudar a versão da extensão ou do gerenciador, atualize `VersaoExtensao` ou
`VersaoGerenciador` em `IntegraGerenciador.cs`, o nome do zip em `compilar.ps1`, o início de
`LEIA-ME.txt` e os links das páginas e da documentação.

## O que foi testado

Em 28/12/2026, no Windows com o Microsoft Defender atualizado:

- 150/150 verificações do gerenciador 1.2.0 com os cinco navegadores simulados: tela inicial,
  guia manual de Edge, Chrome, Brave, Opera e Firefox, botão **Voltar aos navegadores**, ausência
  de instalação automática, de perfis e de abertura de navegador, extração da extensão, atalhos,
  **Como usar a Integra**, nenhum navegador encontrado, `--abrir` e remoção;
- 615/615 verificações da página **Como instalar a Integra** no Chromium em tela de computador e
  de celular: os três sistemas (Windows, macOS e Linux), os quinze tutoriais (3 sistemas × 5
  navegadores), o aviso de que o `.exe` só funciona no Windows, links de download, botões de
  voltar, Escape, foco, alvos de 44 px e ausência de rolagem horizontal;
- verificação do `popup.html`, dos seis pacotes `.zip`, do executável e do pacote do repositório
  com o Microsoft Defender, sem detecções.

Não foi testado: Brave, Opera e Firefox de verdade; outro computador; versões antigas do
Windows; o caminho manual completo dentro de cada navegador na versão 1.2.0; a página **Como
instalar a Integra** em computadores com macOS ou Linux de verdade.
