/*
 * Integra — utilitários dos scripts de conteúdo.
 * Sem dependências; tudo fica no namespace INTEGRA.util.
 */
(function () {
  "use strict";

  const root = globalThis;
  const INTEGRA = (root.INTEGRA = root.INTEGRA || {});

  let avisoEl = null;
  let avisoTimer = null;

  function textoLimpo(valor) {
    return String(valor == null ? "" : valor)
      .replace(/\u00a0/g, " ")
      .replace(/\s+/g, " ")
      .trim();
  }

  function limitar(valor, minimo, maximo) {
    return Math.min(maximo, Math.max(minimo, valor));
  }

  /**
   * Cria um elemento DOM com atributos e filhos.
   * attrs.text define textContent (nunca usa innerHTML com dados de páginas).
   */
  function criar(tag, attrs, filhos) {
    const el = document.createElement(tag);
    const atributos = attrs || {};
    Object.keys(atributos).forEach((nome) => {
      if (nome === "text") {
        el.textContent = String(atributos[nome]);
      } else if (nome === "className") {
        el.className = String(atributos[nome]);
      } else if (atributos[nome] !== null && atributos[nome] !== undefined && atributos[nome] !== false) {
        el.setAttribute(nome, atributos[nome] === true ? "" : String(atributos[nome]));
      }
    });
    (filhos || []).forEach((filho) => {
      if (filho == null) return;
      if (typeof filho === "string" || typeof filho === "number") {
        el.appendChild(document.createTextNode(String(filho)));
      } else {
        el.appendChild(filho);
      }
    });
    return el;
  }

  function estaVisivel(el) {
    if (!el || !el.isConnected) return false;
    if (el.closest && el.closest("[hidden], [aria-hidden='true']")) return false;
    let estilo;
    try {
      estilo = getComputedStyle(el);
    } catch (_) {
      return false;
    }
    if (!estilo) return false;
    if (estilo.display === "none" || estilo.visibility === "hidden" || estilo.visibility === "collapse") {
      return false;
    }
    if (Number(estilo.opacity) === 0) return false;
    if (typeof el.getClientRects === "function" && el.getClientRects().length === 0) return false;
    return true;
  }

  function debounce(fn, espera) {
    let timer = null;
    return function debounced(...args) {
      if (timer) clearTimeout(timer);
      timer = setTimeout(() => {
        timer = null;
        fn.apply(this, args);
      }, espera);
    };
  }

  function removerAviso() {
    if (avisoTimer) {
      clearTimeout(avisoTimer);
      avisoTimer = null;
    }
    if (avisoEl && avisoEl.parentNode) {
      avisoEl.parentNode.removeChild(avisoEl);
    }
    avisoEl = null;
  }

  /**
   * Aviso na própria página (fora do <body>, para continuar visível mesmo
   * com o modo de leitura aberto ou com o body inerte).
   */
  function mostrarAviso(mensagem, opcoes) {
    const opts = Object.assign({ tipo: "erro", duracao: 6000 }, opcoes || {});
    const raiz = document.documentElement;
    if (!raiz) return;
    removerAviso();
    const el = criar("div", {
      id: "integra-aviso",
      className: "integra-aviso integra-aviso-" + (opts.tipo === "info" ? "info" : "erro"),
      role: opts.tipo === "info" ? "status" : "alert",
      "aria-live": opts.tipo === "info" ? "polite" : "assertive",
      "aria-atomic": "true",
      text: String(mensagem || "")
    });
    raiz.appendChild(el);
    avisoEl = el;
    const duracao = Number(opts.duracao);
    if (Number.isFinite(duracao) && duracao > 0) {
      avisoTimer = setTimeout(() => {
        if (avisoEl === el) removerAviso();
      }, duracao);
    }
  }

  function elementoContemOutroBloco(el, seletorBlocos) {
    const blocos = el.querySelectorAll(seletorBlocos);
    for (const bloco of blocos) {
      if (bloco === el) continue;
      if (textoLimpo(bloco.textContent).length >= 20) return true;
    }
    return false;
  }

  INTEGRA.util = {
    textoLimpo,
    limitar,
    criar,
    estaVisivel,
    debounce,
    mostrarAviso,
    removerAviso,
    elementoContemOutroBloco
  };
})();
