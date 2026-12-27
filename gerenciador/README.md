# Gerenciador Integra para Windows

O Gerenciador Integra é um programa pequeno para quem só quer usar a extensão sem passar pelas
telas de desenvolvedor do navegador. Ele foi feito pensando em pessoas idosas: tem letras
grandes, poucos botões e cada passo é explicado em português simples.

Baixe o arquivo pronto na Release:
[IntegraGerenciador.exe](https://github.com/elensouzaeas-lgtm/projeto_extencionista/releases/download/gerenciador-v1.0.0/IntegraGerenciador.exe)

## Como usar

1. Baixe o `IntegraGerenciador.exe` e dê dois cliques nele.
2. Se o Windows mostrar o aviso azul "O Windows protegeu o computador", clique em
   **Mais informações** e depois em **Executar assim mesmo**. O aviso aparece porque o
   programa ainda não tem assinatura digital paga.
3. Na janela da Integra, clique no botão grande **Instalar e abrir a Integra**.
4. O Microsoft Edge abre já com a extensão carregada, o botão A+ fixado no alto e uma página
   curta explicando os próximos passos.

Depois da primeira vez, basta dar dois cliques no atalho **Integra** que fica na área de
trabalho (também aparece uma cópia no menu Iniciar). O gerenciador não pede senha de
administrador e não altera o Edge que a pessoa já usa normalmente.

## O que ele faz

- Copia a extensão (build do Edge, já configurada com o Supabase) para
  `%LOCALAPPDATA%\Integra\Extensao` e guarda uma cópia do próprio gerenciador na mesma pasta.
- Cria um perfil separado do Edge em `%LOCALAPPDATA%\Integra\Navegador`, com o nome
  **Integra**, e abre o navegador com `--load-extension` apontando para a extensão copiada.
- Na primeira vez, abre o Edge uma vez sem janela para o perfil registrar a extensão e grava
  o botão A+ na lista de extensões fixadas. Depois abre a janela normal, maximizada, na
  página de boas-vindas.
- Cria os atalhos `Integra.lnk` na área de trabalho e no menu Iniciar. O atalho chama o
  gerenciador com `--abrir`, que atualiza os arquivos se preciso e abre o navegador sem
  mostrar janela.
- A página de boas-vindas fica em
  `https://elensouzaeas-lgtm.github.io/projeto_extencionista/gerenciador/boas-vindas.html`.
- O botão **Remover a Integra** apaga os atalhos, a extensão copiada e o perfil do Edge
  usado pela Integra. O Edge normal e os outros arquivos da pessoa não são tocados.

Nada é enviado para quem fez o gerenciador. A única conexão com a internet fora dos sites
que a pessoa abrir é o carregamento da página de boas-vindas no GitHub Pages e o login no
Supabase, que já é feito pela própria extensão.

## Por que só o Edge

O instalador usa o recurso `--load-extension` do Edge para abrir o navegador com a extensão
sem exigir que a pessoa entre em `edge://extensions`, ligue o modo do desenvolvedor e
escolha uma pasta. O Microsoft Edge vem instalado no Windows 10 e 11.

O Google Chrome 137 ou mais recente deixou de aceitar `--load-extension` nas versões
oficiais, e instalar extensão fora da loja no Chrome e no Edge comuns exige o modo do
desenvolvedor. Por isso, para Chrome, Brave, Opera, Firefox e Safari, o caminho continua
sendo a instalação manual descrita no [README principal](../README.md) e em
[docs/instalacao.md](../docs/instalacao.md).

O perfil aberto pelo atalho Integra é separado do perfil normal do Edge. Favoritos, abas
abertas, senhas de sites e extensões que a pessoa já usava no Edge comum não aparecem nele.
A extensão, o login do Supabase e os sites abertos nesse navegador funcionam normalmente.

## Limitações

- Feito e testado no Windows com o Microsoft Edge 159. Não foi testado em outras versões do
  Windows nem em outros computadores.
- O executável não é assinado digitalmente. O SmartScreen pode mostrar um aviso na primeira
  execução; isso é esperado para um programa baixado da internet sem certificado.
- Se uma atualização futura do Edge deixar de aceitar `--load-extension`, a extensão pode não
  carregar pelo atalho. Nesse caso, use a instalação manual.
- A página de boas-vindas e a recuperação de senha dependem do GitHub Pages estar acessível.

## Compilar

O executável é gerado com o compilador do .NET Framework 4 que já vem no Windows, sem
Visual Studio. Antes, é preciso gerar a extensão do Edge com a configuração real do Supabase:

```powershell
python scripts/build.py
powershell -ExecutionPolicy Bypass -File gerenciador\compilar.ps1
```

O script embute o pacote `dist/packages/integra-2.0.0-edge.zip`, a página
`boas-vindas.html`, o ícone e o manifesto dentro de `gerenciador\IntegraGerenciador.exe`.
Os arquivos ficam:

- `gerenciador\IntegraGerenciador.cs`: código do programa (WinForms, C# 5);
- `gerenciador\boas-vindas.html`: página aberta no primeiro uso;
- `gerenciador\compilar.ps1`: script de compilação;
- `gerenciador\app.manifest`: DPI e compatibilidade com Windows 10/11;
- `gerenciador\icone.ico` e `gerenciador\icone.png`: ícone da Integra.

Se mudar a versão da extensão ou do gerenciador, atualize `VersaoExtensao` ou
`VersaoGerenciador` em `IntegraGerenciador.cs` e o nome do zip em `compilar.ps1` e na
página de boas-vindas.

Para testar sem instalar de verdade na sua conta do Windows, defina
`INTEGRA_GERENCIADOR_BASE` (pasta isolada que faz o papel de `%LOCALAPPDATA%\Integra` e
guarda os atalhos) e, se quiser abrir uma cópia local da página, `INTEGRA_GERENCIADOR_URL`.
Essas variáveis são só para desenvolvimento; no uso normal não é preciso definir nada.

## O que foi testado

Em 27/12/2026, no Windows com Edge 159:

- instalação nova pela janela do gerenciador, clicando no botão principal;
- criação dos atalhos, cópia do executável e do pacote do Edge;
- perfil novo aberto maximizado, com o botão A+ fixado na barra;
- página de boas-vindas aberta primeiro por um arquivo local e depois pela URL publicada no
  GitHub Pages, com o ícone carregando;
- clique no botão A+ abrindo o popup de login da extensão com a configuração real do
  Supabase;
- abertura de novo pelo botão **Abrir a Integra** com o perfil já criado;
- executável instalado chamado com `--abrir`, que é o mesmo comando gravado no atalho;
- janela **Como usar a Integra**;
- remoção dos arquivos pelo botão **Remover a Integra**.

Os atalhos foram criados na pasta isolada de teste, não na área de trabalho e no menu Iniciar
de verdade; por isso o clique no atalho em si não foi testado, só o comando que ele executa.

Não foram testados: outro computador, Windows 7/8, SmartScreen em uma máquina diferente,
conta de usuário sem permissão de escrita em `%LOCALAPPDATA%`, Edge antigo, Edge Insider,
antivírus de terceiros e atualização automática do gerenciador.
