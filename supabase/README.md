# Supabase — login e estrutura de usuários

O Integra — Tecnologia que inclui. 2.1.0 usa o **Supabase Auth** para login (e-mail e senha).
A extensão só libera os recursos de acessibilidade depois que a pessoa entra na conta.
Nenhuma página visitada, histórico, texto lido ou preferência é enviado ao Supabase:
o banco guarda apenas o perfil mínimo da conta (e-mail e nome opcional). A pessoa também pode
excluir a própria conta pelo popup, pela função `public.delete_own_account()` descrita abaixo.

Este repositório já está configurado para o projeto
`https://nelyowcijjiiequezkdx.supabase.co`. A chave publishable está em
`config/supabase.json`, em `supabase/recovery.html` e em `supabase/confirmacao.html`. As
páginas publicadas pelo GitHub Pages são:

- recuperação de senha: `https://elensouzaeas-lgtm.github.io/projeto_extencionista/supabase/recovery.html`
- confirmação de e-mail: `https://elensouzaeas-lgtm.github.io/projeto_extencionista/supabase/confirmacao.html`

As instruções abaixo servem para conferir o painel ou trocar de projeto.

Arquivos desta pasta:

| Arquivo | Para que serve |
| --- | --- |
| `schema.sql` | Cria `public.profiles`, RLS, permissões, gatilhos e a função `public.delete_own_account()`. Rode no SQL Editor do Supabase. |
| `recovery.html` | Página de "criar nova senha" aberta pelo link enviado por e-mail. |
| `confirmacao.html` | Página de confirmação de e-mail aberta pelo link do cadastro. Valida o link no Supabase antes de dizer que o e-mail foi confirmado. |

As duas páginas são estáticas e autocontidas (HTML, CSS e JavaScript no mesmo arquivo), sem
bibliotecas externas. O GitHub Pages publica a pasta do repositório como está, sem build.

## 1. Criar o projeto

1. Crie um projeto em <https://supabase.com> (anote a **Project URL** e a **anon public key** em
   *Project Settings → API*).
2. Em *Authentication → Providers → Email*, mantenha o provedor **Email** ativo.
3. Escolha como quer o cadastro:
   - **Com confirmação de e-mail (recomendado em produção):** deixe *Confirm email* ligado.
     A pessoa cria a conta, recebe um link, confirma e depois entra na extensão.
   - **Sem confirmação (mais simples para testar):** desligue *Confirm email*. O cadastro já
     devolve uma sessão e a pessoa entra direto.

## 2. Rodar o schema

1. No painel do Supabase, abra **SQL Editor → New query**.
2. Cole todo o conteúdo de `schema.sql` e clique em **Run**.
3. O script pode ser executado mais de uma vez sem erro. Ele cria:
   - `public.profiles` (um registro por usuário, com `id`, `email`, `nome`, datas);
   - **Row Level Security** ligada e forçada: cada usuário autenticado só lê o próprio perfil e só
     pode alterar o campo `nome`; o papel `anon` não tem acesso;
   - gatilho em `auth.users` que cria o perfil automaticamente no cadastro;
   - gatilho que atualiza `updated_at`;
   - `public.delete_own_account()`: função `security definer` que apaga a linha de quem chamou
     em `auth.users` usando `auth.uid()`. O perfil correspondente em `public.profiles` some em
     cascata. A execução é revogada de `public` e `anon` e liberada só para `authenticated`.
4. Em *Authentication → Users* você confere as contas criadas. Em *Table Editor → profiles*,
   os perfis correspondentes.

Se o projeto já tinha o schema da versão 2.0.0, **rode o `schema.sql` de novo**. A chave
publishable usada pela extensão não tem permissão para criar funções no banco, então a
atualização não pode ser feita pelo aplicativo: é preciso colar o arquivo no SQL Editor e
clicar em **Run**. Sem isso, o botão **Excluir conta** do popup mostra "A exclusão de conta
ainda não foi ativada neste servidor." e não apaga nada. No fim do arquivo há uma consulta de
verificação comentada que lista a função criada.

