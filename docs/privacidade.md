# Privacidade e permissões

O Integra — Tecnologia que inclui. funciona sem coletar dados de navegação. As páginas
visitadas, o histórico, o texto lido e as preferências não são enviados ao Supabase nem a
nenhum outro servidor.

O gerenciador para Windows também não tem cadastro, telemetria nem atualização automática.
Ele apenas copia os arquivos da extensão para `%LOCALAPPDATA%\Integra`, cria os atalhos e
prepara perfis locais separados (Edge, e em teste Brave e Opera) para abrir esses navegadores
com a extensão. A página de boas-vindas é estática e fica no GitHub Pages; como qualquer
página acessada, o GitHub registra o endereço IP e os dados usuais de acesso do navegador. O
login continua sendo feito pela extensão, direto no Supabase.

## O que fica guardado

- Preferências (`escala`, `contraste`, `vozVelocidade`, `cursorEstilo` e `leitorTamanho`):
  ficam em `storage.sync` do navegador e, se a sincronização falhar, em `storage.local`. Não
  vão para o Supabase.
- Sessão (`integraAuthSession`): access token, refresh token, validade, id e e-mail do
  usuário ficam apenas em `storage.local`. Não é sincronizada entre computadores.
- Estado da leitura em voz alta e do modo de leitura: fica na memória da aba enquanto a página
  está aberta.

O conteúdo da página só é lido no computador, quando a pessoa pede para ouvir ou abrir o modo
de leitura. As únicas requisições da extensão vão para o domínio do Supabase configurado, em
`/auth/v1/...`.

## Permissões

- `storage`: guardar preferências e sessão.
- `host_permissions`: somente a origem do Supabase configurado
  (`https://nelyowcijjiiequezkdx.supabase.co/*`). Sem configuração, a lista fica vazia.
- Scripts de conteúdo em `<all_urls>`: necessários para aplicar os recursos em qualquer site
  comum. Eles não têm acesso a abas, histórico, favoritos, senhas ou área de transferência.
- A extensão não pede `tabs`, `activeTab`, `scripting`, `webRequest` nem `cookies`.
- `web_accessible_resources` expõe somente as nove imagens de cursor em `assets/cursors/*`,
  porque o CSS `cursor: url(...)` é resolvido no contexto da página.

## Segurança

- A chave usada é a publishable/anon, que é pública por definição. O acesso aos dados é
  controlado por Row Level Security em `supabase/schema.sql`: cada usuário autenticado vê
  apenas o próprio perfil em `public.profiles` e o papel `anon` não tem acesso à tabela.
- A chave `service_role` não aparece na extensão, no `config/supabase.json` nem no
  `recovery.html`.
- A extensão não guarda senhas. O e-mail e a senha são enviados por HTTPS diretamente ao
  endpoint de autenticação do Supabase.
- Ao sair da conta, a sessão local é apagada na hora e o Supabase é avisado em segundo plano.
  Ao remover a extensão, o navegador apaga os dados locais e sincronizados dela.
- A exclusão da conta pelo popup chama a função `public.delete_own_account()` no Supabase com
  o token da própria pessoa. Ela apaga a conta em `auth.users`; o perfil em `public.profiles`
  e as sessões daquele usuário somem junto. A extensão limpa a sessão local em seguida. As
  preferências de acessibilidade guardadas no navegador não são apagadas, porque não são
  dados da conta.
- A função de exclusão tem execução revogada de `public` e `anon` e liberada só para
  `authenticated`, usa `security definer` e `auth.uid()`, então cada pessoa autenticada só
  consegue apagar a própria conta. O `service_role` continua sem uso no projeto.
- Para apagar uma conta manualmente, use **Authentication → Users** no painel do Supabase. O
  perfil em `public.profiles` é removido junto.

## Declarações para as lojas

- Chrome Web Store e Edge Add-ons: a extensão usa apenas as permissões necessárias para os
  recursos descritos. Preferências e sessão ficam no navegador; a autenticação é feita no
  Supabase do projeto.
- Firefox 140+: o manifesto inclui
  `browser_specific_settings.gecko.data_collection_permissions.required` com
  `personallyIdentifyingInfo` e `authenticationInfo`, por causa do e-mail e dos tokens de
  login. Nenhuma outra categoria é coletada.
- Safari / App Store: a extensão não rastreia a pessoa entre sites, não usa identificadores
  publicitários e não compartilha dados com terceiros. A política de privacidade do app deve
  citar apenas o e-mail do cadastro e a hospedagem no Supabase.
