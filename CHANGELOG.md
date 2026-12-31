# Histórico de alterações

## Repositório renomeado para projeto_extensionista — 30/12/2026

O repositório no GitHub passou de `projeto_extencionista` para `projeto_extensionista`.
Todos os links do repositório, do GitHub Pages, da configuração, da documentação, das
páginas públicas e dos testes foram atualizados para o novo endereço.

- Endereços novos: `https://github.com/elensouzaeas-lgtm/projeto_extensionista` e
  `https://elensouzaeas-lgtm.github.io/projeto_extensionista/`.
- `config/supabase.json` e `config/supabase.example.json` atualizados; a extensão, os seis
  pacotes `.zip` por navegador e o gerenciador 1.2.0 (`.exe` e `.zip`) foram gerados de novo
  com a nova URL de recuperação de senha.
- Assets das Releases `v2.1.0` e `gerenciador-v1.2.0` substituídos pelos arquivos novos e
  pacote do repositório `integra-v2.1.0.zip` gerado de novo.
- No painel do Supabase, atualizar manualmente o Site URL e as Redirect URLs para o novo
  caminho do GitHub Pages (`.../projeto_extensionista/supabase/confirmacao.html` e
  `.../projeto_extensionista/supabase/recovery.html`).

## Gerenciador 1.2.0 manual e correção do falso positivo do antivírus — 28/12/2026

O gerenciador para Windows passou a ser totalmente manual e o falso positivo do Microsoft
Defender foi corrigido na origem. A extensão continua na versão 2.1.0; os pacotes foram gerados
de novo.

- Gerenciador 1.2.0: a tela inicial lista os navegadores encontrados e explica que a Integra
  não instala nada sozinha; clicar em um navegador abre o guia manual e o botão **Voltar aos
  navegadores** retorna à lista para ver outro navegador.
- Removidos do gerenciador: instalação automática, perfis separados, caixas de marcar, seleção
  salva, abertura do navegador e o atalho "Integra - instalar em outro navegador". O comando
  `--abrir` abre a tela inicial como os demais.
- Continuam: cópia da extensão para `%LOCALAPPDATA%\Integra\Extensao`, atalho **Integra** na
  área de trabalho e no menu Iniciar, **Abrir a pasta da extensão**, **Como usar a Integra** e
  **Remover a Integra**.
- Falso positivo do antivírus: o Microsoft Defender marcava `popup.html` como
  `Trojan:Script/Wacatac.B!ml` por causa de comentários HTML; os comentários foram simplificados
  em `src/popup.html`. Os seis pacotes de extensão, o executável do gerenciador, o `.zip` do
  gerenciador, o pacote do repositório e os arquivos da Release v2.1.0 foram gerados de novo e
  verificados com o Defender atualizado, sem detecções.
- Página nova `gerenciador/como-instalar.html`, publicada no GitHub Pages em
  `https://elensouzaeas-lgtm.github.io/projeto_extensionista/gerenciador/como-instalar.html`:
  a pessoa escolhe primeiro o sistema (**Windows**, **macOS (Mac)** ou **Linux**), depois o
  navegador, vê o passo a passo manual com a descompactação certa de cada sistema, baixa só o
  `.zip` e usa **Voltar aos navegadores** para trocar de navegador. A página avisa em destaque
  que o `.exe` do gerenciador só funciona no Windows e não oferece `.exe` no Mac nem no Linux;
  no Mac, quem usa o Safari encontra o link para o passo a passo com Xcode na documentação.
- `gerenciador/boas-vindas.html` atualizada para o fluxo manual, com link para a página nova, e
  documentação revisada (`README.md`, `docs/instalacao.md`, `gerenciador/README.md`,
  `gerenciador/LEIA-ME.txt` e `docs/testes.md`).
- `README.md` e `docs/instalacao.md` deixam explícito que o `.exe` só funciona no Windows e
  trazem links diretos para baixar os cinco `.zip` no macOS e no Linux, com instruções de
  descompactação para cada sistema.
- Testes em 28/12/2026: 150/150 verificações do gerenciador 1.2.0 com navegadores simulados;
  615/615 verificações da página Como instalar a Integra no Chromium (computador e celular, com
  os três sistemas e os quinze tutoriais).
- Release nova do gerenciador (`gerenciador-v1.2.0`, com `IntegraGerenciador.exe` e
  `IntegraGerenciador-1.2.0.zip`); a Release `v2.1.0` recebeu os pacotes limpos e as Releases
  antigas com arquivos marcados pelo Defender foram removidas.

## Mensagens de cadastro e limite de e-mail — 28/12/2026

