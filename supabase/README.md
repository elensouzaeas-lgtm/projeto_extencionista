# Supabase — configuração do projeto

O Integra usa o Supabase Auth para login, confirmação de e-mail e recuperação de senha. A
extensão e as páginas desta pasta usam somente a chave pública (publishable) do projeto.
Nenhuma chave secreta fica no repositório, na extensão ou nas páginas.

Arquivos desta pasta:

| Arquivo | Para que serve |
| --- | --- |
| `schema.sql` | Cria a estrutura de perfis, as permissões e a exclusão da própria conta. Rode no SQL Editor do Supabase. |
| `recovery.html` | Página de criar nova senha, aberta pelo link enviado por e-mail. |
| `confirmacao.html` | Página de confirmação de e-mail, aberta pelo link do cadastro. |

As duas páginas são estáticas, sem build e sem bibliotecas externas. O GitHub Pages publica o
repositório como está:

- nova senha: `https://elensouzaeas-lgtm.github.io/projeto_extencionista/supabase/recovery.html`
- confirmação de e-mail: `https://elensouzaeas-lgtm.github.io/projeto_extencionista/supabase/confirmacao.html`

## 1. Projeto e banco

1. O projeto Supabase já está configurado em `config/supabase.json`. Para trocar de projeto,
   edite esse arquivo e as páginas desta pasta e rode o build da extensão.
2. Em *Authentication → Providers → Email*, mantenha o provedor **Email** ativo e deixe
   **Confirm email** ligado (recomendado em produção).
3. Abra **SQL Editor → New query**, cole todo o conteúdo de `schema.sql` e clique em **Run**.
   O script pode ser executado mais de uma vez sem erro. Ele cria a tabela de perfis com
   permissão restrita ao próprio usuário e a função que permite apagar a própria conta.

Quem já tinha rodado uma versão anterior do schema precisa rodá-lo de novo para o botão
**Excluir conta** do popup funcionar. Enquanto isso, o popup mostra que a exclusão ainda não
foi ativada no servidor. A chave pública não tem permissão para criar funções no banco.

## 2. Authentication → URL Configuration

Configure no painel:

**Site URL**

```text
https://elensouzaeas-lgtm.github.io/projeto_extencionista/supabase/confirmacao.html
```

**Redirect URLs** (as duas):

```text
https://elensouzaeas-lgtm.github.io/projeto_extencionista/supabase/confirmacao.html
https://elensouzaeas-lgtm.github.io/projeto_extencionista/supabase/recovery.html
```

A extensão não envia `redirect_to` no cadastro, então o link do modelo padrão usa a **Site
URL**. É por isso que a Site URL aponta para `confirmacao.html`, e não para a página de
recuperação. A recuperação de senha envia a URL de `recovery.html`, que também precisa estar
em **Redirect URLs**. O Supabase exige a URL completa nesses campos.

## 3. Página de confirmação de e-mail

O arquivo `confirmacao.html` é a página aberta pelo link de confirmação do cadastro. Ela só
mostra "E-mail confirmado com sucesso!" depois de confirmar o link no Supabase.

- **Confirmando:** mostra "Estamos verificando seu e-mail...".
- **Confirmado:** mostra o e-mail, o botão **Continuar para a Integra** (abre
  `gerenciador/boas-vindas.html`) e um redirecionamento automático para essa página após 15
  segundos, que pode ser cancelado em **Ficar nesta página**.
- **Já confirmado:** quando o mesmo navegador abre de novo um link já usado, avisa que o e-mail
  já está confirmado e mostra o e-mail quando ele é conhecido.
- **Link inválido ou expirado:** para link expirado, já usado, alterado, de outro tipo ou aberto
  sem link. Oferece o formulário **Receber um novo link**.
- **Erro:** para falha de rede, do servidor ou excesso de tentativas, sem detalhes técnicos.
  Permite tentar de novo ou pedir um novo link.

A página aceita os dois formatos de retorno do Supabase: o link direto com `token_hash` e o
redirecionamento padrão, que chega com os tokens no `#` da URL. Nos dois casos valida no
Supabase antes de mostrar sucesso, limpa os tokens da barra de endereço e não os guarda no
navegador.

### Modelo de e-mail de confirmação (opcional)

O jeito recomendado é usar o link direto com `token_hash`, que funciona mesmo quando a pessoa
abre o e-mail em outro navegador. Em *Authentication → Email Templates → Confirm signup* (no
painel atual, *Authentication → Emails*), troque o link do botão por:

```html
<a href="https://elensouzaeas-lgtm.github.io/projeto_extencionista/supabase/confirmacao.html?token_hash={{ .TokenHash }}&type=email">Confirmar e-mail</a>
```

Mantenha o restante do modelo como está. No HTML, o `&` entre os parâmetros pode ser escrito
como `&amp;` ou como `&`.

Se o modelo não for alterado, o Supabase envia o link padrão, que redireciona para a **Site
URL**. A página funciona do mesmo jeito, desde que a Site URL seja a indicada acima.

