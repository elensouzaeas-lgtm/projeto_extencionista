/*
 * Integra — efeitos globais na página.
 *
 * - Tamanho da página: mantém o mecanismo da versão 1.0.0 (zoom no <html>).
 * - Alto contraste: classe "integra-contraste" no <html> (content.css).
 * - Cursor personalizado: classes "integra-cursor-*" no <html> (content.css).
 *
 * O modo de leitura usa o próprio controle de tamanho de texto; enquanto ele
 * está aberto, o zoom da página é suspenso para não ampliar a sobreposição.
 */
(function () {
  "use strict";

  const root = globalThis;
  const INTEGRA = (root.INTEGRA = root.INTEGRA || {});
  const compat = INTEGRA.compat;

  const PARTES_CURSOR = Object.freeze(["seta", "mao", "texto"]);

  const CLASSES_CURSOR = Object.freeze({
    amarelo: "integra-cursor-amarelo",
    preto: "integra-cursor-preto",
    branco: "integra-cursor-branco"
  });

  const estado = {
    ativo: false,
    escala: 1,
    contraste: false,
    cursorEstilo: "desligado",
    leitorAtivo: false
  };

  function aplicarEscala() {
    const raiz = document.documentElement;
    if (!raiz) return;
    const escala = estado.ativo && !estado.leitorAtivo ? estado.escala : 1;
    raiz.style.zoom = escala === 1 ? "" : String(escala);
  }

  function aplicarContraste() {
    const raiz = document.documentElement;
    if (!raiz) return;
    raiz.classList.toggle("integra-contraste", Boolean(estado.ativo && estado.contraste));
  }

  /**
   * Endereço absoluto de uma imagem de cursor dentro da extensão.
   * O CSS injetado por content_scripts resolve url() relativo contra a página,
   * não contra a extensão; por isso o endereço vem de runtime.getURL() e é
   * passado às regras de content.css por variáveis CSS (--integra-cursor-*).
   */
  function urlCursor(estilo, parte) {
    try {
      const endereco = compat && typeof compat.getURL === "function"
        ? compat.getURL("assets/cursors/" + estilo + "-" + parte + ".png")
        : "";
      return endereco ? 'url("' + endereco + '")' : "";
    } catch (_) {
      return "";
    }
  }

  function limparVariaveisCursor(raiz) {
    PARTES_CURSOR.forEach((parte) => raiz.style.removeProperty("--integra-cursor-" + parte));
  }

  function aplicarCursor() {
    const raiz = document.documentElement;
    if (!raiz) return;
    Object.keys(CLASSES_CURSOR).forEach((nome) => raiz.classList.remove(CLASSES_CURSOR[nome]));
    const estilo = estado.ativo ? estado.cursorEstilo : "desligado";
    const classe = CLASSES_CURSOR[estilo];
    if (!classe) {
      limparVariaveisCursor(raiz);
      return;
    }
    PARTES_CURSOR.forEach((parte) => {
      const endereco = urlCursor(estilo, parte);
      if (endereco) raiz.style.setProperty("--integra-cursor-" + parte, endereco);
      else raiz.style.removeProperty("--integra-cursor-" + parte);
    });
    raiz.classList.add(classe);
  }

  function aplicarTudo(config) {
    if (config && typeof config === "object") {
      if (Object.prototype.hasOwnProperty.call(config, "escala")) estado.escala = config.escala;
      if (Object.prototype.hasOwnProperty.call(config, "contraste")) estado.contraste = Boolean(config.contraste);
      if (Object.prototype.hasOwnProperty.call(config, "cursorEstilo")) estado.cursorEstilo = config.cursorEstilo;
    }
    aplicarEscala();
    aplicarContraste();
    aplicarCursor();
  }

  function setAtivo(valor) {
    estado.ativo = Boolean(valor);
  }

  function setLeitorAtivo(valor) {
    estado.leitorAtivo = Boolean(valor);
    aplicarEscala();
  }

  /** Remove todos os efeitos visuais (usado ao sair da conta). */
  function desativarTudo() {
    estado.ativo = false;
    aplicarContraste();
    aplicarCursor();
    const raiz = document.documentElement;
    if (raiz) raiz.style.zoom = "";
  }

  INTEGRA.effects = {
    CLASSES_CURSOR,
    aplicarTudo,
    desativarTudo,
    setAtivo,
    setLeitorAtivo,
    aplicarEscala,
    getEstado() {
      return Object.assign({}, estado);
    }
  };
})();
