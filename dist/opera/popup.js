/*
 * Integra — lógica do popup.
 *
 * Telas: carregando -> login (entrar / criar conta / recuperar senha) -> app.
 * O app só aparece com uma sessão Supabase ativa. Todas as configurações
 * ficam em storage.sync (settings.js) e são lidas pelos scripts de conteúdo;
 * o popup pede o estado da aba ativa por mensagens (INTEGRA_*).
 */
(function () {
  "use strict";

  const INTEGRA = globalThis.INTEGRA;
  if (!INTEGRA || !INTEGRA.compat || !INTEGRA.settings || !INTEGRA.auth) return;
  const compat = INTEGRA.compat;
  const settings = INTEGRA.settings;
  const auth = INTEGRA.auth;

  const TEMPO_RESPOSTA = 1800;

  const el = {};
  const estado = {
    tela: "carregando",
    config: Object.assign({}, settings.PADRAO),
    sessao: null,
    tabId: null,
    pagina: null, // { fala, leitorAberto } ou null quando a página não responde
    paginaIndisponivel: false,
    loginModo: "entrar",
    ocupado: false,
    restaurando: false,
    excluindo: false,
    ultimoCursorAtivo: null,
    leitorMensagem: null // { texto, tipo } para erros do modo de leitura
  };

  function $(id) {
    return document.getElementById(id);
  }

  function mapearElementos() {
    el.telaCarregando = $("tela-carregando");
    el.telaLogin = $("tela-login");
    el.telaApp = $("tela-app");

    // Login
    el.loginNaoConfigurado = $("login-nao-configurado");
    el.loginAbas = $("login-abas");
    el.abaEntrar = $("aba-entrar");
    el.abaCriar = $("aba-criar");
    el.formLogin = $("form-login");
    el.loginEmail = $("login-email");
    el.campoSenha = $("campo-senha");
    el.rotuloSenha = $("rotulo-senha");
    el.loginSenha = $("login-senha");
    el.mostrarSenha = $("mostrar-senha");
    el.dicaSenha = $("dica-senha");
    el.loginMensagem = $("login-mensagem");
    el.btnLogin = $("btn-login");
    el.loginEsqueci = $("login-esqueci");
    el.loginVoltar = $("login-voltar");

    // App
    el.usuarioEmail = $("usuario-email");
    el.sair = $("sair");
    el.avisoPagina = $("aviso-pagina");
    el.menos = $("menos");
    el.padrao = $("padrao");
    el.mais = $("mais");
    el.nivel = $("nivel");
    el.contraste = $("contraste");
    el.falar = $("falar");
    el.pararLeitura = $("parar-leitura");
    el.statusFala = $("status-fala");
    el.botoesVelocidade = Array.from(document.querySelectorAll(".btn-velocidade"));
    el.cursorToggle = $("cursor-toggle");
    el.opcoesCursor = Array.from(document.querySelectorAll(".opcao-cursor"));
    el.statusCursor = $("status-cursor");
    el.btnLeitor = $("btn-leitor");
    el.statusLeitor = $("status-leitor");
    el.restaurar = $("restaurar");
    el.confirmarRestauracao = $("confirmar-restauracao");
    el.confirmarReset = $("confirmar-restaurar");
    el.cancelarReset = $("cancelar-restaurar");
    el.statusRestauracao = $("status-restauracao");
    el.excluirConta = $("excluir-conta");
    el.confirmarExclusao = $("confirmar-exclusao");
    el.exclusaoPalavra = $("exclusao-palavra");
    el.confirmarExclusaoBtn = $("confirmar-exclusao-btn");
    el.cancelarExclusao = $("cancelar-exclusao");
    el.statusExclusao = $("status-exclusao");
  }

  // ---------------------------------------------------------------------
  // Utilidades de tela
  // ---------------------------------------------------------------------

  function mostrarTela(nome) {
    estado.tela = nome;
    el.telaCarregando.hidden = nome !== "carregando";
    el.telaLogin.hidden = nome !== "login";
    el.telaApp.hidden = nome !== "app";
    try {
      document.body.scrollTop = 0;
      document.documentElement.scrollTop = 0;
    } catch (_) {
      /* ignore */
    }
  }

  function comLimite(promessa, ms) {
    return new Promise((resolve, reject) => {
      const timer = setTimeout(() => reject(new Error("tempo esgotado")), ms);
      Promise.resolve(promessa).then(
        (valor) => {
          clearTimeout(timer);
          resolve(valor);
        },
        (erro) => {
          clearTimeout(timer);
          reject(erro);
        }
      );
    });
  }

  // ---------------------------------------------------------------------
  // Login
  // ---------------------------------------------------------------------

  function esconderMensagemLogin() {
    el.loginMensagem.hidden = true;
    el.loginMensagem.textContent = "";
    el.loginMensagem.className = "mensagem";
  }

  function mostrarMensagemLogin(texto, tipo) {
    el.loginMensagem.textContent = String(texto || "");
    el.loginMensagem.className = "mensagem " + (tipo === "erro" ? "erro" : "info");
    el.loginMensagem.hidden = false;
  }

  function atualizarCampoMostrarSenha() {
    const mostrar = el.loginSenha.type === "text" && !el.campoSenha.hidden;
    el.mostrarSenha.setAttribute("aria-pressed", String(mostrar));
    el.mostrarSenha.setAttribute("aria-label", mostrar ? "Ocultar senha" : "Mostrar senha");
    el.mostrarSenha.textContent = mostrar ? "Ocultar" : "Mostrar";
  }

  function rotuloBotaoLogin() {
    if (estado.loginModo === "criar") return "Criar conta";
    if (estado.loginModo === "recuperar") return "Enviar link de recuperação";
    return "Entrar";
  }

  function atualizarFormularioOcupado(texto) {
    const ocupado = Boolean(estado.ocupado);
    el.btnLogin.disabled = ocupado;
    el.abaEntrar.disabled = ocupado;
    el.abaCriar.disabled = ocupado;
    el.loginEmail.disabled = ocupado;
    el.loginSenha.disabled = ocupado || estado.loginModo === "recuperar";
    el.loginEsqueci.disabled = ocupado;
    el.loginVoltar.disabled = ocupado;
    el.mostrarSenha.disabled = ocupado;
    el.btnLogin.textContent = ocupado ? texto || "Aguarde…" : rotuloBotaoLogin();
  }

  function mostrarLogin(modo, mensagem) {
    estado.loginModo = modo === "criar" || modo === "recuperar" ? modo : "entrar";
    el.loginNaoConfigurado.hidden = true;
    el.formLogin.hidden = false;
    el.loginAbas.hidden = estado.loginModo === "recuperar";
    mostrarTela("login");

    const recuperar = estado.loginModo === "recuperar";
    const criar = estado.loginModo === "criar";
    el.abaEntrar.setAttribute("aria-pressed", String(estado.loginModo === "entrar"));
    el.abaCriar.setAttribute("aria-pressed", String(criar));

    el.campoSenha.hidden = recuperar;
    el.loginSenha.required = !recuperar;
    el.loginSenha.type = "password";
    el.loginSenha.disabled = recuperar;
    el.loginEmail.disabled = false;

    if (recuperar) {
      el.rotuloSenha.textContent = "Senha";
      el.dicaSenha.hidden = true;
      el.loginEsqueci.hidden = true;
      el.loginVoltar.hidden = false;
    } else if (criar) {
      el.rotuloSenha.textContent = "Crie uma senha";
      el.loginSenha.setAttribute("autocomplete", "new-password");
      el.loginSenha.placeholder = "Mínimo 6 caracteres";
      el.dicaSenha.hidden = false;
      el.loginEsqueci.hidden = true;
      el.loginVoltar.hidden = true;
    } else {
      el.rotuloSenha.textContent = "Senha";
      el.loginSenha.setAttribute("autocomplete", "current-password");
      el.loginSenha.placeholder = "Sua senha";
      el.dicaSenha.hidden = true;
      el.loginEsqueci.hidden = false;
      el.loginVoltar.hidden = true;
    }
    atualizarCampoMostrarSenha();

    if (mensagem && mensagem.texto) {
      mostrarMensagemLogin(mensagem.texto, mensagem.tipo || "info");
    } else {
      esconderMensagemLogin();
    }
    atualizarFormularioOcupado();
    try {
      el.loginEmail.focus();
    } catch (_) {
      /* ignore */
    }
  }

  function mostrarLoginNaoConfigurado() {
    mostrarTela("login");
    el.loginNaoConfigurado.hidden = false;
    el.loginAbas.hidden = true;
    el.formLogin.hidden = true;
    el.loginEsqueci.hidden = true;
    el.loginVoltar.hidden = true;
    esconderMensagemLogin();
  }

  function emailValido(email) {
    return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email);
  }

  async function executarLogin(email, senha) {
    estado.ocupado = true;
    atualizarFormularioOcupado(estado.loginModo === "criar" ? "Criando conta…" : "Entrando…");
    esconderMensagemLogin();
    try {
      if (estado.loginModo === "criar") {
        const resultado = await auth.signUp(email, senha);
        if (resultado && resultado.sessao) {
          await abrirApp(resultado.sessao);
        } else {
          el.loginSenha.value = "";
          mostrarLogin("entrar", {
            texto:
              "Conta criada! Enviamos um link de confirmação para " +
              email +
              ". Abra o link do e-mail e depois entre aqui.",
            tipo: "sucesso"
          });
          el.loginEmail.value = email;
        }
        return;
      }
      const sessao = await auth.signIn(email, senha);
      el.loginSenha.value = "";
      await abrirApp(sessao);
    } catch (e) {
      if (e && e.codigo === "nao_configurado") {
        mostrarLoginNaoConfigurado();
        return;
      }
      mostrarMensagemLogin(auth.mensagemErro(e), "erro");
    } finally {
      estado.ocupado = false;
      atualizarFormularioOcupado();
    }
  }

  async function enviarRecuperacao(email) {
    estado.ocupado = true;
    atualizarFormularioOcupado("Enviando…");
    esconderMensagemLogin();
    try {
      await auth.recoverPassword(email);
      mostrarLogin("entrar", {
        texto:
          "Se este e-mail estiver cadastrado, enviaremos um link para criar uma nova senha. Confira sua caixa de entrada e o spam.",
        tipo: "sucesso"
      });
      el.loginEmail.value = email;
    } catch (e) {
      if (e && e.codigo === "nao_configurado") {
        mostrarLoginNaoConfigurado();
        return;
      }
      mostrarMensagemLogin(auth.mensagemErro(e), "erro");
    } finally {
      estado.ocupado = false;
      atualizarFormularioOcupado();
    }
  }

  async function aoEnviarLogin(evento) {
    evento.preventDefault();
    if (estado.ocupado) return;
    const email = el.loginEmail.value.trim();
    const senha = el.loginSenha.value;
    if (!email) {
      mostrarMensagemLogin("Digite seu e-mail.", "erro");
      el.loginEmail.focus();
      return;
    }
    if (!emailValido(email)) {
      mostrarMensagemLogin("Digite um e-mail válido. Exemplo: maria@email.com", "erro");
      el.loginEmail.focus();
      return;
    }
    if (estado.loginModo === "recuperar") {
      await enviarRecuperacao(email);
      return;
    }
    if (!senha) {
      mostrarMensagemLogin("Digite sua senha.", "erro");
      el.loginSenha.focus();
      return;
    }
    if (estado.loginModo === "criar" && senha.length < 6) {
      mostrarMensagemLogin("A senha precisa ter pelo menos 6 caracteres.", "erro");
      el.loginSenha.focus();
      return;
    }
    await executarLogin(email, senha);
  }

  // ---------------------------------------------------------------------
  // Aplicativo
  // ---------------------------------------------------------------------

  function renderConfig() {
    const cfg = estado.config;
    const indice = settings.indiceEscala(cfg.escala);

    el.nivel.textContent = "Tamanho: " + settings.nomeEscala(cfg.escala);
    el.padrao.setAttribute("aria-pressed", String(indice === 0));
    el.menos.disabled = indice <= 0;
    el.mais.disabled = indice >= settings.ESCALAS.length - 1;

    el.contraste.setAttribute("aria-pressed", String(Boolean(cfg.contraste)));
    el.contraste.textContent = cfg.contraste ? "Alto contraste ativado" : "Ativar alto contraste";

    el.botoesVelocidade.forEach((botao) => {
      const ativo = Number(botao.getAttribute("data-velocidade")) === cfg.vozVelocidade;
      botao.setAttribute("aria-pressed", String(ativo));
    });

    const ligado = cfg.cursorEstilo !== "desligado";
    el.cursorToggle.setAttribute("aria-pressed", String(ligado));
    el.cursorToggle.textContent = "Cursor personalizado: " + (ligado ? "ligado" : "desligado");
    el.opcoesCursor.forEach((botao) => {
      const ativo = botao.getAttribute("data-estilo") === cfg.cursorEstilo;
      botao.setAttribute("aria-pressed", String(ativo));
    });
    if (ligado) {
      const info = settings.CURSORES[cfg.cursorEstilo];
      el.statusCursor.textContent =
        "Cursor personalizado ligado: " + (info ? info.rotulo.toLowerCase() : cfg.cursorEstilo) + ".";
      el.statusCursor.className = "status ok";
    } else {
      el.statusCursor.textContent = "Cursor personalizado desligado.";
      el.statusCursor.className = "status";
    }
  }

  function renderPagina() {
    const fala = estado.pagina ? estado.pagina.fala : null;
    const leitorAberto = Boolean(estado.pagina && estado.pagina.leitorAberto);
    const status = el.statusFala;
    status.className = "status";

    el.btnLeitor.disabled = !estado.pagina;
    el.btnLeitor.setAttribute("aria-pressed", String(leitorAberto));
    el.btnLeitor.textContent = leitorAberto ? "Sair do modo de leitura" : "Modo de leitura";

    if (!estado.pagina) {
      el.falar.disabled = true;
      el.falar.textContent = "Iniciar leitura em voz alta";
      el.pararLeitura.hidden = true;
      el.pararLeitura.disabled = true;
      status.textContent = "";
      el.statusLeitor.textContent = "";
      el.statusLeitor.className = "status";
      return;
    }

    const situacao = fala ? fala.status : "parado";
    const suportado = !fala || fala.suportado !== false;

    if (!suportado) {
      el.falar.disabled = true;
      el.falar.textContent = "Leitura em voz alta indisponível";
      el.pararLeitura.hidden = situacao === "parado";
      el.pararLeitura.disabled = situacao === "parado";
      status.textContent = "A leitura em voz alta não está disponível neste navegador.";
      status.className = "status erro";
    } else {
      el.falar.disabled = false;
      if (situacao === "lendo") el.falar.textContent = "Pausar leitura";
      else if (situacao === "pausado") el.falar.textContent = "Continuar leitura";
      else el.falar.textContent = "Iniciar leitura em voz alta";
      el.pararLeitura.hidden = situacao === "parado";
      el.pararLeitura.disabled = situacao === "parado";

      if (situacao === "lendo") {
        const total = Number(fala && fala.total) || 0;
        const atual = Math.min((Number(fala && fala.indice) || 0) + 1, total || 1);
        status.textContent =
          total > 0 ? "Lendo em voz alta: trecho " + atual + " de " + total + "." : "Lendo em voz alta.";
        status.className = "status ok";
      } else if (situacao === "pausado") {
        const total = Number(fala && fala.total) || 0;
        const atual = Math.min((Number(fala && fala.indice) || 0) + 1, total || 1);
        status.textContent =
          total > 0
            ? "Leitura pausada no trecho " + atual + " de " + total + ". Toque em Continuar leitura."
            : "Leitura pausada. Toque em Continuar leitura.";
      } else if (fala && fala.motivoErro) {
        status.textContent = fala.mensagemErro || "Não foi possível ler esta página.";
        status.className = "status erro";
      } else {
        status.textContent = "Leitura parada.";
      }
    }

    if (leitorAberto) {
      el.statusLeitor.textContent =
        "Modo de leitura aberto. Use os botões A− e A+ na barra do topo para mudar o tamanho do texto.";
      el.statusLeitor.className = "status ok";
    } else if (estado.leitorMensagem && estado.leitorMensagem.texto) {
      el.statusLeitor.textContent = estado.leitorMensagem.texto;
      el.statusLeitor.className = "status " + (estado.leitorMensagem.tipo === "erro" ? "erro" : "ok");
    } else {
      el.statusLeitor.textContent = "";
      el.statusLeitor.className = "status";
    }
  }

  function aplicarEstadoPagina(novo) {
    if (!novo || typeof novo !== "object") return;
    const anterior = estado.pagina || { fala: null, leitorAberto: false };
    estado.pagina = {
      fala: novo.fala !== undefined ? novo.fala : anterior.fala,
      leitorAberto:
        novo.leitorAberto !== undefined ? Boolean(novo.leitorAberto) : anterior.leitorAberto
    };
    if (estado.pagina.leitorAberto) estado.leitorMensagem = null;
    renderPagina();
  }

  async function falarComPagina(mensagem) {
    if (estado.tabId === null) return null;
    try {
      const resposta = await comLimite(compat.tabsSendMessage(estado.tabId, mensagem), TEMPO_RESPOSTA);
      return resposta && typeof resposta === "object" ? resposta : null;
    } catch (_) {
      return null;
    }
  }

  async function consultarPagina() {
    if (estado.tabId === null) return false;
    const resposta = await falarComPagina({ type: "INTEGRA_GET_PAGE_STATE" });
    if (resposta && resposta.ok) {
      estado.pagina = {
        fala: resposta.fala || null,
        leitorAberto: Boolean(resposta.leitorAberto)
      };
      estado.paginaIndisponivel = false;
      el.avisoPagina.hidden = true;
      return true;
    }
    return false;
  }

  function marcarPaginaIndisponivel() {
    estado.pagina = null;
    estado.paginaIndisponivel = true;
    el.avisoPagina.textContent =
      "Esta página não permite a extensão. Abra um site comum (que comece com http ou https) para usar leitura em voz alta, modo de leitura, cursor e tamanho da página.";
    el.avisoPagina.hidden = false;
    renderPagina();
  }

  async function salvarConfig(parcial) {
    try {
      const novas = await settings.saveSettings(parcial);
      estado.config = Object.assign({}, settings.PADRAO, novas);
      renderConfig();
    } catch (_) {
      /* sem armazenamento disponível: mantém a interface estável */
    }
  }

  async function mudarEscala(passo) {
    const indice = settings.indiceEscala(estado.config.escala) + passo;
    if (indice < 0 || indice >= settings.ESCALAS.length) return;
    await salvarConfig({ escala: settings.ESCALAS[indice] });
  }

  async function acaoFala() {
    if (!estado.pagina) return;
    const situacao = estado.pagina.fala ? estado.pagina.fala.status : "parado";
    let resposta;
    if (situacao === "lendo") {
      resposta = await falarComPagina({ type: "INTEGRA_SPEECH_PAUSE" });
    } else if (situacao === "pausado") {
      resposta = await falarComPagina({ type: "INTEGRA_SPEECH_RESUME" });
    } else {
      resposta = await falarComPagina({ type: "INTEGRA_SPEECH_START", velocidade: estado.config.vozVelocidade });
    }
    if (!resposta) {
      marcarPaginaIndisponivel();
      return;
    }
    if (resposta.estado) aplicarEstadoPagina({ fala: resposta.estado });
    if (resposta.ok === false) {
      el.statusFala.textContent = resposta.erro || "Não foi possível ler esta página.";
      el.statusFala.className = "status erro";
    }
  }

  async function acaoPararLeitura() {
    const resposta = await falarComPagina({ type: "INTEGRA_SPEECH_STOP" });
    if (!resposta) {
      marcarPaginaIndisponivel();
      return;
    }
    if (resposta.estado) aplicarEstadoPagina({ fala: resposta.estado });
    if (estado.pagina && estado.pagina.fala) {
      estado.pagina.fala.motivoErro = "";
    }
    renderPagina();
  }

  async function acaoLeitor() {
    const resposta = await falarComPagina({ type: "INTEGRA_TOGGLE_READER" });
    if (!resposta) {
      marcarPaginaIndisponivel();
      return;
    }
    if (resposta.ok) {
      estado.leitorMensagem = null;
      const aberto = Boolean(resposta.ativo);
      const falaAtual = estado.pagina && estado.pagina.fala ? estado.pagina.fala : null;
      const falaNova =
        aberto && falaAtual
          ? Object.assign({}, falaAtual, { status: "parado", indice: -1, total: 0, motivoErro: "", mensagemErro: "" })
          : falaAtual;
      aplicarEstadoPagina({ leitorAberto: aberto, fala: falaNova });
    } else {
      estado.leitorMensagem = {
        texto: resposta.erro || "Não foi possível abrir o modo de leitura nesta página.",
        tipo: "erro"
      };
      renderPagina();
    }
  }

  function abrirConfirmacao() {
    el.statusRestauracao.textContent = "";
    el.statusRestauracao.className = "status";
    el.confirmarRestauracao.hidden = false;
    try {
      el.cancelarReset.focus();
    } catch (_) {
      /* ignore */
    }
  }

  function fecharConfirmacao(devolverFoco) {
    el.confirmarRestauracao.hidden = true;
    if (devolverFoco) {
      try {
        el.restaurar.focus();
      } catch (_) {
        /* ignore */
      }
    }
  }

  async function executarRestauracao() {
    if (estado.restaurando) return;
    estado.restaurando = true;
    el.confirmarReset.disabled = true;
    el.cancelarReset.disabled = true;
    el.statusRestauracao.textContent = "";
    el.statusRestauracao.className = "status";
    try {
      await settings.resetSettings();
      estado.config = Object.assign({}, settings.PADRAO);
      estado.leitorMensagem = null;
      renderConfig();

      // Avisa o script de fundo, que repassa o reset a todas as abas.
      try {
        await comLimite(compat.sendMessage({ type: "INTEGRA_BROADCAST_RESET" }), 2500);
      } catch (_) {
        /* segue com o envio direto abaixo */
      }
      // Reforço direto na aba ativa (idempotente).
      await falarComPagina({ type: "INTEGRA_APPLY_RESET" });

      fecharConfirmacao(true);
      el.statusRestauracao.textContent = "Configurações restauradas. Todos os recursos foram desligados.";
      el.statusRestauracao.className = "status ok";

      const disponivel = await consultarPagina();
      if (!disponivel) marcarPaginaIndisponivel();
      else renderPagina();
    } catch (_) {
      el.statusRestauracao.textContent = "Não foi possível restaurar agora. Tente novamente.";
      el.statusRestauracao.className = "status erro";
    } finally {
      estado.restaurando = false;
      el.confirmarReset.disabled = false;
      el.cancelarReset.disabled = false;
    }
  }

  function exclusaoConfirmada() {
    return el.exclusaoPalavra.value.trim().toUpperCase() === "EXCLUIR";
  }

  function abrirConfirmacaoExclusao() {
    if (estado.excluindo) return;
    el.statusExclusao.textContent = "";
    el.statusExclusao.className = "status";
    el.exclusaoPalavra.value = "";
    el.exclusaoPalavra.disabled = false;
    el.confirmarExclusaoBtn.disabled = true;
    el.confirmarExclusaoBtn.textContent = "Sim, excluir";
    el.cancelarExclusao.disabled = false;
    el.confirmarExclusao.hidden = false;
    try {
      el.exclusaoPalavra.focus();
    } catch (_) {
      /* ignore */
    }
  }

  function fecharConfirmacaoExclusao(devolverFoco) {
    el.confirmarExclusao.hidden = true;
    el.exclusaoPalavra.value = "";
    el.exclusaoPalavra.disabled = false;
    el.confirmarExclusaoBtn.disabled = true;
    el.cancelarExclusao.disabled = false;
    if (devolverFoco) {
      try {
        el.excluirConta.focus();
      } catch (_) {
        /* ignore */
      }
    }
  }

  function limparEstadoApp() {
    estado.sessao = null;
    estado.pagina = null;
    estado.tabId = null;
    estado.paginaIndisponivel = false;
    estado.leitorMensagem = null;
    estado.restaurando = false;
    estado.excluindo = false;
    estado.ocupado = false;
    fecharConfirmacao(false);
    fecharConfirmacaoExclusao(false);
    el.excluirConta.disabled = false;
    el.sair.disabled = false;
  }

  function voltarParaLogin(mensagem, tipo) {
    limparEstadoApp();
    el.loginEmail.value = "";
    el.loginSenha.value = "";
    mostrarLogin("entrar", mensagem ? { texto: mensagem, tipo: tipo || "info" } : null);
  }

  async function executarExclusao() {
    if (estado.excluindo || !exclusaoConfirmada()) return;
    estado.excluindo = true;
    el.excluirConta.disabled = true;
    el.confirmarExclusaoBtn.disabled = true;
    el.cancelarExclusao.disabled = true;
    el.exclusaoPalavra.disabled = true;
    el.confirmarExclusaoBtn.textContent = "Excluindo…";
    el.statusExclusao.textContent = "";
    el.statusExclusao.className = "status";
    try {
      await auth.deleteAccount();
    } catch (e) {
      estado.excluindo = false;
      el.excluirConta.disabled = false;
      el.confirmarExclusaoBtn.disabled = !exclusaoConfirmada();
      el.confirmarExclusaoBtn.textContent = "Sim, excluir";
      el.cancelarExclusao.disabled = false;
      el.exclusaoPalavra.disabled = false;
      if (e && e.codigo === "sessao_expirada") {
        voltarParaLogin(auth.MENSAGENS.sessao_expirada, "erro");
        return;
      }
      el.statusExclusao.textContent = auth.mensagemErro(e);
      el.statusExclusao.className = "status erro";
      return;
    }
    voltarParaLogin("Sua conta foi excluída. Você pode criar outra conta quando quiser.", "info");
  }

  async function abrirApp(sessao) {
    estado.sessao = sessao;
    estado.pagina = null;
    estado.paginaIndisponivel = false;
    estado.leitorMensagem = null;
    estado.excluindo = false;
    try {
      estado.config = Object.assign({}, settings.PADRAO, await settings.getSettings());
    } catch (_) {
      estado.config = Object.assign({}, settings.PADRAO);
    }
    const email = (sessao && sessao.user && sessao.user.email) || "Conta";
    el.usuarioEmail.textContent = email;
    el.usuarioEmail.title = email;
    el.avisoPagina.hidden = true;
    el.statusRestauracao.textContent = "";
    el.statusRestauracao.className = "status";
    el.statusExclusao.textContent = "";
    el.statusExclusao.className = "status";
    el.excluirConta.disabled = false;
    el.sair.disabled = false;
    fecharConfirmacao(false);
    fecharConfirmacaoExclusao(false);
    renderConfig();
    mostrarTela("app");

    let abas = [];
    try {
      abas = await comLimite(compat.tabsQuery({ active: true, currentWindow: true }), 2000);
    } catch (_) {
      abas = [];
    }
    const aba = Array.isArray(abas) ? abas[0] : null;
    estado.tabId = aba && typeof aba.id === "number" ? aba.id : null;

    const disponivel = await consultarPagina();
    if (!disponivel) marcarPaginaIndisponivel();
    else renderPagina();
  }

  async function sair() {
    if (estado.ocupado) return;
    estado.ocupado = true;
    el.sair.disabled = true;
    try {
      await auth.signOut();
    } catch (_) {
      /* a sessão local já foi limpa em auth.signOut */
    }
    voltarParaLogin("Você saiu da sua conta.", "info");
  }

  // ---------------------------------------------------------------------
  // Eventos
  // ---------------------------------------------------------------------

  function ligarEventos() {
    // Login
    el.abaEntrar.addEventListener("click", () => {
      if (estado.loginModo !== "entrar") mostrarLogin("entrar");
    });
    el.abaCriar.addEventListener("click", () => {
      if (estado.loginModo !== "criar") mostrarLogin("criar");
    });
    el.mostrarSenha.addEventListener("click", () => {
      const mostrar = el.loginSenha.type === "password";
      el.loginSenha.type = mostrar ? "text" : "password";
      atualizarCampoMostrarSenha();
      try {
        el.loginSenha.focus();
      } catch (_) {
        /* ignore */
      }
    });
    el.loginEsqueci.addEventListener("click", () => {
      const email = el.loginEmail.value.trim();
      mostrarLogin("recuperar");
      if (email) el.loginEmail.value = email;
    });
    el.loginVoltar.addEventListener("click", () => mostrarLogin("entrar"));
    el.formLogin.addEventListener("submit", aoEnviarLogin);

    // App — conta
    el.sair.addEventListener("click", sair);

    // App — tamanho da página
    el.menos.addEventListener("click", () => mudarEscala(-1));
    el.mais.addEventListener("click", () => mudarEscala(1));
    el.padrao.addEventListener("click", () => salvarConfig({ escala: 1 }));

    // App — cores
    el.contraste.addEventListener("click", () => salvarConfig({ contraste: !estado.config.contraste }));

    // App — leitura em voz alta
    el.falar.addEventListener("click", acaoFala);
    el.pararLeitura.addEventListener("click", acaoPararLeitura);
    el.botoesVelocidade.forEach((botao) => {
      botao.addEventListener("click", () => {
        salvarConfig({ vozVelocidade: Number(botao.getAttribute("data-velocidade")) });
      });
    });

    // App — cursor
    el.cursorToggle.addEventListener("click", () => {
      const ligado = estado.config.cursorEstilo !== "desligado";
      if (ligado) {
        salvarConfig({ cursorEstilo: "desligado" });
      } else {
        const estilo = estado.ultimoCursorAtivo || "amarelo";
        estado.ultimoCursorAtivo = estilo;
        salvarConfig({ cursorEstilo: estilo });
      }
    });
    el.opcoesCursor.forEach((botao) => {
      botao.addEventListener("click", () => {
        const estilo = botao.getAttribute("data-estilo");
        estado.ultimoCursorAtivo = estilo;
        salvarConfig({ cursorEstilo: estilo });
      });
    });

    // App — modo de leitura
    el.btnLeitor.addEventListener("click", acaoLeitor);

    // App — restaurar
    el.restaurar.addEventListener("click", abrirConfirmacao);
    el.cancelarReset.addEventListener("click", () => {
      fecharConfirmacao(true);
    });
    el.confirmarReset.addEventListener("click", executarRestauracao);
    el.confirmarRestauracao.addEventListener("keydown", (evento) => {
      if (evento.key === "Escape") {
        evento.preventDefault();
        evento.stopPropagation();
        fecharConfirmacao(true);
      }
    });

    // App — excluir conta
    el.excluirConta.addEventListener("click", abrirConfirmacaoExclusao);
    el.cancelarExclusao.addEventListener("click", () => {
      if (!estado.excluindo) fecharConfirmacaoExclusao(true);
    });
    el.exclusaoPalavra.addEventListener("input", () => {
      if (!estado.excluindo) el.confirmarExclusaoBtn.disabled = !exclusaoConfirmada();
    });
    el.exclusaoPalavra.addEventListener("keydown", (evento) => {
      if (evento.key === "Enter") {
        evento.preventDefault();
        if (exclusaoConfirmada()) executarExclusao();
      }
    });
    el.confirmarExclusaoBtn.addEventListener("click", executarExclusao);
    el.confirmarExclusao.addEventListener("keydown", (evento) => {
      if (evento.key === "Escape" && !estado.excluindo) {
        evento.preventDefault();
        evento.stopPropagation();
        fecharConfirmacaoExclusao(true);
      }
    });

    // Mensagens vindas dos scripts de conteúdo (somente da aba ativa).
    compat.onMessage((mensagem, remetente) => {
      if (!mensagem || mensagem.type !== "INTEGRA_PAGE_STATE") return undefined;
      const abaId = remetente && remetente.tab && remetente.tab.id;
      if (estado.tela !== "app" || estado.tabId === null || abaId !== estado.tabId) return undefined;
      if (estado.pagina) {
        aplicarEstadoPagina(mensagem.estado);
      } else {
        // A página voltou a responder (ex.: navegou e o script recarregou).
        estado.paginaIndisponivel = false;
        el.avisoPagina.hidden = true;
        estado.pagina = { fala: null, leitorAberto: false };
        aplicarEstadoPagina(mensagem.estado);
      }
      return undefined;
    });

    // Preferências alteradas em qualquer lugar (inclusive pelo leitor na página).
    settings.onSettingsChanged((novas) => {
      estado.config = Object.assign({}, settings.PADRAO, novas);
      renderConfig();
    });

    // Sessão alterada em outra janela/aba ou expirada.
    auth.onAuthChanged((sessao) => {
      if (estado.tela !== "app") return;
      if (!auth.isSessionActive(sessao)) {
        limparEstadoApp();
        mostrarLogin("entrar", { texto: "Sua sessão terminou. Entre novamente.", tipo: "info" });
      }
    });
  }

  // ---------------------------------------------------------------------
  // Inicialização
  // ---------------------------------------------------------------------

  async function iniciar() {
    mapearElementos();
    if (!el.formLogin) return;
    ligarEventos();

    let configurado = false;
    try {
      configurado = auth.configurado();
    } catch (_) {
      configurado = false;
    }
    if (!configurado) {
      mostrarLoginNaoConfigurado();
      return;
    }

    let sessaoAnterior = null;
    try {
      sessaoAnterior = await auth.getSession();
      const sessao = await auth.ensureFreshSession();
      if (sessao && auth.isSessionActive(sessao)) {
        await abrirApp(sessao);
        return;
      }
    } catch (_) {
      /* cai para a tela de login */
    }
    if (sessaoAnterior) {
      mostrarLogin("entrar", { texto: auth.MENSAGENS.sessao_expirada, tipo: "erro" });
    } else {
      mostrarLogin("entrar");
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", iniciar, { once: true });
  } else {
    iniciar();
  }
})();