Em projetos do plano gratuito criados a partir de 3 de junho de 2026, o editor de modelos pode
ficar bloqueado enquanto o projeto usar o envio padrão do Supabase. Nesse caso, use o modelo
padrão com a Site URL correta ou configure um SMTP próprio em *Project Settings → Auth* (ou
*Authentication → Emails → SMTP Settings*).

### Pedir um novo link

Nos estados de link inválido e de erro, o formulário pede o e-mail e solicita ao Supabase um
novo link de cadastro. A mensagem é neutra e não revela se a conta existe. O endereço de
retorno é a própria página de confirmação, por isso ela precisa estar em **Redirect URLs**.

## 4. Página de recuperação de senha

`recovery.html` é aberta pelo link de recuperação de senha. A pessoa define a nova senha na
própria página, que usa somente a chave pública e não guarda os tokens no navegador. Se o link
expirar, é preciso pedir outro na extensão. Para usar a página padrão do Supabase, deixe
`recoveryRedirectUrl` vazio em `config/supabase.json` e gere a extensão de novo.

## 5. Configuração da extensão

O arquivo `config/supabase.json` do repositório já está preenchido com a URL do projeto e a
chave pública. O build injeta esses valores na extensão:

```bash
python scripts/build.py
```

Sem configuração, o build ainda funciona, mas o popup mostra "Login ainda não configurado".
As variáveis `INTEGRA_SUPABASE_URL`, `INTEGRA_SUPABASE_ANON_KEY` e
`INTEGRA_RECOVERY_REDIRECT_URL` substituem os valores do arquivo quando definidas.

## 6. Testar o cadastro e a confirmação

1. Abra a página de confirmação sem link. Deve aparecer "Link de confirmação não encontrado".
2. Confira a **Site URL**, as **Redirect URLs** e o **Confirm email** ligado.
3. Instale a extensão, clique no ícone e crie uma conta com um e-mail que você controle.
4. Abra o e-mail e clique no botão de confirmação. A página deve mostrar "Estamos verificando
   seu e-mail..." e depois "E-mail confirmado com sucesso!", com o e-mail e o botão
   **Continuar para a Integra**.
5. Abra o mesmo link de novo no mesmo navegador: deve aparecer "Seu e-mail já está confirmado".
6. Altere um caractere do link: deve aparecer "Link inválido ou expirado" com o formulário de
   novo link.
7. Entre na extensão com e-mail e senha e confira a conta em *Authentication → Users*.

O envio padrão do Supabase costuma entregar apenas para e-mails de membros da equipe do
projeto e tem limite de poucos envios por hora. Para enviar a qualquer pessoa, configure um
SMTP próprio. Se o e-mail não chegar, confira a caixa de spam e as configurações de SMTP.

## 7. Segurança e privacidade

- Somente a chave pública é usada. Nunca coloque a chave secreta (`service_role`) em
  `config/supabase.json`, na extensão ou nas páginas HTML.
- O acesso aos perfis é controlado pelas permissões do banco. A exclusão de conta só apaga a
  conta de quem está autenticado.
- A extensão guarda a sessão apenas no armazenamento local do navegador e não envia o
  conteúdo das páginas visitadas.
- As páginas de confirmação e de recuperação só se comunicam com o Supabase, não usam cookies,
  rastreamento, fontes externas nem scripts de terceiros. A página de confirmação não guarda
  tokens nem e-mail; para lembrar que um link já foi usado naquele navegador, guarda apenas um
  registro local sem dados pessoais, com validade de 30 dias.
- A sessão temporária criada ao confirmar é encerrada em seguida e não é usada pela extensão.

## 8. Problemas comuns

| Sintoma | O que fazer |
| --- | --- |
| Popup mostra "Login ainda não configurado" | Preencha `config/supabase.json` e rode `python scripts/build.py` de novo. |
| "Confirme seu e-mail antes de entrar." | Abra o link enviado por e-mail e conclua a confirmação na página. |
| E-mail de confirmação ou de recuperação não chega | Confira o spam; o envio padrão tem limite e só entrega para membros da equipe. Para outros destinatários, configure um SMTP próprio. |
| O link do e-mail abre a página padrão do Supabase | Coloque a URL de `confirmacao.html` na **Site URL** ou use o modelo com `token_hash`. |
| A página diz "Link de confirmação não encontrado" | A página foi aberta sem o link do e-mail. Abra pelo botão da mensagem ou peça um novo link. |
| "Link inválido ou expirado" com um link recém-recebido | O link já foi usado, expirou ou foi copiado pela metade. Peça um novo link no formulário. |
| "Não foi possível pedir um novo link agora" | Falha de rede, limite de envios ou SMTP. Tente de novo em alguns minutos. |
| O editor do modelo de e-mail está bloqueado | Projeto gratuito criado a partir de 03/06/2026 sem SMTP próprio. Use o modelo padrão com a Site URL correta ou configure um SMTP. |
| "A exclusão de conta ainda não foi ativada neste servidor" | Rode o `schema.sql` atualizado no **SQL Editor** do Supabase. |