> A chave **anon** é pública por definição — ela vai dentro da extensão. A proteção real vem
> das políticas de RLS. **Nunca** coloque a chave `service_role` no arquivo de configuração da
> extensão nem em `recovery.html`.

## 3. Redirecionamentos de autenticação

Em *Authentication → URL Configuration* do painel do Supabase, configure:

**Site URL**

```text
https://elensouzaeas-lgtm.github.io/projeto_extencionista/supabase/confirmacao.html
```

**Redirect URLs** (adicione as duas):

```text
https://elensouzaeas-lgtm.github.io/projeto_extencionista/supabase/confirmacao.html
https://elensouzaeas-lgtm.github.io/projeto_extencionista/supabase/recovery.html
```

A extensão não manda `redirect_to` no cadastro nem no login, então o link de confirmação do
modelo padrão do Supabase usa a **Site URL**. É por isso que a Site URL precisa apontar para
`confirmacao.html`, e não para a página de recuperação. A recuperação de senha continua
mandando `recoveryRedirectUrl` (a URL de `recovery.html`) no `redirect_to`; essa URL e a de
confirmação precisam estar em **Redirect URLs**, porque o Supabase exige a URL completa nesse
campo e não aceita caminho relativo.

## 4. Página de recuperação de senha

O arquivo `recovery.html` já está preenchido com a URL e a chave pública do projeto e é
publicado pelo GitHub Pages. O link do e-mail traz os tokens no `#` da URL; a página lê o
`access_token`, limpa o endereço e envia a nova senha para `PUT /auth/v1/user`. Se o link
expirar, a página pede para solicitar outro na extensão.

Para usar a página padrão do Supabase, deixe `recoveryRedirectUrl` vazio em
`config/supabase.json` e gere a extensão de novo. O e-mail passa a levar para a página do
próprio Supabase.

## 5. Página de confirmação de e-mail

O arquivo `confirmacao.html` é a página que abre quando a pessoa clica no link de confirmação
do cadastro. Ela só mostra "E-mail confirmado com sucesso!" depois de o Supabase confirmar o
usuário. Abrir a página sem token, ou com o link já usado, não confirma nada.

Estados da página:

- **Confirmando e-mail:** tela de carregamento enquanto a página fala com o Supabase.
- **E-mail confirmado:** mostra o e-mail da conta, o botão **Continuar para a Integra** (abre
  `gerenciador/boas-vindas.html`) e um redirecionamento automático para essa página depois de
  15 segundos, que pode ser cancelado em **Ficar nesta página**.
- **Confirmação já realizada:** quando o mesmo navegador abre de novo um link que já confirmou,
  avisa que o e-mail já está confirmado e mostra o e-mail quando ele é conhecido.
- **Link inválido ou expirado:** para link expirado, já usado, alterado, de outro tipo (como
  recuperação de senha) ou aberto sem link. Explica o que aconteceu e oferece o formulário
  **Receber um novo link**.
- **Erro na confirmação:** para falha de rede, do servidor ou limite de tentativas. Mostra um
  texto simples, sem detalhes técnicos, e permite tentar de novo ou pedir um novo link.

A página aceita dois formatos de retorno do Supabase:

1. **Link direto com `token_hash`** (modelo de e-mail personalizado): abre
   `confirmacao.html?token_hash=...&type=email` e valida o token em
   `POST /auth/v1/verify`. O e-mail só aparece como confirmado se a resposta do Supabase vier
   com o usuário confirmado.
2. **Redirecionamento padrão do Supabase:** o Supabase valida o token e devolve a página com
   `#access_token=...&type=signup`. A página confere a sessão em `GET /auth/v1/user` e só
   mostra sucesso se o usuário estiver com o e-mail confirmado. Os tokens são apagados da
   barra de endereço antes da requisição e a sessão temporária é encerrada em seguida
   (`POST /auth/v1/logout`).

