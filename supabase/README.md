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
em **Redirect URLs**. Se algum link de recuperação cair em `confirmacao.html`, essa página
encaminha os parâmetros para `recovery.html` sem confirmar nada. O Supabase exige a URL
completa nesses campos.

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
  sem link (links de recuperação de senha são encaminhados para `recovery.html`). Oferece o
  formulário **Receber um novo link**.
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
própria página, que usa somente a chave pública.

- **Formatos aceitos:** o redirecionamento padrão do Supabase (tokens no `#` da URL) e o link
  direto com `?token_hash=...&type=recovery`. A página valida o link no Supabase antes de
  mostrar o formulário e não confia apenas nos parâmetros do endereço.
- **Estados:** verificação, nova senha, "Senha alterada com sucesso!", link inválido ou
  expirado, link de recuperação não encontrado e erro de rede ou de servidor sem detalhes
  técnicos. O formulário tem campos de nova senha e confirmação, botão **Mostrar senhas** e
  validação local de senha curta ou diferente.
- **Novo link:** nos estados de link inválido e de erro, o formulário **Receber um novo link**
  pede o e-mail e solicita ao Supabase outro link de recuperação, com mensagem neutra. O
  endereço de retorno é a própria página de recuperação, por isso ela precisa estar em
  **Redirect URLs**.
- **Privacidade:** os tokens são apagados da barra de endereço antes das chamadas, não ficam
  guardados no navegador e a sessão temporária aberta pelo link é encerrada depois de salvar a
  nova senha.

Para usar a página padrão do Supabase, deixe `recoveryRedirectUrl` vazio em
`config/supabase.json` e gere a extensão de novo. Nesse caso, o link de recuperação também
precisa chegar a `recovery.html` (ou a `confirmacao.html`, que encaminha).

### Modelo de e-mail de recuperação (opcional)

O modelo padrão do Supabase funciona com a Site URL e as Redirect URLs configuradas acima. Se
quiser usar o link direto com `token_hash`, que funciona mesmo quando a pessoa abre o e-mail em
outro navegador, troque o link do botão em *Authentication → Email Templates → Reset password*
(no painel atual, *Authentication → Emails*) por:

```html
<a href="https://elensouzaeas-lgtm.github.io/projeto_extencionista/supabase/recovery.html?token_hash={{ .TokenHash }}&type=recovery">Redefinir senha</a>
```

Mantenha o restante do modelo como está. Se o editor de modelos estiver bloqueado no plano
gratuito, use o modelo padrão com a Site URL e as Redirect URLs corretas ou configure um SMTP
próprio.

## 5. Configuração da extensão

O arquivo `config/supabase.json` do repositório já está preenchido com a URL do projeto e a
chave pública. O build injeta esses valores na extensão:

```bash
python scripts/build.py
```

Sem configuração, o build ainda funciona, mas o popup mostra "Login ainda não configurado".
As variáveis `INTEGRA_SUPABASE_URL`, `INTEGRA_SUPABASE_ANON_KEY` e
`INTEGRA_RECOVERY_REDIRECT_URL` substituem os valores do arquivo quando definidas.

## 6. Testar o cadastro, a confirmação e a recuperação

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
8. Saia da conta, clique em **Esqueci minha senha**, informe o e-mail e abra o link recebido.
   A página de recuperação deve mostrar "Crie uma nova senha" com o e-mail da conta.
9. Digite a nova senha e a confirmação e clique em **Salvar nova senha**. Deve aparecer
   "Senha alterada com sucesso!". Entre na extensão com a nova senha.
10. Abra de novo o mesmo link de recuperação: deve aparecer "Link inválido ou expirado" com o
    formulário **Receber um novo link**.
11. Abra `recovery.html` sem link: deve aparecer "Link de recuperação não encontrado" e o mesmo
    formulário para pedir um novo link.

O envio padrão do Supabase entrega apenas para e-mails de membros da equipe do projeto e tem
limite de 2 e-mails por hora para o projeto inteiro. Para enviar a qualquer pessoa e evitar o
bloqueio por limite, configure um SMTP próprio em *Authentication → Emails → SMTP Settings*
(ou *Project Settings → Auth → SMTP Settings*). Se o e-mail não chegar, confira a caixa de
spam e as configurações de SMTP. Se o popup avisar que muitos e-mails foram enviados ou que
não foi possível enviar para o endereço, aguarde o limite ou configure o SMTP próprio.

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
- A sessão temporária criada ao confirmar o e-mail ou ao abrir o link de recuperação é encerrada
  em seguida e não é usada pela extensão.

## 8. Problemas comuns

| Sintoma | O que fazer |
| --- | --- |
| Popup mostra "Login ainda não configurado" | Preencha `config/supabase.json` e rode `python scripts/build.py` de novo. |
| "Confirme seu e-mail antes de entrar." | Abra o link enviado por e-mail e conclua a confirmação na página. |
| E-mail de confirmação ou de recuperação não chega | Confira o spam; o envio padrão tem limite e só entrega para membros da equipe. Para outros destinatários, configure um SMTP próprio. |
| Popup mostra "Muitos e-mails foram enviados em pouco tempo..." | O limite de envio do Supabase foi atingido (2 e-mails por hora no projeto inteiro). Aguarde cerca de uma hora ou configure um SMTP próprio. |
| Popup mostra "Não foi possível enviar o e-mail para este endereço..." | O envio padrão do Supabase só entrega para membros da equipe do projeto. Configure um SMTP próprio para enviar aos demais endereços. |
| Popup mostra "O servidor de login teve um problema inesperado..." | Tente de novo em alguns minutos. Se continuar, confira os logs em *Authentication → Logs* no Supabase. |
| Popup mostra "Este e-mail já está cadastrado. Tente entrar." | A conta já existe. Entre com a senha ou use **Esqueci minha senha** para criar outra. |
| O link do e-mail abre a página padrão do Supabase | Coloque a URL de `confirmacao.html` na **Site URL** ou use o modelo com `token_hash`. |
| O link de recuperação abre a confirmação ou diz "Link não encontrado" | Confira a **Site URL** e as **Redirect URLs**. Abra o botão do e-mail mais recente; se o link expirou, peça outro na própria página de recuperação. |
| A página diz "Link de confirmação não encontrado" | A página foi aberta sem o link do e-mail. Abra pelo botão da mensagem ou peça um novo link. |
| "Link inválido ou expirado" com um link recém-recebido | O link já foi usado, expirou, foi copiado pela metade ou veio de outro tipo de fluxo. Peça um novo link no formulário. |
| A nova senha é recusada | Use pelo menos 6 caracteres, letras e números, e uma senha diferente da anterior. Se o aviso continuar, peça um novo link. |
| "Não foi possível pedir um novo link agora" | Falha de rede, limite de envios ou SMTP. Tente de novo em alguns minutos. |
| O editor do modelo de e-mail está bloqueado | Projeto gratuito criado a partir de 03/06/2026 sem SMTP próprio. Use o modelo padrão com a Site URL correta ou configure um SMTP. |
| "A exclusão de conta ainda não foi ativada neste servidor" | Rode o `schema.sql` atualizado no **SQL Editor** do Supabase. |
