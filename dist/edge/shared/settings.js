/*
 * Integra — gerenciamento central de configurações.
 *
 * As preferências continuam em storage.sync (como na versão 1.0.0), com as
 * mesmas chaves "escala" e "contraste" para manter compatibilidade com quem
 * já usava a extensão. A sessão de login fica em storage.local (auth.js).
 */
(function () {
  "use strict";

  const root = globalThis;
  const INTEGRA = (root.INTEGRA = root.INTEGRA || {});
  const compat = INTEGRA.compat;

  const ESCALAS = Object.freeze([1, 1.15, 1.3, 1.5, 1.75]);
  const NOMES_ESCALA = Object.freeze([
    "normal",
    "um pouco maior",
    "grande",
    "muito grande",
    "enorme"
  ]);

  const VELOCIDADES = Object.freeze([
    { valor: 0.75, rotulo: "Devagar" },
    { valor: 1, rotulo: "Normal" },
    { valor: 1.4, rotulo: "Rápido" }
  ]);

  const CURSORES = Object.freeze({
    desligado: { rotulo: "Desligado", descricao: "Cursor normal do site" },
    amarelo: { rotulo: "Amarelo ampliado", descricao: "Seta amarela grande com contorno preto" },
    preto: { rotulo: "Preto com contorno branco", descricao: "Seta preta com contorno branco" },
    branco: { rotulo: "Branco com contorno preto", descricao: "Seta branca com contorno preto" }
  });

  const LEITOR = Object.freeze({ minimo: 16, maximo: 36, passo: 2, padrao: 22 });

  const PADRAO = Object.freeze({
    escala: 1,
    contraste: false,
    vozVelocidade: 1,
    cursorEstilo: "desligado",
    leitorTamanho: LEITOR.padrao
  });

  const CHAVES = Object.freeze(Object.keys(PADRAO));

  function numero(valor) {
    const n = typeof valor === "number" ? valor : parseFloat(valor);
    return Number.isFinite(n) ? n : null;
  }

  function normalizarEscala(valor) {
    const n = numero(valor);
    if (n === null) return PADRAO.escala;
    let melhor = ESCALAS[0];
    let menorDistancia = Infinity;
    for (const nivel of ESCALAS) {
      const distancia = Math.abs(nivel - n);
      if (distancia < menorDistancia) {
        menorDistancia = distancia;
        melhor = nivel;
      }
    }
    return melhor;
  }

  function normalizarVelocidade(valor) {
    const n = numero(valor);
    if (n === null) return PADRAO.vozVelocidade;
    let melhor = VELOCIDADES[1].valor;
    let menorDistancia = Infinity;
    for (const opcao of VELOCIDADES) {
      const distancia = Math.abs(opcao.valor - n);
      if (distancia < menorDistancia) {
        menorDistancia = distancia;
        melhor = opcao.valor;
      }
    }
    return melhor;
  }

  function normalizarCursor(valor) {
    return Object.prototype.hasOwnProperty.call(CURSORES, valor) ? valor : PADRAO.cursorEstilo;
  }

  function normalizarTamanhoLeitor(valor) {
    const n = numero(valor);
    if (n === null) return PADRAO.leitorTamanho;
    const limitado = Math.min(LEITOR.maximo, Math.max(LEITOR.minimo, n));
    const arredondado = Math.round((limitado - LEITOR.minimo) / LEITOR.passo) * LEITOR.passo + LEITOR.minimo;
    return Math.min(LEITOR.maximo, Math.max(LEITOR.minimo, arredondado));
  }

  function normalizar(config) {
    const origem = config && typeof config === "object" ? config : {};
    return {
      escala: normalizarEscala(origem.escala),
      contraste: Boolean(origem.contraste),
      vozVelocidade: normalizarVelocidade(origem.vozVelocidade),
      cursorEstilo: normalizarCursor(origem.cursorEstilo),
      leitorTamanho: normalizarTamanhoLeitor(origem.leitorTamanho)
    };
  }

  async function getSettings() {
    let bruto = null;
    try {
      bruto = await compat.storageGet("sync", PADRAO);
    } catch (_) {
      // Em ambientes sem storage.sync utilizável, usa o armazenamento local.
      try {
        bruto = await compat.storageGet("local", PADRAO);
      } catch (_) {
        bruto = PADRAO;
      }
    }
    return normalizar(Object.assign({}, PADRAO, bruto || {}));
  }

  async function saveSettings(parcial) {
    const limpo = {};
    if (parcial && Object.prototype.hasOwnProperty.call(parcial, "escala")) {
      limpo.escala = normalizarEscala(parcial.escala);
    }
    if (parcial && Object.prototype.hasOwnProperty.call(parcial, "contraste")) {
      limpo.contraste = Boolean(parcial.contraste);
    }
    if (parcial && Object.prototype.hasOwnProperty.call(parcial, "vozVelocidade")) {
      limpo.vozVelocidade = normalizarVelocidade(parcial.vozVelocidade);
    }
    if (parcial && Object.prototype.hasOwnProperty.call(parcial, "cursorEstilo")) {
      limpo.cursorEstilo = normalizarCursor(parcial.cursorEstilo);
    }
    if (parcial && Object.prototype.hasOwnProperty.call(parcial, "leitorTamanho")) {
      limpo.leitorTamanho = normalizarTamanhoLeitor(parcial.leitorTamanho);
    }
    if (Object.keys(limpo).length === 0) return getSettings();
    try {
      await compat.storageSet("sync", limpo);
    } catch (_) {
      await compat.storageSet("local", limpo);
    }
    return Object.assign({}, await getSettings(), limpo);
  }

  async function resetSettings() {
    const padrao = Object.assign({}, PADRAO);
    try {
      await compat.storageSet("sync", padrao);
    } catch (_) {
      await compat.storageSet("local", padrao);
    }
    return padrao;
  }

  /**
   * Observa mudanças nas preferências. O callback recebe as configurações
   * completas e normalizadas. Retorna uma função para cancelar a inscrição.
   */
  function onSettingsChanged(callback) {
    return compat.onStorageChanged((mudancas, area) => {
      if (area !== "sync" && area !== "local") return;
      const chavesMudadas = Object.keys(mudancas || {});
      if (!chavesMudadas.some((chave) => CHAVES.includes(chave))) return;
      getSettings().then(callback).catch(() => {});
    });
  }

  function indiceEscala(escala) {
    const indice = ESCALAS.indexOf(normalizarEscala(escala));
    return indice >= 0 ? indice : 0;
  }

  function nomeEscala(escala) {
    return NOMES_ESCALA[indiceEscala(escala)];
  }

  function rotuloVelocidade(valor) {
    const normalizado = normalizarVelocidade(valor);
    const achado = VELOCIDADES.find((opcao) => opcao.valor === normalizado);
    return achado ? achado.rotulo : "Normal";
  }

  INTEGRA.settings = {
    PADRAO,
    CHAVES,
    ESCALAS,
    NOMES_ESCALA,
    VELOCIDADES,
    CURSORES,
    LEITOR,
    normalizar,
    normalizarEscala,
    normalizarVelocidade,
    normalizarCursor,
    normalizarTamanhoLeitor,
    getSettings,
    saveSettings,
    resetSettings,
    onSettingsChanged,
    indiceEscala,
    nomeEscala,
    rotuloVelocidade
  };
})();
