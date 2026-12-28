# Gerenciador Integra para Windows

O Gerenciador Integra é um programa pequeno para quem só quer usar a extensão sem passar pelas
telas de desenvolvedor do navegador. Ele foi feito pensando em pessoas idosas: tem letras
grandes, poucos botões e cada passo é explicado em português simples.

Baixe o arquivo pronto na Release:
[IntegraGerenciador.exe](https://github.com/elensouzaeas-lgtm/projeto_extencionista/releases/download/gerenciador-v1.1.0/IntegraGerenciador.exe)

## Como usar

1. Baixe o `IntegraGerenciador.exe` e dê dois cliques nele.
2. Se o Windows mostrar o aviso azul "O Windows protegeu o computador", clique em
   **Mais informações** e depois em **Executar assim mesmo**. O aviso aparece porque o
   programa ainda não tem assinatura digital paga.
3. Na janela da Integra aparecem os navegadores encontrados neste computador, cada um com uma
   caixinha de marcar. O Edge já vem marcado. Marque os outros que a pessoa também usa ou
   clique em **Marcar todos**.
4. Clique no botão grande **Instalar e abrir a Integra**.
5. No navegador, siga o que aparecer: no Edge a extensão já entra pronta; nos outros pode
   aparecer um passo a passo na tela. No alto do navegador, o botão da Integra é o quadradinho
   azul com a letra **I** amarela.

Depois da primeira vez, basta dar dois cliques no atalho **Integra** que fica na área de
trabalho (também aparece uma cópia no menu Iniciar). O atalho abre o navegador automático
principal marcado no gerenciador (Edge, ou Brave/Opera se só eles estiverem marcados). Se
apenas navegadores manuais estiverem marcados, o atalho mostra o passo a passo. O gerenciador
não pede senha de administrador e não altera os perfis normais dos navegadores.

## O que dá para instalar sozinho

| Navegador | Como o gerenciador trata | Situação |
| --- | --- | --- |
| Microsoft Edge | Instalação automática em um perfil separado, com a extensão carregada e o botão fixado | Validado em execução no Windows |
| Google Chrome | Mostra um passo a passo na tela; a pessoa carrega a extensão no Chrome dela | Passo a passo validado na tela. A carga pelo procedimento manual no Chrome não foi executada; a build roda nos testes automatizados com Chromium e Edge |
| Mozilla Firefox | Mostra um passo a passo na tela (`about:debugging`, add-on temporário) | Passo a passo validado na tela; a carga temporária no Firefox não foi executada |
| Brave | Tenta instalar automático em um perfil separado. Se a extensão não aparecer no perfil, mostra o passo a passo | **Instalação automática em teste:** não validada (o Brave não está instalado neste computador). O passo a passo de reserva foi validado |
| Opera | Igual ao Brave | **Instalação automática em teste:** não validada (o Opera não está instalado neste computador). O passo a passo de reserva foi validado |

Por que os caminhos são diferentes:

- O Edge aceita abrir um perfil novo já com `--load-extension` apontando para a pasta da
  extensão. O gerenciador usa isso e, na primeira vez, abre o Edge uma vez sem janela para o
  perfil registrar a extensão e gravar o botão na lista de extensões fixadas.
- O Google Chrome 137 ou mais recente deixou de aceitar `--load-extension` nas versões
  oficiais. Por isso, no Chrome não existe instalação automática fora da loja: a pessoa
  carrega a extensão pelo passo a passo. O botão da tela abre o Chrome em `chrome://extensions`
  e o botão ao lado abre a pasta `%LOCALAPPDATA%\Integra\Extensao`.
- O Firefox só aceita add-on temporário carregado em `about:debugging#/runtime/this-firefox`
  (ou assinado na loja da Mozilla). O passo a passo abre essa página e explica como escolher
  o `manifest.json`. O add-on some quando o Firefox é fechado e precisa ser carregado de novo.
- Brave e Opera são baseados no Chromium e usam o mesmo esquema de perfil separado do Edge.
  Como não havia Brave nem Opera nesta máquina para conferir, o gerenciador trata os dois como
  "instalação automática (em teste)". Se, depois de abrir o perfil, a extensão não estiver
  registrada, ele mostra o passo a passo de reserva.

No Chrome, no Firefox, no Brave e no Opera com passo a passo, a extensão fica no perfil normal
da pessoa, carregada por ela. O gerenciador não mexe nas configurações desses navegadores.

## O que ele faz

- Copia a extensão (build do Edge, já configurada com o Supabase) para
  `%LOCALAPPDATA%\Integra\Extensao` e guarda uma cópia do próprio gerenciador na mesma pasta.
- Cria um perfil separado para cada navegador escolhido que aceita instalação automática:
  `%LOCALAPPDATA%\Integra\Navegador` (Edge), `Navegador-brave` (Brave) e `Navegador-opera`
  (Opera), com o nome **Integra**. O perfil do Edge usa o mesmo caminho da versão 1.0.0, então
  quem já usava continua com o perfil e o login.
- Abre o navegador automático com `--load-extension` apontando para a extensão copiada. Para
  Brave e Opera, só considera a instalação automática concluída se a extensão aparecer no
  registro de preferências do perfil.
- Cria os atalhos `Integra.lnk` na área de trabalho e no menu Iniciar. O atalho chama o
  gerenciador com `--abrir`, que lê os navegadores marcados em `%LOCALAPPDATA%\Integra\selecao.txt`
  e abre o navegador automático principal sem mostrar a janela do gerenciador. Se todos os
  marcados forem manuais, mostra o passo a passo.
- Guarda a escolha de navegadores em `selecao.txt`. Ao marcar um navegador manual novo, o
  gerenciador mostra o passo a passo correspondente.
- A página de boas-vindas fica em
  `https://elensouzaeas-lgtm.github.io/projeto_extencionista/gerenciador/boas-vindas.html`.
- O botão **Remover a Integra** apaga os atalhos, a extensão copiada, `selecao.txt` e os perfis
  separados do Edge, do Brave e do Opera usados pela Integra. Os navegadores normais e os
  outros arquivos da pessoa não são tocados. Se a extensão foi carregada à mão no Chrome, no
  Firefox, no Brave ou no Opera, ela continua instalada nesses navegadores e precisa ser
  removida pela página de extensões de cada um.

Nada é enviado para quem fez o gerenciador. A única conexão com a internet fora dos sites que
a pessoa abrir é o carregamento da página de boas-vindas no GitHub Pages e o login no Supabase,
que já é feito pela própria extensão. O gerenciador não tem telemetria nem atualização
automática.

## Limitações

- Feito e testado no Windows com o Microsoft Edge 159 e com o Google Chrome 159 presentes na
  máquina. Não foi testado em outras versões do Windows nem em outros computadores.
- A instalação automática em Brave e Opera não foi validada em execução, porque esses
  navegadores não estavam instalados. O passo a passo de reserva foi testado na tela.
- O passo a passo do Firefox foi conferido na tela; a carga do add-on temporário dentro do
  Firefox não foi executada.
- No Chrome e no Firefox, a instalação é manual e feita uma vez (no Firefox, repetida a cada
  abertura). O passo a passo na tela do gerenciador foi validado; a carga pelo procedimento
  manual dentro do Chrome e do Firefox não foi executada neste teste. A build de Chromium e de
  Edge foi validada nos testes automatizados da extensão.
- O executável não é assinado digitalmente. O SmartScreen pode mostrar um aviso na primeira
  execução; isso é esperado para um programa baixado da internet sem certificado.
- Se uma atualização futura do Edge, do Brave ou do Opera deixar de aceitar `--load-extension`,
  a extensão pode não carregar pelo atalho. Nesse caso, use a instalação manual.
- A página de boas-vindas e a recuperação de senha dependem do GitHub Pages estar acessível.

## Compilar

O executável é gerado com o compilador do .NET Framework 4 que já vem no Windows, sem
Visual Studio. Antes, é preciso gerar a extensão do Edge com a configuração real do Supabase:

```powershell
python scripts/build.py
powershell -ExecutionPolicy Bypass -File gerenciador\compilar.ps1
```

O script embute o pacote `dist/packages/integra-2.1.0-edge.zip`, a página
`boas-vindas.html`, o ícone e o manifesto dentro de `gerenciador\IntegraGerenciador.exe`.
Os arquivos ficam:

- `gerenciador\IntegraGerenciador.cs`: código do programa (WinForms, C# 5);
- `gerenciador\boas-vindas.html`: página aberta no primeiro uso;
- `gerenciador\compilar.ps1`: script de compilação;
- `gerenciador\app.manifest`: DPI e compatibilidade com Windows 10/11;
- `gerenciador\icone.ico` e `gerenciador\icone.png`: ícone da Integra (letra I amarela em
  fundo azul-marinho, gerados por `scripts/gen_icons.py`).

Se mudar a versão da extensão ou do gerenciador, atualize `VersaoExtensao` ou
`VersaoGerenciador` em `IntegraGerenciador.cs` e o nome do zip em `compilar.ps1` e na
página de boas-vindas.

Para testar sem instalar de verdade na conta do Windows, estas variáveis de ambiente são só
para desenvolvimento (no uso normal não é preciso definir nada):

| Variável | Para que serve |
| --- | --- |
| `INTEGRA_GERENCIADOR_BASE` | Pasta isolada que faz o papel de `%LOCALAPPDATA%\Integra` e guarda os atalhos |
| `INTEGRA_GERENCIADOR_URL` | Endereço aberto no navegador (por exemplo, uma cópia local ou `about:blank`) |
| `INTEGRA_GERENCIADOR_NAVEGADORES` | Substitui a detecção: `nenhum`, ou pares `id=caminho` separados por `;` (`edge=...;chrome=...;brave=...;opera=...;firefox=...`) |
| `INTEGRA_GERENCIADOR_NAO_ABRIR=1` | Não abre navegador nem o Explorer de verdade nas telas de teste |

## O que foi testado

Em 27/12/2026, no Windows com Edge 159.0.4402.78 e Chrome 159.0.8154.113:

- janela inicial com Edge e Chrome detectados, caixas de marcar e os botões **Marcar todos**,
  **Desmarcar todos**, **Instalar e abrir a Integra**, **Como usar a Integra** e **Remover a
  Integra** (capturas de tela conferidas);
- lista com os cinco navegadores simulados, marcação de todos e abertura do passo a passo do
  Chrome e depois do Firefox, um após o outro;
- só Chrome marcado: o passo a passo aparece, e depois de fechado o gerenciador mostra
  "Pronto! Siga o passo a passo para instalar a Integra." e fecha sozinho;
- instalação nova no Edge real, em uma pasta isolada de teste: cópia da extensão, do
  executável e do ícone, atalhos, perfil `Navegador` com o nome Integra e o botão da letra I
  fixado, Edge aberto maximizado na página de boas-vindas publicada no GitHub Pages;
- executável instalado chamado com `--abrir`: abriu o Edge de teste em menos de 1 segundo;
- `--abrir` com só o Chrome marcado: mostrou o passo a passo e saiu com código 0 depois de
  fechar;
- Brave simulado com o caminho do Chrome: a tentativa automática não encontrou a extensão no
  registro do perfil, caiu no passo a passo do Brave e manteve a pasta `Navegador-brave`;
- nenhum navegador encontrado (lista vazia): mensagem explicando, botão principal desligado e
  link para baixar o Edge;
- janela **Como usar a Integra** e remoção pelo botão **Remover a Integra**, apagando perfis
  `Navegador`, `Navegador-brave`, `Navegador-opera`, `selecao.txt`, extensão e atalhos;
- ícones e página de boas-vindas novos (letra I amarela em quadrado azul-marinho) conferidos
  nas capturas de tela.

O que não foi testado:

- Brave e Opera de verdade (instalação automática e abertura pelo atalho);
- o clique em **Abrir o Google Chrome**, **Abrir o Mozilla Firefox**, **Abrir o Brave** ou
  **Abrir o Opera** dentro do passo a passo foi coberto só no código; com
  `INTEGRA_GERENCIADOR_NAO_ABRIR=1` esses botões não abrem o navegador de verdade;
- carga pelo procedimento manual dentro do Chrome e do Firefox pelo passo a passo do
  gerenciador;
- os atalhos foram criados na pasta isolada de teste, não na área de trabalho e no menu Iniciar
  de verdade; por isso o clique no atalho em si não foi testado, só o comando que ele executa;
- outro computador, Windows 7/8, SmartScreen em uma máquina diferente, conta de usuário sem
  permissão de escrita em `%LOCALAPPDATA%`, Edge antigo, Edge Insider, antivírus de terceiros e
  atualização automática do gerenciador.
