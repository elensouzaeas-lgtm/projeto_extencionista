# Histórico de alterações

## 2.1.0 — 27/12/2026

Versão com a marca nova e exclusão de conta pelo próprio popup.

- Ícone e marca da Integra trocados: a letra **I** amarela em um quadrado azul-marinho
  arredondado substitui o antigo A+ nos ícones da extensão, no gerenciador, na página de
  recuperação de senha e na página de boas-vindas. A descrição do recurso de tamanho de letra
  (A−/A+ no modo de leitura) continua igual.
- **Excluir conta** no fim da tela do aplicativo, com confirmação em duas etapas: digitar
  `EXCLUIR` e clicar em **Sim, excluir**. A extensão chama `public.delete_own_account()` no
  Supabase com o token da pessoa, limpa a sessão e volta para o login. As preferências locais
  ficam guardadas.
- `supabase/schema.sql` ganhou a função `public.delete_own_account()` (`security definer`,
  execução só para `authenticated`), que apaga a conta em `auth.users` e, em cascata, o perfil
  em `public.profiles`. A chave `service_role` continua sem uso. Quem já usava o projeto
  precisa rodar o schema atualizado no SQL Editor do Supabase.
- Popup mostra mensagens próprias para exclusão desativada no servidor, sessão expirada e
  falha inesperada.
- Testes novos no Supabase simulado: confirmação e cancelamento, exclusão com sucesso e
  servidor sem a função.

- Pacotes renomeados para `integra-2.1.0-<navegador>.zip`.
- Testes: 45/45 casos no Chromium e 45/45 no Edge em 27/12/2026, incluindo os três casos
  novos de exclusão de conta contra o Supabase simulado.

### Limitações conhecidas

- A exclusão de conta foi validada contra o Supabase simulado. O teste contra o projeto real
  depende de rodar o `schema.sql` atualizado no painel do Supabase.
- Envio real de e-mail de confirmação e de recuperação de senha continua dependendo do SMTP
  configurado no projeto; não foi validado.
- Somente Chromium e Edge foram executados nos testes. Firefox, Brave, Opera e Safari seguem
  gerados e não validados em execução.

## Gerenciador para Windows 1.1.0 — 27/12/2026

O gerenciador deixou de instalar só no Edge: agora encontra os navegadores instalados e deixa
a pessoa escolher em quais quer usar a Integra.

- Janela inicial lista os navegadores encontrados (Edge, Chrome, Brave, Opera e Firefox) com
  caixas de marcar, além de **Marcar todos** e **Desmarcar todos**. O Edge já vem marcado; se
  não houver Edge, vem marcado o primeiro navegador automático encontrado.
- Microsoft Edge continua com instalação automática em perfil separado, validada, agora com o
  botão da letra I no lugar do A+.
- Google Chrome e Mozilla Firefox mostram uma tela de passo a passo com letras grandes, botões
  para abrir a página de extensões do navegador e para abrir a pasta da extensão, e a instrução
  de fixar o botão. O passo a passo do Firefox explica que o add-on temporário precisa ser
  carregado de novo quando o navegador é fechado.
- Brave e Opera tentam instalação automática em perfil separado (`Navegador-brave` e
  `Navegador-opera`), marcada como "em teste". Se a extensão não aparecer no registro de
  preferências do perfil, o gerenciador cai no passo a passo do navegador.
- A escolha fica guardada em `%LOCALAPPDATA%\Integra\selecao.txt`. O atalho **Integra**
  (`--abrir`) abre o navegador automático principal marcado; se só houver navegadores manuais
  marcados, mostra o passo a passo. Ao marcar um navegador manual novo, o passo a passo aparece.
- **Remover a Integra** apaga também os perfis `Navegador-brave` e `Navegador-opera`, além do
  perfil `Navegador` do Edge, a extensão copiada e a seleção. Extensões carregadas à mão no
  Chrome, Firefox, Brave ou Opera continuam nesses navegadores e precisam ser removidas por
  eles.