Ao criar uma conta, o popup podia mostrar "Não foi possível concluir a operação. Tente novamente"
quando o Supabase recusava o envio do e-mail de confirmação (limite de envios ou endereço não
autorizado no envio padrão) ou quando o servidor de login tinha uma falha inesperada. A extensão
continua na versão 2.1.0; os pacotes em `dist/packages/` foram gerados de novo.

- Mensagens amigáveis, sem detalhes técnicos, para limite de e-mails, endereço não autorizado,
  criação de contas por e-mail desativada e erro inesperado do servidor de login.
- Quando o e-mail já está cadastrado e confirmado, o popup agora avisa "Este e-mail já está
  cadastrado. Tente entrar." em vez de dizer que enviou um link de confirmação.
- As páginas de confirmação e de recuperação de senha diferenciam o limite de e-mails do limite
  de tentativas e avisam quando o envio para o endereço não foi autorizado.
- Documentação atualizada com o limite de 2 e-mails por hora do envio padrão do Supabase e a
  recomendação de configurar um SMTP próprio.
- Testes novos para cadastro (limite de e-mails, endereço não autorizado, erro do servidor,
  e-mail já cadastrado e recurso desativado), exclusão e nova conta com o mesmo e-mail e
  respostas de reenvio nas páginas.
- Testes em 28/12/2026: 16/16 nos casos de cadastro e exclusão (8 no Chromium e 8 no Edge),
  33/33 na página de confirmação (1 verificação estática e 16 casos em cada navegador) e 25/25
  na página de recuperação (1 verificação estática e 12 casos em cada navegador).

## Correção da recuperação de senha — 28/12/2026

A página de recuperação de senha não reconhecia o formato de link enviado pelo Supabase e
mostrava "Link inválido ou incompleto". A extensão continua na versão 2.1.0; não foi preciso
gerar pacotes novos.

- `supabase/recovery.html` reescrita com a marca da Integra, layout responsivo, foco visível,
  alvos de toque grandes e respeito a "reduzir movimento".
- Aceita o redirecionamento padrão do Supabase (tokens no `#`) e o link direto com
  `?token_hash=...&type=recovery`; valida o link no Supabase antes de mostrar o formulário de
  nova senha.
- Estados de verificação, nova senha, "Senha alterada com sucesso!", link inválido ou expirado,
  link de recuperação não encontrado e erro de rede ou servidor sem detalhes técnicos.
- Campos de nova senha e confirmação, botão **Mostrar senhas**, validação local e mensagens
  amigáveis para senha fraca, igual à antiga, excesso de tentativas e falhas de conexão.
- Formulário **Receber um novo link** nos estados de link inválido e de erro.
- Tokens apagados da barra de endereço antes das chamadas, sem armazenamento no navegador;
  sessão temporária encerrada depois de salvar a nova senha.
- `supabase/confirmacao.html` passou a encaminhar links de recuperação que caiam nela para
  `recovery.html`, sem tratá-los como confirmação de cadastro.
- Documentação atualizada e testes novos: 25/25 na página de recuperação (uma verificação
  estática e 12 casos no Chromium e no Edge) e 17/17 na confirmação em cada navegador. O ciclo
  completo com um e-mail real não foi validado e depende do painel e do SMTP.

## Página de confirmação de e-mail — 27/12/2026

Página estática nova para receber o link de confirmação do cadastro. A extensão continua na
versão 2.1.0; não foi preciso gerar pacotes novos.

- `supabase/confirmacao.html` publicada pelo GitHub Pages em
  `https://elensouzaeas-lgtm.github.io/projeto_extensionista/supabase/confirmacao.html`, com a
  marca da Integra, layout responsivo, foco visível, alvos de toque grandes e respeito a
  "reduzir movimento".
- Estados: verificação, "E-mail confirmado com sucesso!" (com botão **Continuar para a
  Integra** e redirecionamento automático em 15 segundos, que pode ser cancelado), "Seu e-mail
  já está confirmado", "Link inválido ou expirado" e erro de confirmação sem detalhes técnicos.
- Valida o link no Supabase antes de mostrar sucesso, nos formatos com `token_hash` e com
  redirecionamento padrão. Usa somente a chave pública, limpa os tokens da barra de endereço e
  encerra a sessão temporária.
- Formulário **Receber um novo link** nos estados de link inválido e de erro, com mensagens
  neutras.
- Para reconhecer um link já usado no mesmo navegador, guarda apenas um registro local sem
  dados pessoais ou tokens, com validade de 30 dias.
- Documentação atualizada com Site URL, Redirect URLs, modelo de e-mail recomendado e o passo
  a passo de teste.
