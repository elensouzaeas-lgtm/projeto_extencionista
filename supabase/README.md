# Supabase — login e estrutura de usuários

O Integra — Tecnologia que inclui. 2.1.0 usa o **Supabase Auth** para login (e-mail e senha).
A extensão só libera os recursos de acessibilidade depois que a pessoa entra na conta.
Nenhuma página visitada, histórico, texto lido ou preferência é enviado ao Supabase:
o banco guarda apenas o perfil mínimo da conta (e-mail e nome opcional). A pessoa também pode
excluir a própria conta pelo popup, pela função `public.delete_own_account()` descrita abaixo.

Este repositório já está configurado para o projeto
`https://nelyowcijjiiequezkdx.supabase.co`. A chave publishable está em
`config/supabase.json` e em `supabase/recovery.html`, e a página de recuperação está
publicada em
`https://elensouzaeas-lgtm.github.io/projeto_extencionista/supabase/recovery.html`.
As instruções abaixo servem para conferir o painel ou trocar de projeto.

Arquivos desta pasta:

| Arquivo | Para que serve |
| --- | --- |
| `schema.sql` | Cria `public.profiles`, RLS, permissões, gatilhos e a função `public.delete_own_account()`. Rode no SQL Editor do Supabase. |
| `recovery.html` | Página de "criar nova senha" aberta pelo link enviado por e-mail. Publique em qualquer hospedagem estática (GitHub Pages, Netlify, Vercel, bucket do Supabase...). |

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

Em *Authentication → URL Configuration*, confirme que a URL abaixo está em **Redirect URLs**:

```text
https://elensouzaeas-lgtm.github.io/projeto_extencionista/supabase/recovery.html
```

A extensão não precisa de redirecionamento para entrar nem para criar conta; usa essa URL
somente na recuperação de senha. O Supabase exige a URL completa nesse campo, por isso o
caminho relativo `supabase/recovery.html` do repositório não é usado diretamente no
`redirect_to`.

## 4. Página de recuperação de senha

O arquivo `recovery.html` já está preenchido com a URL e a chave pública do projeto e é
publicado pelo GitHub Pages. O link do e-mail traz os tokens no `#` da URL; a página lê o
`access_token`, limpa o endereço e envia a nova senha para `PUT /auth/v1/user`. Se o link
expirar, a página pede para solicitar outro na extensão.

Para usar a página padrão do Supabase, deixe `recoveryRedirectUrl` vazio em
`config/supabase.json` e gere a extensão de novo. O e-mail passa a levar para a página do
próprio Supabase.

## 5. Configuração da extensão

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

## 6. Testar rápido

1. Rode o build com sua URL e chave.
2. Instale a extensão (veja `docs/instalacao.md`) e clique no ícone.
3. Abra **Criar conta**, cadastre um e-mail que você controle e senha com pelo menos 6 caracteres.
4. Se a confirmação de e-mail estiver ligada, abra o link recebido; depois entre na extensão.
5. Feche e reabra o popup: a sessão deve continuar ativa até o token expirar (o popup renova
   sozinho usando o `refresh_token`).
6. Para testar a exclusão, entre com uma conta de teste, abra **Excluir conta** no fim da tela
   do aplicativo, digite `EXCLUIR`, clique em **Sim, excluir** e confirme que a conta sumiu de
   *Authentication → Users* e que o popup voltou para o login. Esse passo ainda não foi feito
   contra o projeto real: só contra o Supabase simulado dos testes.

## 7. Segurança e privacidade

- A extensão guarda os tokens (`access_token`, `refresh_token`) apenas em `storage.local` do
  navegador, nunca em `storage.sync` e nunca em servidores próprios.
- Ao sair, a sessão local é apagada na hora e a extensão avisa o Supabase em segundo plano.
- As preferências (tamanho da página, contraste, cursor, voz, modo de leitura) ficam em
  `storage.sync` do navegador e não são enviadas ao Supabase.
- O código usa apenas a API REST de autenticação do Supabase, com `fetch`, sem bibliotecas
  externas. A extensão não lê nem envia o conteúdo das páginas visitadas.
- A exclusão da conta é feita pela extensão chamando
  `POST /rest/v1/rpc/delete_own_account` com o token da pessoa. O banco identifica o usuário
  por `auth.uid()`, apaga só aquela conta e o perfil em cascata. A extensão nunca usa nem
  recebe a chave `service_role`. As preferências de acessibilidade continuam no navegador.
- Para apagar uma conta manualmente, use *Authentication → Users* no painel do Supabase. O
  perfil em `public.profiles` é removido em cascata (`on delete cascade`).

## 8. Problemas comuns

| Sintoma | Causa provável | O que fazer |
| --- | --- | --- |
| Popup mostra "Login ainda não configurado" | `config/supabase.json` vazio ou com valores de exemplo | Preencha e rode `python scripts/build.py` de novo. |
| "Não foi possível conectar ao servidor" | Sem internet, URL errada ou host fora de `host_permissions` | Confira a URL e gere o build novamente; recarregue a extensão. |
| "Confirme seu e-mail antes de entrar." | *Confirm email* ligado e conta ainda não confirmada | Abra o link enviado pelo Supabase. |
| E-mail de recuperação não chega | SMTP padrão do Supabase com limite de envios | Configure um SMTP próprio em *Project Settings → Auth*; o Supabase limita envios de teste. |
| Link de recuperação cai na página padrão do Supabase | `recoveryRedirectUrl` vazio ou fora de *Redirect URLs* | Cadastre a URL de `recovery.html` nas duas configurações. |
| Extensão diz que a sessão expirou logo depois de entrar | Token de renovação revogado (logout em outro lugar) ou expirado | Entre novamente. |
| "A exclusão de conta ainda não foi ativada neste servidor" | `schema.sql` antigo, sem `delete_own_account()` | Rode o `schema.sql` atualizado no **SQL Editor** do Supabase. |
| "Não foi possível excluir sua conta agora" | Falha de rede, função ausente ou erro inesperado no servidor | Confira se o schema foi rodado e tente de novo com internet. |
