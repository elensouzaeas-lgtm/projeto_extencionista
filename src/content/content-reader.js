/*
 * Integra — modo de leitura simplificada.
 *
 * O modo de leitura cria uma sobreposição (fora do <body>, para escapar do
 * CSS e dos scripts do site) com uma cópia sanitizada do conteúdo principal.
 * A página original não é alterada: ela apenas fica inerte e coberta enquanto
 * o modo está aberto, e volta ao normal ao sair.
 */
(function () {
  "use strict";

  const root = globalThis;
  const INTEGRA = (root.INTEGRA = root.INTEGRA || {});
  const util = INTEGRA.util;
  const compat = INTEGRA.compat;

  let aberto = false;
  let rootEl = null;
  let artigoEl = null;
  let conteudoEl = null;
  let tituloEl = null;
  let statusTamanhoEl = null;
  let btnDiminuir = null;
  let btnAumentar = null;
  let focoAnterior = null;
  let bodyInertAnterior = false;
  let bodyAriaHiddenAnterior = null;
  let tamanhoAtual = INTEGRA.settings.PADRAO.leitorTamanho;
  let listenerTeclado = null;

  function estaAberto() {
    return aberto;
  }

  function elementoConteudo() {
    return aberto ? conteudoEl : null;
  }

  /** Artigo inteiro do leitor (título + conteúdo), usado pela leitura em voz alta. */
  function elementoLeitura() {
    return aberto ? artigoEl : null;
  }

  function notificarEstado() {
    try {
      const envio = compat.sendMessage({
        type: "INTEGRA_PAGE_STATE",
        estado: {
          fala: INTEGRA.speech ? INTEGRA.speech.resumo() : null,
          leitorAberto: aberto
        }
      });
      if (envio && typeof envio.catch === "function") envio.catch(() => {});
    } catch (_) {
      /* popup fechado */
    }
  }

  function atualizarBotoesTamanho() {
    if (btnDiminuir) btnDiminuir.disabled = tamanhoAtual <= INTEGRA.settings.LEITOR.minimo;
    if (btnAumentar) btnAumentar.disabled = tamanhoAtual >= INTEGRA.settings.LEITOR.maximo;
  }

  function definirTamanho(valor, persistir) {
    const novo = INTEGRA.settings.normalizarTamanhoLeitor(valor);
    const anterior = tamanhoAtual;
    tamanhoAtual = novo;
    if (artigoEl) artigoEl.style.setProperty("--integra-reader-font", novo + "px");
    atualizarBotoesTamanho();
    if (statusTamanhoEl) {
      if (novo > anterior) statusTamanhoEl.textContent = "Texto aumentado. Tamanho " + novo + ".";
      else if (novo < anterior) statusTamanhoEl.textContent = "Texto diminuído. Tamanho " + novo + ".";
      else statusTamanhoEl.textContent = "Tamanho do texto: " + novo + ".";
    }
    if (persistir !== false) {
      INTEGRA.settings.saveSettings({ leitorTamanho: novo }).catch(() => {});
    }
    return novo;
  }

  function aoClicar(evento) {
    if (!rootEl) return;
    const alvo = evento.target && evento.target.closest ? evento.target.closest("[data-acao]") : null;
    if (!alvo || !rootEl.contains(alvo)) return;
    const acao = alvo.getAttribute("data-acao");
    if (acao === "diminuir") {
      definirTamanho(tamanhoAtual - INTEGRA.settings.LEITOR.passo);
    } else if (acao === "aumentar") {
      definirTamanho(tamanhoAtual + INTEGRA.settings.LEITOR.passo);
    } else if (acao === "sair") {
      fechar();
    }
  }

  function focaveisDoLeitor() {
    if (!rootEl) return [];
    return Array.from(
      rootEl.querySelectorAll("button:not([disabled]), a[href], [tabindex]:not([tabindex='-1'])")
    ).filter((el) => el.getClientRects().length > 0);
  }

  function aoTeclar(evento) {
    if (!aberto || !rootEl) return;
    if (evento.key === "Escape") {
      evento.preventDefault();
      evento.stopPropagation();
      fechar();
      return;
    }
    if (evento.key !== "Tab") return;
    const focaveis = focaveisDoLeitor();
    if (!focaveis.length) {
      evento.preventDefault();
      return;
    }
    const primeiro = focaveis[0];
    const ultimo = focaveis[focaveis.length - 1];
    const indiceAtual = focaveis.indexOf(document.activeElement);
    if (evento.shiftKey) {
      if (indiceAtual <= 0) {
        evento.preventDefault();
        ultimo.focus();
      }
    } else if (indiceAtual === -1 || indiceAtual === focaveis.length - 1) {
      evento.preventDefault();
      primeiro.focus();
    }
  }

  function abrir(config) {
    if (aberto) return { ok: true, ativo: true, estado: resumo() };
    if (!document.documentElement) {
      return { ok: false, ativo: false, erro: "A página ainda está carregando. Tente novamente." };
    }

    const analise = INTEGRA.extract.analisar(document);
    if (!analise.ok) {
      return {
        ok: false,
        ativo: false,
        motivo: analise.motivo || "sem_conteudo",
        erro: "Não foi possível identificar o conteúdo principal desta página."
      };
    }

    // Leitura em voz alta e modo de leitura não ficam ativos ao mesmo tempo
    // (a fala pode ser reiniciada depois, já lendo o texto organizado).
    if (INTEGRA.speech && INTEGRA.speech.resumo().status !== "parado") {
      INTEGRA.speech.parar({ silencioso: false });
    }

    focoAnterior = document.activeElement instanceof HTMLElement ? document.activeElement : null;

    const barra = util.criar("div", {
      className: "integra-reader-barra",
      role: "toolbar",
      "aria-label": "Controles do modo de leitura"
    });
    const marca = util.criar("span", { className: "integra-reader-marca", text: "Modo de leitura" });
    const controles = util.criar("div", { className: "integra-reader-controles" });

    btnDiminuir = util.criar("button", {
      type: "button",
      className: "integra-reader-btn",
      "data-acao": "diminuir",
      "aria-label": "Diminuir o tamanho do texto",
      title: "Diminuir o texto",
      text: "A−"
    });
    btnAumentar = util.criar("button", {
      type: "button",
      className: "integra-reader-btn",
      "data-acao": "aumentar",
      "aria-label": "Aumentar o tamanho do texto",
      title: "Aumentar o texto",
      text: "A+"
    });
    const btnSair = util.criar("button", {
      type: "button",
      className: "integra-reader-btn integra-reader-sair",
      "data-acao": "sair",
      "aria-label": "Sair do modo de leitura",
      text: "Sair da leitura"
    });
    statusTamanhoEl = util.criar("span", {
      className: "integra-sr-only",
      role: "status",
      "aria-live": "polite"
    });
    controles.appendChild(btnDiminuir);
    controles.appendChild(btnAumentar);
    controles.appendChild(btnSair);
    barra.appendChild(marca);
    barra.appendChild(controles);
    barra.appendChild(statusTamanhoEl);

    tituloEl = util.criar("h1", {
      id: "integra-reader-titulo",
      className: "integra-reader-titulo",
      tabindex: "-1",
      text: analise.titulo
    });
    // A linha de origem é só informativa: fica fora da leitura em voz alta.
    const fonte = util.criar("p", {
      className: "integra-reader-fonte",
      "aria-hidden": "true",
      text: analise.site ? "Conteúdo de " + analise.site : "Conteúdo principal da página"
    });
    conteudoEl = util.criar("div", { className: "integra-reader-conteudo" });
    while (analise.conteudo.firstChild) {
      conteudoEl.appendChild(analise.conteudo.firstChild);
    }

    artigoEl = util.criar("article", { className: "integra-reader-artigo" });
    artigoEl.appendChild(tituloEl);
    artigoEl.appendChild(fonte);
    artigoEl.appendChild(conteudoEl);

    const rolagem = util.criar("div", { className: "integra-reader-rolagem" });
    rolagem.appendChild(artigoEl);

    rootEl = util.criar("div", {
      id: "integra-reader-root",
      className: "integra-reader-root",
      role: "dialog",
      "aria-modal": "true",
      "aria-labelledby": "integra-reader-titulo"
    });
    rootEl.appendChild(barra);
    rootEl.appendChild(rolagem);
    rootEl.addEventListener("click", aoClicar);

    const configInicial = config || {};
    tamanhoAtual = INTEGRA.settings.normalizarTamanhoLeitor(
      configInicial.leitorTamanho != null ? configInicial.leitorTamanho : INTEGRA.settings.PADRAO.leitorTamanho
    );
    artigoEl.style.setProperty("--integra-reader-font", tamanhoAtual + "px");

    // Torna a página original inerte enquanto o leitor estiver aberto.
    const body = document.body;
    if (body) {
      bodyInertAnterior = Boolean(body.inert);
      try {
        body.inert = true;
      } catch (_) {
        /* usa o atributo abaixo */
      }
      if (!bodyInertAnterior) body.setAttribute("inert", "");
      bodyAriaHiddenAnterior = body.getAttribute("aria-hidden");
      body.setAttribute("aria-hidden", "true");
    }

    document.documentElement.appendChild(rootEl);
    document.documentElement.classList.add("integra-leitor-ativo");
    aberto = true;

    INTEGRA.effects.setLeitorAtivo(true);
    atualizarBotoesTamanho();
    if (statusTamanhoEl) statusTamanhoEl.textContent = "Tamanho do texto: " + tamanhoAtual + ".";

    listenerTeclado = aoTeclar;
    document.addEventListener("keydown", listenerTeclado, true);

    try {
      tituloEl.focus({ preventScroll: true });
    } catch (_) {
      try {
        tituloEl.focus();
      } catch (__) {
        /* ignore */
      }
    }
    notificarEstado();
    return { ok: true, ativo: true, estado: resumo() };
  }

  function fechar() {
    if (!aberto) return { ok: true, ativo: false, estado: resumo() };
    aberto = false;

    // Qualquer leitura em andamento estaria lendo o próprio leitor.
    if (INTEGRA.speech && INTEGRA.speech.resumo().status !== "parado") {
      INTEGRA.speech.parar({ silencioso: false });
    }

    if (listenerTeclado) {
      document.removeEventListener("keydown", listenerTeclado, true);
      listenerTeclado = null;
    }
    if (rootEl) {
      rootEl.removeEventListener("click", aoClicar);
      if (rootEl.parentNode) rootEl.parentNode.removeChild(rootEl);
    }
    rootEl = null;
    artigoEl = null;
    conteudoEl = null;
    tituloEl = null;
    statusTamanhoEl = null;
    btnDiminuir = null;
    btnAumentar = null;

    const raiz = document.documentElement;
    raiz.classList.remove("integra-leitor-ativo");

    const body = document.body;
    if (body) {
      try {
        body.inert = bodyInertAnterior;
      } catch (_) {
        /* ignore */
      }
      if (!bodyInertAnterior) body.removeAttribute("inert");
      if (bodyAriaHiddenAnterior === null) body.removeAttribute("aria-hidden");
      else body.setAttribute("aria-hidden", bodyAriaHiddenAnterior);
    }

    INTEGRA.effects.setLeitorAtivo(false);

    if (focoAnterior && document.contains(focoAnterior)) {
      try {
        focoAnterior.focus({ preventScroll: true });
      } catch (_) {
        /* ignore */
      }
    }
    focoAnterior = null;
    notificarEstado();
    return { ok: true, ativo: false, estado: resumo() };
  }

  function alternar(config) {
    if (aberto) return fechar();
    return abrir(config);
  }

  /** Acompanha mudanças de configuração (ex.: tamanho salvo em outra janela). */
  function aoMudarConfiguracoes(config) {
    if (!aberto || !config) return;
    if (Object.prototype.hasOwnProperty.call(config, "leitorTamanho")) {
      const desejado = INTEGRA.settings.normalizarTamanhoLeitor(config.leitorTamanho);
      if (desejado !== tamanhoAtual) {
        tamanhoAtual = desejado;
        if (artigoEl) artigoEl.style.setProperty("--integra-reader-font", tamanhoAtual + "px");
        atualizarBotoesTamanho();
      }
    }
  }

  function resumo() {
    return { aberto, tamanho: tamanhoAtual };
  }

  INTEGRA.reader = {
    estaAberto,
    elementoConteudo,
    elementoLeitura,
    abrir,
    fechar,
    alternar,
    definirTamanho,
    aoMudarConfiguracoes,
    resumo
  };
})();
