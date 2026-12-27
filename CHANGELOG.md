# Histórico de alterações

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