### Modelo de e-mail de confirmação

O jeito recomendado é usar o link direto com `token_hash`, que funciona mesmo que a pessoa
abra o e-mail em outro navegador ou computador. Em *Authentication → Email Templates →
Confirm signup* (em português, *Confirme seu cadastro*), troque o link do botão por:

```html
<a href="https://elensouzaeas-lgtm.github.io/projeto_extencionista/supabase/confirmacao.html?token_hash={{ .TokenHash }}&type=email">Confirmar e-mail</a>
```

Mantenha o restante do modelo como está (saudação, texto e o aviso de que, se a pessoa não
criou a conta, pode ignorar a mensagem). O link precisa ser exatamente o endereço publicado,
com `https`. No HTML do modelo, o `&` entre os parâmetros pode ser escrito como `&amp;` ou
como `&`; os dois jeitos funcionam no navegador e nos clientes de e-mail.

Se o modelo não for alterado, o Supabase envia o `ConfirmationURL` padrão, que redireciona
para a **Site URL** com os tokens no `#`. A página `confirmacao.html` também funciona nesse
formato, desde que a Site URL seja a indicada acima. Nesse caso, o link pode abrir na página
padrão do Supabase se a Site URL ainda estiver com o valor antigo.

> Em projetos do plano gratuito criados a partir de 3 de junho de 2026, o Supabase pode
> bloquear a edição dos modelos de e-mail enquanto o projeto não tiver um SMTP próprio (ou
> outro recurso equivalente). Se o editor aparecer bloqueado, use o modelo padrão com a Site
> URL correta ou configure um SMTP próprio em *Project Settings → Auth*.

### Pedir um novo link

Quando o link está inválido, expirado ou a confirmação falha, o formulário da página pede o
e-mail e chama `POST /auth/v1/resend` com `type: "signup"` e `redirect_to` apontando para
`confirmacao.html`. A resposta é sempre neutra ("se este e-mail estiver cadastrado..."), para
não revelar se a conta existe. O endereço usado no `redirect_to` precisa estar em **Redirect
URLs**; por isso a URL de confirmação aparece nas duas listas.

### Testar o cadastro e a confirmação de ponta a ponta

1. Publique a pasta no GitHub Pages (veja a seção "Publicar no GitHub Pages" abaixo) e confira
   que `https://elensouzaeas-lgtm.github.io/projeto_extencionista/supabase/confirmacao.html`
   abre e mostra "Link de confirmação não encontrado" (é o esperado sem token).
2. No Supabase, deixe a **Site URL** e as **Redirect URLs** como acima e deixe *Confirm email*
   ligado em *Authentication → Providers → Email*. Se possível, aplique também o modelo com
   `token_hash` descrito acima.
3. Instale a extensão (build de produção, com `config/supabase.json`), clique no ícone e crie
   uma conta com um e-mail que você controle.
4. Abra o e-mail recebido e clique no botão de confirmação. A página deve mostrar primeiro
   "Estamos verificando seu e-mail...", depois "E-mail confirmado com sucesso!", o e-mail
   cadastrado e o botão **Continuar para a Integra**. A URL na barra de endereço fica limpa,
   sem `token_hash` nem `access_token`.
5. Clique no link do mesmo e-mail outra vez, no mesmo navegador: a página deve mostrar "Seu
   e-mail já está confirmado".
6. Abra o link com o final alterado (por exemplo, troque um caractere do `token_hash`): a
   página deve mostrar "Link inválido ou expirado" e o formulário **Receber um novo link**.
7. Volte à extensão e entre com o e-mail e a senha. A conta deve estar confirmada em
   *Authentication → Users*.

O caminho até o passo 3 (envio real do e-mail) depende do SMTP do projeto e não pode ser
verificado pela chave publishable.

