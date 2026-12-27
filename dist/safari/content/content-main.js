/*
 * Integra — controlador do script de conteúdo.
 *
 * - Lê as preferências (storage.sync) e a sessão (storage.local).
 * - Só aplica recursos de acessibilidade quando há login ativo.
 * - Conversa com o popup por mensagens (runtime / tabs.sendMessage).
 * - Para tudo ao fazer logout, ao restaurar configurações e ao sair da página.
 */
(function () {
  "use strict";

  const root = globalThis;
  const INTEGRA = (root.INTEGRA = root.INTEGRA || {});

  if (root.__integraConteudoIniciado) return;
  root.__integraConteudoIniciado = true;

  if (!INTEGRA.compat || !INTEGRA.settings || !INTEGRA.auth || !INTEGRA.speech || !INTEGRA.reader || !INTEGRA.effects) {
    return;
  }

  const compat = INTEGRA.compat;
  const settings = INTEGRA.settings;
  const auth = INTEGRA.auth;

  let config = Object.assign({}, settings.PADRAO);
  let autenticado = false;
  let iniciado = false;
  let avisoSemLogin = "Entre na sua conta para usar este recurso.";

  function temRaiz() {
    return Boolean(document.documentElement);
  }

  function aplicarConfiguracoes() {
    if (!autenticado) return;
    INTEGRA.effects.setAtivo(true);
    INTEGRA.effects.aplicarTudo(config);
    INTEGRA.speech.configurar({ velocidade: config.vozVelocidade });
    INTEGRA.reader.aoMudarConfiguracoes(config);
  }

  function encerrarRecursosInterativos(notificar) {
    if (INTEGRA.speech.resumo().status !== "parado") {
      INTEGRA.speech.parar({ silencioso: !notificar });
    }
    if (INTEGRA.reader.estaAberto()) {
      INTEGRA.reader.fechar();
    }
  }

  function aplicarBloqueio() {
    // Sem login: remove alto contraste, cursor, zoom, fala e modo de leitura.
    INTEGRA.effects.desativarTudo();
    encerrarRecursosInterativos(false);
  }

  async function carregarTudo() {
    config = await settings.getSettings();
    autenticado = await auth.isAuthenticated();

    if (!temRaiz()) {
      await new Promise((resolve) => {
        document.addEventListener("DOMContentLoaded", resolve, { once: true });
      });
    }

    if (autenticado) aplicarConfiguracoes();
    else aplicarBloqueio();
  }

  function estadoPagina() {
    return {
      ok: true,
      autenticado,
      fala: INTEGRA.speech.resumo(),
      leitorAberto: INTEGRA.reader.estaAberto(),
      config: Object.assign({}, config)
    };
  }

  function iniciarFala(velocidade) {
    if (!autenticado) return { ok: false, motivo: "nao_autenticado", erro: avisoSemLogin };
    const valor = velocidade != null ? velocidade : config.vozVelocidade;
    return INTEGRA.speech.iniciar(valor);
  }

  function alternarLeitor() {
    if (!autenticado) return { ok: false, ativo: false, motivo: "nao_autenticado", erro: avisoSemLogin };
    if (INTEGRA.reader.estaAberto()) {
      return { ok: true, ativo: false, estado: INTEGRA.reader.fechar() };
    }
    return INTEGRA.reader.abrir(config);
  }

  function aplicarReset() {
    config = Object.assign({}, settings.PADRAO);
    encerrarRecursosInterativos(true);
    INTEGRA.speech.configurar({ velocidade: config.vozVelocidade });
    INTEGRA.reader.aoMudarConfiguracoes(config);
    if (autenticado) {
      INTEGRA.effects.setAtivo(true);
      INTEGRA.effects.aplicarTudo(config);
    } else {
      INTEGRA.effects.desativarTudo();
    }
    return { ok: true, estado: estadoPagina() };
  }

  /**
   * Relê a sessão antes de cada pedido do popup. Assim, mesmo que o evento
   * de storage.onChanged demore alguns milissegundos para chegar, o clique
   * logo após o login já funciona.
   */
  async function sincronizarAutenticacao() {
    let ativo = false;
    try {
      ativo = await auth.isAuthenticated();
    } catch (_) {
      ativo = false;
    }
    if (ativo !== autenticado) {
      autenticado = ativo;
      if (ativo) {
        try {
          config = await settings.getSettings();
        } catch (_) {
          /* mantém a configuração atual */
        }
        aplicarConfiguracoes();
      } else {
        aplicarBloqueio();
      }
    }
    return autenticado;
  }

  compat.onMessage(async (mensagem) => {
    if (!mensagem || typeof mensagem !== "object") return undefined;
    switch (mensagem.type) {
      case "INTEGRA_GET_PAGE_STATE":
        await sincronizarAutenticacao();
        return estadoPagina();
      case "INTEGRA_SPEECH_START":
        if (!(await sincronizarAutenticacao())) {
          return { ok: false, motivo: "nao_autenticado", erro: avisoSemLogin };
        }
        return iniciarFala(mensagem.velocidade);
      case "INTEGRA_SPEECH_PAUSE":
        if (!(await sincronizarAutenticacao())) {
          return { ok: false, motivo: "nao_autenticado", erro: avisoSemLogin };
        }
        return { ok: true, estado: INTEGRA.speech.pausar() };
      case "INTEGRA_SPEECH_RESUME":
        if (!(await sincronizarAutenticacao())) {
          return { ok: false, motivo: "nao_autenticado", erro: avisoSemLogin };
        }
        return { ok: true, estado: INTEGRA.speech.continuar() };
      case "INTEGRA_SPEECH_STOP":
        return { ok: true, estado: INTEGRA.speech.parar() };
      case "INTEGRA_TOGGLE_READER":
        if (!(await sincronizarAutenticacao())) {
          return { ok: false, ativo: false, motivo: "nao_autenticado", erro: avisoSemLogin };
        }
        return alternarLeitor();
      case "INTEGRA_READER_CLOSE":
        return { ok: true, ativo: false, estado: INTEGRA.reader.fechar() };
      case "INTEGRA_APPLY_RESET":
        await sincronizarAutenticacao();
        return aplicarReset();
      default:
        return undefined;
    }
  });

  settings.onSettingsChanged((novas) => {
    const velocidadeAnterior = config.vozVelocidade;
    config = novas;
    if (!autenticado) return;
    INTEGRA.effects.setAtivo(true);
    INTEGRA.effects.aplicarTudo(config);
    if (config.vozVelocidade !== velocidadeAnterior) {
      INTEGRA.speech.definirVelocidade(config.vozVelocidade);
    } else {
      INTEGRA.speech.configurar({ velocidade: config.vozVelocidade });
    }
    INTEGRA.reader.aoMudarConfiguracoes(config);
  });

  auth.onAuthChanged(async (sessao) => {
    const agoraAtivo = auth.isSessionActive(sessao);
    const antes = autenticado;
    autenticado = agoraAtivo;
    if (!agoraAtivo) {
      aplicarBloqueio();
    } else if (!antes) {
      config = await settings.getSettings();
      aplicarConfiguracoes();
    }
  });

  // Ao navegar para outra página, a extensão cancela a fala imediatamente.
  root.addEventListener(
    "pagehide",
    () => {
      try {
        INTEGRA.speech.parar({ silencioso: true });
      } catch (_) {
        /* ignore */
      }
    },
    true
  );
  root.addEventListener("beforeunload", () => {
    try {
      INTEGRA.speech.parar({ silencioso: true });
    } catch (_) {
      /* ignore */
    }
  });

  // Navegação no histórico (voltar/avançar em páginas de aplicativo):
  // encerra leitura e modo de leitura para não exibir conteúdo desatualizado.
  root.addEventListener("popstate", () => {
    if (INTEGRA.speech.resumo().status !== "parado") INTEGRA.speech.parar({ silencioso: true });
    if (INTEGRA.reader.estaAberto()) INTEGRA.reader.fechar();
  });

  if (iniciado) return;
  iniciado = true;
  carregarTudo().catch(() => {
    /* Nunca deixa a página quebrar por causa da extensão. */
  });
})();