- Ícone, executável, página de boas-vindas e textos atualizados para a marca nova (letra I).
- Testado no Windows com Edge 159.0.4402.78 e Chrome 159.0.8154.113: lista de navegadores e
  botões, passo a passo do Chrome e do Firefox na tela, só Chrome marcado, Brave simulado com
  passo a passo de reserva, nenhum navegador encontrado, instalação nova no Edge real com a
  página publicada, `--abrir` no Edge e no Chrome, remoção e janela **Como usar**.
- Não validado em execução: instalação automática em Brave e Opera de verdade, carga da
  extensão pelo passo a passo dentro do Chrome e do Firefox, `--abrir` em Brave e Opera,
  outros computadores e versões do Windows. O executável continua sem assinatura digital.

## Gerenciador para Windows 1.0.0 — 27/12/2026

Aplicativo à parte, para quem só quer usar a Integra sem passar pelas telas de desenvolvedor
do navegador.

- Instala a extensão (build do Edge), cria o atalho **Integra** na área de trabalho e no menu
  Iniciar e abre o Microsoft Edge já com a extensão carregada e o botão A+ fixado.
- Tem uma janela com letras grandes, botão único **Instalar e abrir a Integra**, uma tela
  **Como usar** e a opção **Remover a Integra**.
- Usa um perfil separado do Edge, com o nome Integra, e não pede permissão de administrador.
- Inclui a página de boas-vindas publicada no GitHub Pages em
  `gerenciador/boas-vindas.html`.
- Testado no Edge 159 no Windows: instalação nova, abertura seguinte, popup de login real e
  remoção. O executável não é assinado digitalmente e ainda não foi testado em outras
  versões do Windows.

## 2.0.0 — 27/12/2026

Primeira versão com login e com os novos recursos de acessibilidade. Mantém os ícones, as
cores, o tamanho da página e o alto contraste da versão 1.0.0.

### Novos recursos

- Login com Supabase Auth: entrar, criar conta e recuperar senha. A sessão fica em
  `storage.local`, é renovada ao abrir o popup e os recursos ficam bloqueados sem login.
- Leitura em voz alta com a Web Speech API: conteúdo principal, voz pt-BR preferencial,
  iniciar, pausar, continuar, parar, três velocidades e destaque do trecho lido.
- Cursor personalizado em três estilos (amarelo ampliado, preto com contorno branco e branco
  com contorno preto) para seta, mão e texto, com liga/desliga no popup.
- Modo de leitura com título e conteúdo principal, botões A−/A+ (16 a 36 px), saída por botão
  ou Esc e DOM original preservado.
- Restaurar configurações com confirmação: desliga os recursos em todas as abas abertas, volta
  as preferências ao padrão e mantém a sessão.
- Página de recuperação de senha (`supabase/recovery.html`), estrutura de perfis com RLS
  (`supabase/schema.sql`) e documentação do Supabase.

### Estrutura

- Manifestos separados para Chromium (Chrome, Edge, Brave e Opera), Firefox 140+ e Safari.
- Camada de compatibilidade entre `chrome.*` e `browser.*`.
- Build em Python sem dependências externas (`scripts/build.py`) e script de conversão do
  Safari (`scripts/build-safari.sh`).
- Testes ponta a ponta com Playwright, site local e Supabase Auth simulado.

### Nome

- A aplicação passou a se chamar **Integra — Tecnologia que inclui.**, com o nome curto
  **Integra**. Os pacotes são `integra-2.0.0-<navegador>.zip`.

### Limitações conhecidas

- Somente Chrome e Edge foram validados em execução. Firefox, Brave, Opera e Safari foram
  gerados, mas não testados em execução.
- A leitura em voz alta foi testada com fala simulada; o áudio depende das vozes do sistema.

## 1.0.0 — versão original

- Aumento do tamanho da página e alto contraste em uma extensão de manifesto V3 para Chrome.