- Testes novos: 17/17 no Chromium e 17/17 no Edge contra o Supabase simulado. A página
  publicada foi testada contra o Supabase real com token inválido e mostrou "Link inválido ou
  expirado". O ciclo com e-mail real não foi validado e depende do painel e do SMTP.

## 2.1.0 — 27/12/2026

Versão com a marca nova e exclusão de conta pelo próprio popup.

- Ícone e marca da Integra trocados pela letra **I** amarela em um quadrado azul-marinho
  arredondado nos ícones da extensão, no gerenciador, na página de recuperação de senha, na
  página de confirmação e na página de boas-vindas.
- **Excluir conta** no fim da tela do aplicativo, com confirmação em duas etapas: digitar
  `EXCLUIR` e clicar em **Sim, excluir**. A conta e o perfil são apagados e o popup volta para
  o login; as preferências locais continuam.
- `supabase/schema.sql` atualizado com a função de exclusão da própria conta. Quem já usava o
  projeto precisa rodar o schema atualizado no SQL Editor do Supabase.
- Pacotes renomeados para `integra-2.1.0-<navegador>.zip`.
- Testes: 45/45 casos no Chromium e 45/45 no Edge em 27/12/2026.

## Gerenciador para Windows 1.1.1 — 28/12/2026

O gerenciador ganha um atalho do menu Iniciar, "Integra - instalar em outro navegador", que
abre a janela do gerenciador sem argumentos para marcar um navegador novo depois da primeira
instalação, sem reabrir o navegador que já estava pronto.

- Novo atalho no menu Iniciar: "Integra - instalar em outro navegador" (sem o --abrir), para
  instalar a Integra em outro navegador depois da primeira instalação; removido junto com o
  gerenciador.
- O passo a passo de um navegador novo não é mais coberto pelo navegador automático antigo:
  navegadores automáticos marcados pela primeira vez abrem depois dos guias; quando não há nada
  novo para instalar, navegadores manuais abrem no perfil normal (o Firefox ainda mostra o passo
  a passo para recarregar o complemento temporário).
- O texto do botão principal muda conforme a escolha: "Abrir a Integra" quando já está instalada
  e não há navegador novo marcado; "Instalar e abrir a Integra" quando há um navegador novo.
- A página de boas-vindas explica como abrir o gerenciador para instalar em outro navegador.
- Testes: 63/63 verificações com navegadores simulados (instalação nova, adicionar navegador,
  atalhos, abertura pelo atalho e remoção). A extensão continua na versão 2.1.0. O executável
  não é assinado digitalmente.

## Gerenciador para Windows 1.1.0 — 27/12/2026

O gerenciador passou a encontrar os navegadores instalados e deixar a pessoa escolher em quais
quer usar a Integra.

- Lista de navegadores encontrados (Edge, Chrome, Brave, Opera e Firefox) com caixas de marcar,
  **Marcar todos** e **Desmarcar todos**. O Edge já vem marcado.
- Edge com instalação automática em perfil separado. Chrome e Firefox com passo a passo na
  tela. Brave e Opera tentam instalação automática (em teste) e mostram o passo a passo se a
  extensão não aparecer no perfil.
- A escolha fica guardada em `%LOCALAPPDATA%\Integra\selecao.txt`. O atalho **Integra** abre o
  navegador automático principal marcado.
- **Remover a Integra** apaga perfis separados, extensão copiada, seleção e atalhos.
- Ícone, executável, página de boas-vindas e textos com a marca nova.
- Testado no Windows com Edge 159 e Chrome 159. A instalação automática em Brave e Opera não
  foi executada. O executável não é assinado digitalmente.

## Gerenciador para Windows 1.0.0 — 27/12/2026

Primeira versão do gerenciador, só para Microsoft Edge: instalação em perfil separado, atalho
**Integra**, tela **Como usar**, remoção e página de boas-vindas publicada no GitHub Pages.
Testado no Edge 159 no Windows.

## 2.0.0 — 27/12/2026

Primeira versão com login e com os novos recursos de acessibilidade.

- Login com Supabase Auth: entrar, criar conta e recuperar senha. A sessão fica no
  armazenamento local do navegador e os recursos ficam bloqueados sem login.
- Leitura em voz alta, cursor personalizado em três estilos, modo de leitura, restauração das
  configurações e página de recuperação de senha.
- Estrutura de perfis com permissões no banco e documentação do Supabase.
- Manifestos para Chromium, Firefox 140+ e Safari, build em Python, testes de ponta a ponta
  com Playwright e o nome novo **Integra — Tecnologia que inclui.**.

## 1.0.0 — versão original

Extensão para aumento do tamanho da página e alto contraste no Chrome.