### Publicar no GitHub Pages

O repositório já publica a branch `main`, pasta raiz (`/`). Para atualizar a página, basta
commitar `supabase/confirmacao.html` e enviar para o GitHub; o Pages reconstrói o site em
alguns minutos. Não há build nem variável de ambiente para configurar. Se o Pages ainda não
estiver ligado no repositório, ative em *Settings → Pages → Build and deployment → Source:
Deploy from a branch*, branch `main`, pasta `/ (root)`.

## 6. Configuração da extensão

O arquivo `config/supabase.json` do repositório já está preenchido:

```json
{
  "supabaseUrl": "https://nelyowcijjiiequezkdx.supabase.co",
  "supabaseAnonKey": "sb_publishable_...",
  "recoveryRedirectUrl": "https://elensouzaeas-lgtm.github.io/projeto_extencionista/supabase/recovery.html"
}
```

O build injeta esses valores em `shared/config.js` e autoriza somente a origem do Supabase em
`host_permissions`:

```bash
python scripts/build.py
```

Sem configuração o build ainda funciona, mas o popup mostra "Login ainda não configurado" e
não há como entrar. Os valores de exemplo `SEU-PROJETO` e `SUA_CHAVE...` são tratados como não
configurados.

## 7. Testar rápido

1. Rode o build com sua URL e chave.
2. Instale a extensão (veja `docs/instalacao.md`) e clique no ícone.
3. Abra **Criar conta**, cadastre um e-mail que você controle e senha com pelo menos 6 caracteres.
4. Se a confirmação de e-mail estiver ligada, abra o link recebido. A página
   `confirmacao.html` deve confirmar o e-mail e oferecer **Continuar para a Integra**. Depois
   entre na extensão. O passo a passo completo está na seção 5 ("Testar o cadastro e a
   confirmação de ponta a ponta").
5. Feche e reabra o popup: a sessão deve continuar ativa até o token expirar (o popup renova
   sozinho usando o `refresh_token`).
6. Para testar a exclusão, entre com uma conta de teste, abra **Excluir conta** no fim da tela
   do aplicativo, digite `EXCLUIR`, clique em **Sim, excluir** e confirme que a conta sumiu de
   *Authentication → Users* e que o popup voltou para o login. Esse passo ainda não foi feito
   contra o projeto real: só contra o Supabase simulado dos testes.

## 8. Segurança e privacidade

- A extensão guarda os tokens (`access_token`, `refresh_token`) apenas em `storage.local` do
  navegador, nunca em `storage.sync` e nunca em servidores próprios.
- Ao sair, a sessão local é apagada na hora e a extensão avisa o Supabase em segundo plano.
- As preferências (tamanho da página, contraste, cursor, voz, modo de leitura) ficam em
  `storage.sync` do navegador e não são enviadas ao Supabase.
- O código usa apenas a API REST de autenticação do Supabase, com `fetch`, sem bibliotecas
  externas. A extensão não lê nem envia o conteúdo das páginas visitadas.
- A página de confirmação usa somente a chave publishable, faz requisições apenas para o
  domínio do Supabase (CSP `connect-src` restrito a ele), apaga os tokens da barra de endereço
  antes de falar com o servidor e não guarda tokens nem e-mail no navegador. Ela só mostra
  sucesso depois que o Supabase devolve o usuário com o e-mail confirmado. A sessão temporária
  criada no clique é encerrada em seguida.
- Para lembrar que o link já foi usado naquele navegador, a página guarda em `localStorage`
  um registro `integraEmailConfirmado` com o hash SHA-256 do token, o id do usuário e a data
  (validade de 30 dias), e uma marca de sessão em `sessionStorage`. Quem preferir não guardar
  nada pode limpar os dados do site no navegador; a confirmação no Supabase não muda.
- A página de confirmação e a de recuperação não usam rastreamento, cookies, fontes externas
  nem scripts de terceiros. O GitHub Pages registra os acessos como qualquer hospedagem
  estática.
- A exclusão da conta é feita pela extensão chamando
  `POST /rest/v1/rpc/delete_own_account` com o token da pessoa. O banco identifica o usuário
  por `auth.uid()`, apaga só aquela conta e o perfil em cascata. A extensão nunca usa nem
  recebe a chave `service_role`. As preferências de acessibilidade continuam no navegador.
- Para apagar uma conta manualmente, use *Authentication → Users* no painel do Supabase. O
  perfil em `public.profiles` é removido em cascata (`on delete cascade`).

## 9. Problemas comuns

| Sintoma | Causa provável | O que fazer |
| --- | --- | --- |
| Popup mostra "Login ainda não configurado" | `config/supabase.json` vazio ou com valores de exemplo | Preencha e rode `python scripts/build.py` de novo. |
| "Não foi possível conectar ao servidor" | Sem internet, URL errada ou host fora de `host_permissions` | Confira a URL e gere o build novamente; recarregue a extensão. |
| "Confirme seu e-mail antes de entrar." | *Confirm email* ligado e conta ainda não confirmada | Abra o link enviado pelo Supabase e conclua a confirmação na página. |
| E-mail de confirmação ou de recuperação não chega | SMTP padrão do Supabase com limite de envios | Configure um SMTP próprio em *Project Settings → Auth*; o Supabase limita envios de teste. Confira também a caixa de spam. |
| Link de confirmação cai na página padrão do Supabase ou em outra página | **Site URL** ainda com o valor antigo e modelo de e-mail padrão | Coloque a URL de `confirmacao.html` em **Site URL** ou use o modelo com `token_hash` descrito na seção 5. |
| `confirmacao.html` mostra "Link de confirmação não encontrado" ao abrir sem link | A página foi aberta direto, sem o token do e-mail | É o comportamento esperado. Abra pelo botão do e-mail ou peça um novo link na própria página. |
| `confirmacao.html` mostra "Link inválido ou expirado" com um link recém-recebido | Link já usado, expirado, copiado pela metade ou aberto em outro fluxo (por exemplo, recuperação de senha) | Peça um novo link no formulário da página e abra o mais recente. Se o botão do e-mail continuar levando ao endereço errado, confira a **Site URL** e o modelo de e-mail. |
| O botão do e-mail abre a página certa, mas o e-mail não chega a ser confirmado | Token inválido para o projeto, Site URL de outro projeto ou conta já confirmada | Confira se `confirmacao.html` usa a mesma URL e a mesma chave publishable de `config/supabase.json`. Se a conta já estiver confirmada, entre pela extensão. |
| "Não foi possível pedir um novo link agora" | Falha de rede, servidor fora do ar ou limite de envios do Supabase | Tente de novo em alguns minutos; se persistir, verifique o SMTP e os logs em *Authentication → Logs*. |
| Editor do modelo de e-mail bloqueado no painel | Projeto do plano gratuito criado a partir de 03/06/2026 sem SMTP próprio | Use o modelo padrão com a **Site URL** correta ou configure um SMTP próprio em *Project Settings → Auth*. |
| Link de recuperação cai na página padrão do Supabase | `recoveryRedirectUrl` vazio ou fora de *Redirect URLs* | Cadastre a URL de `recovery.html` nas duas configurações. |
| Extensão diz que a sessão expirou logo depois de entrar | Token de renovação revogado (logout em outro lugar) ou expirado | Entre novamente. |
| "A exclusão de conta ainda não foi ativada neste servidor" | `schema.sql` antigo, sem `delete_own_account()` | Rode o `schema.sql` atualizado no **SQL Editor** do Supabase. |
| "Não foi possível excluir sua conta agora" | Falha de rede, função ausente ou erro inesperado no servidor | Confira se o schema foi rodado e tente de novo com internet. |
