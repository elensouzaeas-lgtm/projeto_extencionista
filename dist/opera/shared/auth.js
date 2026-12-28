/*
 * Integra — autenticação via Supabase (Auth / GoTrue).
 *
 * Cliente próprio, sem dependências externas: usa apenas fetch e as APIs
 * REST oficiais do Supabase Auth. Funciona igual em todos os navegadores
 * suportados e não precisa de bundler.
 *
 * - Sessão (tokens) em storage.local, separada das preferências (storage.sync).
 * - A chave anon é pública por definição; a segurança dos dados depende das
 *   políticas de Row Level Security (RLS) descritas em supabase/schema.sql.
 */
(function () {
  "use strict";

  const root = globalThis;
  const INTEGRA = (root.INTEGRA = root.INTEGRA || {});
  const compat = INTEGRA.compat;

  const CHAVE_SESSAO = "integraAuthSession";
  const MARGEM_EXPIRACAO_MS = 60 * 1000;

  const MENSAGENS = Object.freeze({
    nao_configurado:
      "O login ainda não foi configurado. Preencha config/supabase.json e gere a extensão novamente.",
    rede: "Não foi possível conectar ao servidor. Verifique sua internet e tente novamente.",
    invalid_credentials: "E-mail ou senha incorretos. Confira e tente novamente.",
    email_not_confirmed:
      "Confirme seu e-mail antes de entrar. Procure a mensagem na sua caixa de entrada.",
    user_already_exists: "Este e-mail já está cadastrado. Tente entrar.",
    email_exists: "Este e-mail já está cadastrado. Tente entrar.",
    weak_password: "A senha é muito fraca. Use pelo menos 6 caracteres.",
    over_request_rate_limit:
      "Muitas tentativas seguidas. Aguarde alguns minutos e tente novamente.",
    over_email_send_rate_limit:
      "Muitos e-mails foram enviados em pouco tempo. Aguarde um pouco (pode levar até uma hora) e tente novamente.",
    email_address_not_authorized:
      "Não foi possível enviar o e-mail para este endereço. Fale com quem cuida da Integra.",
    email_provider_disabled: "A criação de contas por e-mail está desativada no momento.",
    unexpected_failure:
      "O servidor de login teve um problema inesperado. Tente novamente em alguns minutos.",
    email_address_invalid: "Digite um e-mail válido.",
    validation_failed: "Confira o e-mail e a senha digitados.",
    signup_disabled: "A criação de contas está desativada no momento.",
    sessao_expirada: "Sua sessão expirou. Entre novamente.",
    exclusao_indisponivel:
      "A exclusão de conta ainda não foi ativada neste servidor. Fale com quem cuida da Integra.",
    exclusao_falhou: "Não foi possível excluir sua conta agora. Tente novamente em alguns minutos.",
    resposta_invalida: "O servidor de login respondeu de forma inesperada. Tente novamente.",
    generico: "Não foi possível concluir a operação. Tente novamente."
  });

  function criarErro(codigo, mensagem) {
    const err = new Error(mensagem || MENSAGENS[codigo] || MENSAGENS.generico);
    err.codigo = codigo;
    err.mensagem = mensagem || MENSAGENS[codigo] || MENSAGENS.generico;
    return err;
  }

  function mensagemErro(erro) {
    if (!erro) return MENSAGENS.generico;
    if (erro.mensagem) return erro.mensagem;
    if (erro.codigo && MENSAGENS[erro.codigo]) return MENSAGENS[erro.codigo];
    return MENSAGENS.generico;
  }

  function config() {
    const bruto = root.INTEGRA_CONFIG || {};
    return {
      url: String(bruto.supabaseUrl || "").trim().replace(/\/+$/, ""),
      anonKey: String(bruto.supabaseAnonKey || "").trim(),
      recoveryRedirectUrl: String(bruto.recoveryRedirectUrl || "").trim()
    };
  }

  function configurado() {
    const c = config();
    if (!/^https?:\/\//i.test(c.url) || !c.anonKey) return false;
    if (/SEU-PROJETO|SUA_CHAVE/i.test(c.url) || /SUA_CHAVE/i.test(c.anonKey)) return false;
    return true;
  }

  /** Padrão de permissão de host (sem porta) para a URL do Supabase. */
  function origemPermissao() {
    try {
      const u = new URL(config().url);
      return u.protocol + "//" + u.hostname + "/*";
    } catch (_) {
      return "";
    }
  }

  function normalizarSessao(bruta) {
    if (!bruta || typeof bruta !== "object" || !bruta.access_token) return null;
    const usuario = (bruta.user && typeof bruta.user === "object" && bruta.user) || {};
    const expiracao = Number(bruta.expires_at);
    const expiraEm = Number.isFinite(expiracao) && expiracao > 0
      ? expiracao
      : Math.floor(Date.now() / 1000) + (Number(bruta.expires_in) || 3600);
    return {
      access_token: String(bruta.access_token),
      refresh_token: bruta.refresh_token ? String(bruta.refresh_token) : "",
      expires_at: expiraEm,
      user: {
        id: usuario.id ? String(usuario.id) : "",
        email: usuario.email ? String(usuario.email) : ""
      }
    };
  }

  async function getSession() {
    try {
      const dados = await compat.storageGet("local", { [CHAVE_SESSAO]: null });
      return normalizarSessao(dados ? dados[CHAVE_SESSAO] : null);
    } catch (_) {
      return null;
    }
  }

  async function saveSession(sessao) {
    const normalizada = normalizarSessao(sessao);
    if (!normalizada) {
      await compat.storageRemove("local", CHAVE_SESSAO);
      return null;
    }
    await compat.storageSet("local", { [CHAVE_SESSAO]: normalizada });
    return normalizada;
  }

  async function clearSession() {
    try {
      await compat.storageRemove("local", CHAVE_SESSAO);
    } catch (_) {
      /* ignore */
    }
  }

  /**
   * Considera a sessão ativa se o token ainda vale ou se há um refresh token
   * (que o popup renova ao abrir). Sem token válido nem refresh, está inativa.
   */
  function isSessionActive(sessao) {
    if (!sessao || !sessao.access_token) return false;
    const expiraEmMs = (Number(sessao.expires_at) || 0) * 1000;
    if (expiraEmMs > Date.now() + 5000) return true;
    return Boolean(sessao.refresh_token);
  }

  async function isAuthenticated() {
    const sessao = await getSession();
    return isSessionActive(sessao);
  }

  function codigoDoErro(dados, statusHttp) {
    if (dados && typeof dados === "object") {
      const codigo = String(dados.error_code || "").trim().toLowerCase();
      if (codigo && MENSAGENS[codigo]) return codigo;
      const texto = String(dados.msg || dados.error_description || dados.error || dados.message || "");
      if (/email rate limit|too many emails|over_email_send_rate_limit/i.test(texto)) {
        return "over_email_send_rate_limit";
      }
      if (/email address not authorized|email_address_not_authorized/i.test(texto)) {
        return "email_address_not_authorized";
      }
      if (/invalid login credentials/i.test(texto)) return "invalid_credentials";
      if (/email not confirmed/i.test(texto)) return "email_not_confirmed";
      if (/already (registered|exists)/i.test(texto)) return "user_already_exists";
      if (/weak password|password should be at least/i.test(texto)) return "weak_password";
      if (/rate limit|too many/i.test(texto)) return "over_request_rate_limit";
      if (/email address.*invalid|invalid email/i.test(texto)) return "email_address_invalid";
      if (/signups? (not allowed|disabled)/i.test(texto)) return "signup_disabled";
      if (/refresh token|expired|invalid_grant/i.test(texto)) return "sessao_expirada";
      if (/validation/i.test(texto)) return "validation_failed";
      if (codigo) return codigo;
    }
    if (statusHttp === 429) return "over_request_rate_limit";
    if (statusHttp >= 500) return "unexpected_failure";
    if (statusHttp === 401 || statusHttp === 403) return "invalid_credentials";
    return "generico";
  }

  async function requisitar(caminho, opcoes) {
    const cfg = config();
    if (!configurado()) throw criarErro("nao_configurado");
    const opts = opcoes || {};
    const cabecalhos = { apikey: cfg.anonKey, Accept: "application/json" };
    if (opts.body !== undefined) cabecalhos["Content-Type"] = "application/json";
    if (opts.token) cabecalhos.Authorization = "Bearer " + opts.token;

    let resposta;
    let temporizador = null;
    const controlador = typeof AbortController === "function" ? new AbortController() : null;
    if (controlador) {
      temporizador = setTimeout(() => {
        try {
          controlador.abort();
        } catch (_) {
          /* ignore */
        }
      }, opts.timeout || 15000);
    }
    try {
      resposta = await fetch(cfg.url + caminho, {
        method: opts.method || "GET",
        headers: cabecalhos,
        body: opts.body !== undefined ? JSON.stringify(opts.body) : undefined,
        cache: "no-store",
        keepalive: Boolean(opts.keepalive),
        signal: controlador ? controlador.signal : undefined
      });
    } catch (_) {
      throw criarErro("rede");
    } finally {
      if (temporizador) clearTimeout(temporizador);
    }

    let dados = null;
    try {
      const texto = await resposta.text();
      if (texto) {
        try {
          dados = JSON.parse(texto);
        } catch (_) {
          dados = null;
        }
      }
    } catch (_) {
      dados = null;
    }

    if (!resposta.ok) {
      const codigo = codigoDoErro(dados, resposta.status);
      const err = criarErro(codigo);
      err.status = resposta.status;
      err.dados = dados;
      throw err;
    }
    return dados || {};
  }

  /** Verifica (e, se preciso, solicita) a permissão de acesso ao servidor. */
  async function ensureServerPermission() {
    const origem = origemPermissao();
    if (!origem) return true;
    try {
      if (await compat.permissionsContains([origem])) return true;
      return await compat.permissionsRequest([origem]);
    } catch (_) {
      return false;
    }
  }

  async function signUp(email, senha) {
    await ensureServerPermission();
    const dados = await requisitar("/auth/v1/signup", {
      method: "POST",
      body: { email: String(email || "").trim(), password: String(senha || "") }
    });
    const sessao = normalizarSessao(dados);
    if (sessao) await saveSession(sessao);
    // Sem sessão (confirmação de e-mail pendente), o Supabase devolve o
    // usuário diretamente na raiz; com sessão, devolve em `user`.
    const usuario = (dados && dados.user) || (dados && dados.id ? dados : null);
    // Com a confirmação de e-mail ativada, o Supabase responde 200 com um
    // usuário sem identidades quando o e-mail já está cadastrado e confirmado,
    // para não revelar quais endereços existem. Não mostramos "enviamos link".
    if (
      !sessao &&
      usuario &&
      !usuario.invited_at &&
      Array.isArray(usuario.identities) &&
      usuario.identities.length === 0
    ) {
      throw criarErro("user_already_exists");
    }
    return {
      sessao,
      precisaConfirmarEmail: !sessao,
      usuario
    };
  }

  async function signIn(email, senha) {
    await ensureServerPermission();
    const dados = await requisitar("/auth/v1/token?grant_type=password", {
      method: "POST",
      body: { email: String(email || "").trim(), password: String(senha || "") }
    });
    const sessao = normalizarSessao(dados);
    if (!sessao) throw criarErro("resposta_invalida");
    await saveSession(sessao);
    return sessao;
  }

  async function refreshSession(sessaoAtual) {
    if (!sessaoAtual || !sessaoAtual.refresh_token) throw criarErro("sessao_expirada");
    let dados;
    try {
      dados = await requisitar("/auth/v1/token?grant_type=refresh_token", {
        method: "POST",
        body: { refresh_token: sessaoAtual.refresh_token }
      });
    } catch (e) {
      if (e && e.codigo === "rede") throw e;
      throw criarErro("sessao_expirada");
    }
    const nova = normalizarSessao(dados);
    if (!nova) throw criarErro("sessao_expirada");
    await saveSession(nova);
    return nova;
  }

  /**
   * Renova a sessão quando o token está perto de expirar.
   * - Falha de rede: mantém a sessão local (uso offline dos recursos).
   * - Token de renovação inválido/revogado: encerra a sessão.
   */
  async function ensureFreshSession() {
    const sessao = await getSession();
    if (!sessao) return null;
    const expiraEmMs = (Number(sessao.expires_at) || 0) * 1000;
    if (expiraEmMs > Date.now() + MARGEM_EXPIRACAO_MS) return sessao;
    if (!sessao.refresh_token) {
      await clearSession();
      return null;
    }
    try {
      return await refreshSession(sessao);
    } catch (e) {
      if (e && e.codigo === "rede") return sessao;
      await clearSession();
      return null;
    }
  }

  async function signOut() {
    const sessao = await getSession();
    // Apaga a sessão local primeiro: os recursos são desligados na hora,
    // mesmo sem internet. O aviso ao servidor é feito em segundo plano.
    await clearSession();
    if (sessao && sessao.access_token && configurado()) {
      try {
        requisitar("/auth/v1/logout", {
          method: "POST",
          token: sessao.access_token,
          keepalive: true,
          timeout: 4000
        }).catch(() => {});
      } catch (_) {
        /* ignore */
      }
    }
  }

  async function recoverPassword(email) {
    await ensureServerPermission();
    const cfg = config();
    const corpo = { email: String(email || "").trim() };
    if (cfg.recoveryRedirectUrl) corpo.redirect_to = cfg.recoveryRedirectUrl;
    await requisitar("/auth/v1/recover", { method: "POST", body: corpo });
    return true;
  }

  /**
   * Exclui a própria conta no Supabase pela função SQL public.delete_own_account()
   * (veja supabase/schema.sql). A função roda com security definer e só apaga o
   * usuário dono do token enviado; por isso a chave pública basta e a chave
   * service_role nunca é usada aqui.
   *
   * Em caso de sucesso a sessão local é apagada na hora. Se a função ainda não
   * tiver sido criada no projeto, devolve o erro "exclusao_indisponivel" e
   * mantém a sessão para a pessoa tentar de novo depois.
   */
  async function deleteAccount() {
    await ensureServerPermission();
    const sessao = await ensureFreshSession();
    if (!sessao || !isSessionActive(sessao) || !sessao.access_token) {
      await clearSession();
      throw criarErro("sessao_expirada");
    }
    try {
      await requisitar("/rest/v1/rpc/delete_own_account", {
        method: "POST",
        body: {},
        token: sessao.access_token,
        timeout: 20000
      });
    } catch (e) {
      if (e && e.codigo === "rede") throw e;
      const status = Number(e && e.status) || 0;
      const dados = (e && e.dados && typeof e.dados === "object" && e.dados) || {};
      const codigoPg = String(dados.code || dados.error_code || "");
      const texto = String(dados.msg || dados.message || dados.error_description || dados.error || "");
      const junto = codigoPg + " " + texto;
      if (
        status === 404 ||
        /PGRST202/i.test(codigoPg) ||
        /42501/.test(codigoPg) ||
        /could not find the function|schema cache|permission denied|function .*does not exist/i.test(junto)
      ) {
        throw criarErro("exclusao_indisponivel");
      }
      if (
        status === 401 ||
        status === 403 ||
        /^PGRST30\d$/i.test(codigoPg) ||
        /not_authenticated|jwt|token is expired|invalid claim/i.test(junto)
      ) {
        await clearSession();
        throw criarErro("sessao_expirada");
      }
      throw criarErro("exclusao_falhou");
    }
    await clearSession();
    return true;
  }

  /** Observa login/logout/sessão em qualquer parte da extensão. */
  function onAuthChanged(callback) {
    return compat.onStorageChanged((mudancas, area) => {
      if (area !== "local") return;
      if (!mudancas || !Object.prototype.hasOwnProperty.call(mudancas, CHAVE_SESSAO)) return;
      const novo = mudancas[CHAVE_SESSAO] ? mudancas[CHAVE_SESSAO].newValue : null;
      callback(normalizarSessao(novo));
    });
  }

  INTEGRA.auth = {
    CHAVE_SESSAO,
    MENSAGENS,
    config,
    configurado,
    origemPermissao,
    getSession,
    saveSession,
    clearSession,
    isSessionActive,
    isAuthenticated,
    ensureFreshSession,
    ensureServerPermission,
    signUp,
    signIn,
    signOut,
    recoverPassword,
    deleteAccount,
    onAuthChanged,
    mensagemErro,
    normalizarSessao
  };
})();
