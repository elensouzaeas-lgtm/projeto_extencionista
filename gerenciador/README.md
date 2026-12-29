# Gerenciador Integra para Windows

O Gerenciador Integra é um programa pequeno para quem só quer usar a extensão sem passar pelas
telas de desenvolvedor do navegador. Tem letras grandes, poucos botões e cada passo explicado
em português simples.

Baixe o arquivo pronto na Release:
[IntegraGerenciador.exe](https://github.com/elensouzaeas-lgtm/projeto_extencionista/releases/download/gerenciador-v1.1.1/IntegraGerenciador.exe)

## Como usar

1. Baixe o `IntegraGerenciador.exe` e dê dois cliques nele.
2. Se o Windows mostrar o aviso azul "O Windows protegeu o computador", clique em
   **Mais informações** e depois em **Executar assim mesmo**. O aviso aparece porque o
   programa ainda não tem assinatura digital paga.
3. Na janela da Integra aparecem os navegadores encontrados neste computador, cada um com uma
   caixinha de marcar. O Edge já vem marcado. Marque os outros que você também usa ou clique
   em **Marcar todos**.
4. Clique em **Instalar e abrir a Integra** e siga o que aparecer na tela.
5. No alto do navegador, o botão da Integra é o quadradinho azul com a letra **I** amarela.

Depois da primeira vez, basta dar dois cliques no atalho **Integra** da área de trabalho ou do
menu Iniciar. O gerenciador não pede senha de administrador e não altera os perfis normais dos
navegadores.

### Usar em outro navegador depois

No menu Iniciar, abra **Integra - instalar em outro navegador**. A janela do gerenciador abre
com os navegadores marcados antes; marque o navegador novo (o botão muda para **Instalar e
abrir a Integra**) e siga o passo a passo que aparecer. Só o navegador novo é preparado; o
navegador que já estava pronto não é reaberto por cima do passo a passo.

O atalho **Integra** da área de trabalho não abre a lista: ele inicia a Integra direto no
navegador automático principal marcado (Edge, Brave ou Opera). Se só houver navegadores
manuais marcados, ele abre o navegador manual principal (Chrome, Brave ou Opera) no perfil
normal; quando só há Firefox, mostra o passo a passo para recarregar o complemento temporário.

## Navegadores

| Navegador | Como o gerenciador trata |
| --- | --- |
| Microsoft Edge | Instalação automática em um perfil separado, com a extensão carregada e o botão fixado |
| Google Chrome | Passo a passo na tela; a pessoa carrega a extensão no Chrome dela |
| Mozilla Firefox | Passo a passo na tela; o add-on temporário precisa ser carregado de novo ao reabrir |
| Brave | Tenta instalação automática em perfil separado (em teste) e, se não der, mostra o passo a passo |
| Opera | Igual ao Brave |

O Edge aceita abrir um perfil novo já com a extensão carregada. O Chrome 137 ou mais recente
não aceita esse tipo de instalação fora da loja, por isso mostra o passo a passo. O Firefox só
aceita add-on temporário ou assinado na loja. Brave e Opera usam o mesmo esquema do Edge, mas
não foram testados em execução; por isso a instalação automática aparece como "em teste".

## O que ele faz

- Copia a extensão (build do Edge, já configurada com o Supabase) e o próprio gerenciador
  para `%LOCALAPPDATA%\Integra`.
- Cria um perfil separado para cada navegador escolhido que aceita instalação automática, com
  o nome **Integra**.
- Cria o atalho `Integra` na área de trabalho e no menu Iniciar. O atalho abre o navegador
  automático principal marcado; se só houver navegadores manuais marcados, abre o navegador
  manual principal no perfil normal (no Firefox, mostra o passo a passo para recarregar o
  complemento temporário).
- Cria o atalho **Integra - instalar em outro navegador** no menu Iniciar. Ele abre a janela do
  gerenciador para marcar um navegador novo sem reabrir o que já estava instalado.
- Guarda a escolha dos navegadores em `%LOCALAPPDATA%\Integra\selecao.txt`.
- Abre a página de boas-vindas publicada no GitHub Pages.
- O botão **Remover a Integra** apaga atalhos, extensão copiada, seleção e perfis separados
  usados pela Integra. Extensões carregadas à mão no Chrome, Firefox ou Opera continuam nesses
  navegadores e precisam ser removidas pela página de extensões de cada um.

O gerenciador não tem telemetria nem atualização automática. A única conexão com a internet
fora dos sites que a pessoa abrir é o carregamento da página de boas-vindas e o login no
Supabase, feito pela própria extensão.

## Limitações

- Testado no Windows com Microsoft Edge 159 e Google Chrome 159. Não foi testado em outras
  versões do Windows nem em outros computadores.
- A instalação automática em Brave e Opera não foi validada em execução; o passo a passo de
  reserva foi testado na tela.
- No Chrome e no Firefox, a instalação é manual. O passo a passo na tela foi validado; a carga
  da extensão pelo procedimento manual dentro do navegador não foi executada.
- O executável não é assinado digitalmente. O SmartScreen pode mostrar um aviso na primeira
  execução.
- Se uma atualização futura do Edge, do Brave ou do Opera deixar de aceitar a instalação
  automática, use a instalação manual.
- A página de boas-vindas e as páginas de autenticação dependem do GitHub Pages estar
  acessível.

## Compilar

O executável é gerado com o compilador do .NET Framework 4 que já vem no Windows. Antes, é
preciso gerar a extensão do Edge com a configuração real do Supabase:

```powershell
python scripts/build.py
powershell -ExecutionPolicy Bypass -File gerenciador\compilar.ps1
```

Arquivos usados:

- `gerenciador\IntegraGerenciador.cs`: código do programa (WinForms, C# 5);
- `gerenciador\boas-vindas.html`: página aberta no primeiro uso;
- `gerenciador\compilar.ps1`: script de compilação;
- `gerenciador\app.manifest`: DPI e compatibilidade com Windows 10/11;
- `gerenciador\icone.ico` e `gerenciador\icone.png`: ícone da Integra.

Se mudar a versão da extensão ou do gerenciador, atualize `VersaoExtensao` ou
`VersaoGerenciador` em `IntegraGerenciador.cs`, o nome do zip em `compilar.ps1` e a página de
boas-vindas.

## O que foi testado

Em 27/12/2026, no Windows com Edge 159.0.4402.78 e Chrome 159.0.8154.113:

- janela inicial, lista de navegadores, caixas de marcar, **Marcar todos**, **Desmarcar
  todos**, **Como usar a Integra** e **Remover a Integra**;
- passo a passo do Chrome, do Firefox e do Brave simulado, um após o outro, e nenhum navegador
  encontrado;
- instalação nova no Edge real em pasta isolada: cópia da extensão e do executável, atalhos,
  perfil separado e abertura da página de boas-vindas publicada no GitHub Pages;
- abertura pelo comando do atalho e remoção, apagando perfis separados, extensão e atalhos.

Não foi testado: Brave e Opera de verdade, a carga da extensão pelo passo a passo dentro do
Chrome e do Firefox, os atalhos na área de trabalho e no menu Iniciar reais, outro computador
e versões antigas do Windows.
