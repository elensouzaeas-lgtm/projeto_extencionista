# Privacidade e permissões

O Integra — Tecnologia que inclui. funciona sem coletar dados de navegação. As páginas
visitadas, o histórico, o texto lido e as preferências não são enviados ao Supabase nem a
nenhum outro servidor.

O gerenciador para Windows não tem cadastro, telemetria nem atualização automática. As páginas
de boas-vindas, de confirmação de e-mail e de nova senha são estáticas e ficam no GitHub Pages;
como em qualquer página acessada, o GitHub registra o endereço IP e os dados usuais de acesso
do navegador.

## O que fica guardado

- **Preferências de acessibilidade** (tamanho da página, contraste, cursor, velocidade da voz e
  tamanho do leitor): ficam no armazenamento do navegador e não vão para o Supabase.
- **Sessão da extensão**: os tokens de acesso ficam apenas no armazenamento local da extensão
  naquele navegador, nunca em servidores próprios nem sincronizados entre computadores.
- **Estado da leitura em voz alta e do modo de leitura**: fica na memória da aba enquanto a
  página está aberta.
- **Página de confirmação de e-mail**: não guarda tokens nem e-mail. Para lembrar que um link
  já foi usado naquele navegador, guarda um registro local com o hash do token, o id do
  usuário e a data, por até 30 dias, e uma marca de sessão. A sessão temporária criada ao
  confirmar é encerrada em seguida e não é usada pela extensão.
- **Página de nova senha**: os tokens são apagados da barra de endereço antes do envio e não
  ficam guardados no navegador. A sessão temporária aberta pelo link de recuperação é encerrada
  depois de salvar a nova senha.

## O que é enviado

- A extensão só lê o conteúdo da página no computador, quando a pessoa pede para ouvir ou
  abrir o modo de leitura. Ela não lê nem envia o conteúdo das páginas visitadas.
- As únicas conexões da extensão vão para o endereço do Supabase configurado, para login,
  cadastro, confirmação de e-mail, recuperação de senha e exclusão da conta.
- As páginas de confirmação e de nova senha só se comunicam com o Supabase. O e-mail digitado
  no formulário de novo link é enviado apenas para pedir o reenvio.
- Nenhuma dessas páginas usa cookies, rastreamento, fontes externas, imagens de terceiros ou
  bibliotecas: todo o CSS e o JavaScript estão no próprio arquivo.

## Permissões

- `storage`: guardar preferências e sessão.
- `host_permissions`: somente o endereço do Supabase configurado. Sem configuração, a lista
  fica vazia.
- Scripts de conteúdo em `<all_urls>`: necessários para aplicar os recursos em qualquer site
  comum. Eles não têm acesso a abas, histórico, favoritos, senhas ou área de transferência.
- A extensão não pede `tabs`, `activeTab`, `scripting`, `webRequest` nem `cookies`.
- `web_accessible_resources` expõe somente as imagens de cursor usadas pelo CSS nas páginas.

## Segurança

- A chave usada é a pública (publishable), que é pública por definição. Nenhuma chave secreta
  fica na extensão, no `config/supabase.json` ou nas páginas HTML.
- O acesso aos dados é controlado pelas permissões do banco: cada usuário autenticado só
  acessa o próprio perfil, e o papel público não tem acesso à tabela.
- A extensão não guarda senhas. O e-mail e a senha são enviados por HTTPS diretamente ao
  Supabase.
- Ao sair da conta, a sessão local é apagada na hora e o Supabase é avisado em segundo plano.
  Ao remover a extensão, o navegador apaga os dados locais dela.
- A exclusão de conta só apaga a conta de quem está logado; o perfil e as sessões daquele
  usuário são removidos junto. As preferências de acessibilidade continuam no navegador porque
  não são dados da conta.
- Para apagar uma conta manualmente, use **Authentication → Users** no painel do Supabase.

## Declarações para as lojas

- Chrome Web Store e Edge Add-ons: a extensão usa apenas as permissões necessárias para os
  recursos descritos. Preferências e sessão ficam no navegador; a autenticação é feita no
  Supabase do projeto.
- Firefox 140+: o manifesto declara coleta de `personallyIdentifyingInfo` e
  `authenticationInfo` por causa do e-mail e dos tokens de login. Nenhuma outra categoria é
  coletada.
- Safari / App Store: a extensão não rastreia a pessoa entre sites, não usa identificadores
  publicitários e não compartilha dados com terceiros. A política de privacidade do app deve
  citar apenas o e-mail do cadastro e a hospedagem no Supabase.
