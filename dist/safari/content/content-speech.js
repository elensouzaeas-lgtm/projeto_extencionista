/*
 * Integra — leitura em voz alta (Web Speech API).
 *
 * Funciona 100% no navegador do usuário (sem serviços externos).
 * - Divide o conteúdo principal em trechos curtos (frases).
 * - Prioriza vozes pt-BR locais; se não houver, pt-PT, outros "pt" ou a voz padrão.
 * - Destaca o bloco que está sendo lido e rola a página até ele.
 * - Pausa, continua, para e ajusta a velocidade; ignora eventos de falas antigas.
 */
(function () {
  "use strict";

  const root = globalThis;
  const INTEGRA = (root.INTEGRA = root.INTEGRA || {});
  const compat = INTEGRA.compat;
  const util = INTEGRA.util;

  const estado = {
    status: "parado", // "parado" | "lendo" | "pausado"
    velocidade: 1,
    total: 0,
    indice: -1,
    motivoErro: "",
    mensagemErro: ""
  };

  let blocos = [];
  let geracao = 0;
  let vozSelecionada = null;
  let elementoDestacado = null;
  let utteranceAtual = null;
  let velocidadeAtual = 1;
  let pausaSimulada = false;
  let vozListenerAdicionado = false;

  const MENSAGENS_ERRO = Object.freeze({
    "not-allowed": "O navegador bloqueou a leitura em voz alta. Toque novamente em Iniciar leitura.",
    "audio-busy": "O dispositivo de som está ocupado. Feche outros programas que estejam falando e tente de novo.",
    "audio-hardware": "Não foi possível usar o som do dispositivo.",
    "synthesis-unavailable": "Nenhuma voz está disponível neste navegador.",
    "synthesis-failed": "Não foi possível falar o texto. Tente novamente.",
    "language-unavailable": "Não há voz em português instalada neste navegador.",
    "voice-unavailable": "A voz escolhida não está disponível neste navegador.",
    network: "A voz precisava de internet e não foi possível usá-la.",
    sem_suporte: "A leitura em voz alta não está disponível neste navegador.",
    sem_texto: "Não encontrei texto para ler nesta página.",
    generico: "Não foi possível continuar a leitura em voz alta."
  });

  function synth() {
    return root.speechSynthesis || null;
  }

  function suportado() {
    return Boolean(
      synth() &&
        typeof synth().speak === "function" &&
        typeof root.SpeechSynthesisUtterance === "function"
    );
  }

  function resumo() {
    return {
      status: estado.status,
      suportado: suportado(),
      velocidade: estado.velocidade,
      total: estado.total,
      indice: estado.indice,
      motivoErro: estado.motivoErro,
      mensagemErro: estado.mensagemErro
    };
  }

  function notificar() {
    try {
      const envio = compat.sendMessage({
        type: "INTEGRA_PAGE_STATE",
        estado: {
          fala: resumo(),
          leitorAberto: Boolean(INTEGRA.reader && INTEGRA.reader.estaAberto())
        }
      });
      if (envio && typeof envio.catch === "function") envio.catch(() => {});
    } catch (_) {
      /* popup fechado */
    }
  }

  // ---------------------------------------------------------------------
  // Vozes
  // ---------------------------------------------------------------------

  function pontuarVoz(voz) {
    if (!voz) return -1;
    const lang = String(voz.lang || "").toLowerCase().replace(/_/g, "-");
    let pontos = -1;
    if (lang === "pt-br") pontos = 100;
    else if (lang.indexOf("pt-br") === 0) pontos = 90;
    else if (lang === "pt-pt") pontos = 40;
    else if (lang.indexOf("pt") === 0) pontos = 30;
    if (pontos < 0) return pontos;
    if (voz.localService) pontos += 10; // funciona offline e costuma ser mais estável
    if (voz.default) pontos += 1;
    return pontos;
  }

  function listarVozes() {
    if (!suportado()) return [];
    try {
      const vozes = synth().getVoices();
      return Array.isArray(vozes) ? vozes : Array.from(vozes || []);
    } catch (_) {
      return [];
    }
  }

  function escolherVoz(preferirLocal) {
    let melhor = null;
    let melhorPonto = 0;
    for (const voz of listarVozes()) {
      if (preferirLocal && !voz.localService) continue;
      const ponto = pontuarVoz(voz);
      if (ponto > melhorPonto) {
        melhor = voz;
        melhorPonto = ponto;
      }
    }
    return melhor;
  }

  function atualizarVozes() {
    // Reavalia quando o navegador termina de carregar a lista de vozes.
    if (estado.status === "parado") {
      vozSelecionada = escolherVoz(false);
    } else if (!vozSelecionada) {
      vozSelecionada = escolherVoz(false);
    }
  }

  function registrarListenerDeVozes() {
    if (vozListenerAdicionado || !suportado()) return;
    vozListenerAdicionado = true;
    try {
      const s = synth();
      if (typeof s.addEventListener === "function") {
        s.addEventListener("voiceschanged", atualizarVozes);
      } else {
        s.onvoiceschanged = atualizarVozes;
      }
    } catch (_) {
      /* sem evento de vozes */
    }
  }

  // ---------------------------------------------------------------------
  // Destaque visual
  // ---------------------------------------------------------------------

  function removerDestaque() {
    if (elementoDestacado) {
      try {
        elementoDestacado.classList.remove("integra-lendo");
      } catch (_) {
        /* ignore */
      }
      elementoDestacado = null;
    }
  }

  function destacar(elemento) {
    removerDestaque();
    if (!elemento || !elemento.classList) return;
    try {
      elemento.classList.add("integra-lendo");
      elementoDestacado = elemento;
      if (typeof elemento.scrollIntoView === "function") {
        elemento.scrollIntoView({ block: "center", inline: "nearest" });
      }
    } catch (_) {
      /* elemento pode ter saído do DOM */
    }
  }

  // ---------------------------------------------------------------------
  // Motor da fala
  // ---------------------------------------------------------------------

  function raizDeConteudo() {
    if (INTEGRA.reader && INTEGRA.reader.estaAberto()) {
      // Lê o artigo do leitor (título + conteúdo); a linha de origem tem
      // aria-hidden e fica de fora automaticamente.
      const artigoLeitor =
        (typeof INTEGRA.reader.elementoLeitura === "function" && INTEGRA.reader.elementoLeitura()) ||
        INTEGRA.reader.elementoConteudo();
      if (artigoLeitor) return artigoLeitor;
    }
    return INTEGRA.extract.encontrarPrincipal(document) || document.body;
  }

  function mensagemPara(erro) {
    const chave = String(erro || "");
    return MENSAGENS_ERRO[chave] || MENSAGENS_ERRO.generico;
  }

  function falhar(geracaoAtual, motivo) {
    if (geracaoAtual !== geracao) return;
    geracao += 1;
    try {
      if (suportado()) synth().cancel();
    } catch (_) {
      /* ignore */
    }
    utteranceAtual = null;
    pausaSimulada = false;
    estado.status = "parado";
    estado.indice = -1;
    estado.total = 0;
    estado.motivoErro = String(motivo || "generico");
    estado.mensagemErro = mensagemPara(motivo);
    blocos = [];
    removerDestaque();
    util.mostrarAviso(estado.mensagemErro, { tipo: "erro", duracao: 7000 });
    notificar();
  }

  function finalizar(geracaoAtual) {
    if (geracaoAtual !== geracao) return;
    geracao += 1;
    utteranceAtual = null;
    pausaSimulada = false;
    estado.status = "parado";
    estado.indice = -1;
    estado.total = 0;
    estado.motivoErro = "";
    estado.mensagemErro = "";
    blocos = [];
    removerDestaque();
    util.mostrarAviso("Leitura concluída.", { tipo: "info", duracao: 3000 });
    notificar();
  }

  function falarBloco(geracaoAtual, indice) {
    if (geracaoAtual !== geracao) return;
    if (indice >= blocos.length) {
      finalizar(geracaoAtual);
      return;
    }
    const bloco = blocos[indice];
    estado.indice = indice;
    destacar(bloco.elemento);
    // Mantém o popup em dia a cada novo trecho (inclusive ao avançar sozinho).
    notificar();

    let fala;
    try {
      fala = new root.SpeechSynthesisUtterance(bloco.texto);
    } catch (_) {
      falhar(geracaoAtual, "synthesis-failed");
      return;
    }
    fala.lang = "pt-BR";
    fala.rate = estado.velocidade;
    velocidadeAtual = estado.velocidade;
    fala.pitch = 1;
    fala.volume = 1;
    if (!vozSelecionada) vozSelecionada = escolherVoz(false);
    if (vozSelecionada) {
      try {
        fala.voice = vozSelecionada;
      } catch (_) {
        /* voz inválida: segue com a voz padrão */
      }
    }

    fala.onstart = () => {
      if (geracaoAtual !== geracao) return;
      if (estado.status === "pausado") return;
      estado.status = "lendo";
    };

    fala.onend = () => {
      if (geracaoAtual !== geracao) return;
      if (pausaSimulada || estado.status === "pausado") return;
      falarBloco(geracaoAtual, indice + 1);
    };

    fala.onerror = (evento) => {
      if (geracaoAtual !== geracao) return;
      if (pausaSimulada || estado.status === "pausado") return;
      const motivo = evento && evento.error ? String(evento.error) : "generico";
      if (motivo === "interrupted" || motivo === "canceled") return;
      // Voz remota com problema: tenta uma voz local antes de desistir.
      if (
        (motivo === "network" || motivo === "voice-unavailable" || motivo === "synthesis-failed") &&
        vozSelecionada &&
        !vozSelecionada.localService
      ) {
        const local = escolherVoz(true);
        if (local) {
          vozSelecionada = local;
          falarBloco(geracaoAtual, indice);
          return;
        }
      }
      falhar(geracaoAtual, motivo);
    };

    utteranceAtual = fala;
    try {
      synth().speak(fala);
    } catch (_) {
      falhar(geracaoAtual, "synthesis-failed");
    }
  }

  /** Ajusta a velocidade sem iniciar a fala (usado ao carregar as configurações). */
  function configurar(config) {
    if (config && Object.prototype.hasOwnProperty.call(config, "velocidade")) {
      estado.velocidade = INTEGRA.settings.normalizarVelocidade(config.velocidade);
    }
  }

  /**
   * Aplica a velocidade. Se houver leitura em andamento, o trecho atual é
   * repetido na nova velocidade para o efeito ser imediato.
   */
  function definirVelocidade(valor) {
    estado.velocidade = INTEGRA.settings.normalizarVelocidade(valor);
    if (estado.status === "lendo" && blocos.length > 0 && estado.indice >= 0) {
      const indiceAtual = estado.indice;
      const novaGeracao = ++geracao;
      pausaSimulada = false;
      try {
        synth().cancel();
      } catch (_) {
        /* ignore */
      }
      falarBloco(novaGeracao, indiceAtual);
    }
    return resumo();
  }

  function iniciar(velocidade) {
    configurar(velocidade != null ? { velocidade } : null);
    if (!suportado()) {
      estado.status = "parado";
      estado.motivoErro = "sem_suporte";
      estado.mensagemErro = MENSAGENS_ERRO.sem_suporte;
      return { ok: false, motivo: "sem_suporte", erro: estado.mensagemErro, estado: resumo() };
    }

    // Cancela qualquer leitura anterior antes de montar a nova fila.
    geracao += 1;
    try {
      synth().cancel();
    } catch (_) {
      /* ignore */
    }
    removerDestaque();
    pausaSimulada = false;
    utteranceAtual = null;

    registrarListenerDeVozes();
    vozSelecionada = escolherVoz(false);

    const raiz = raizDeConteudo();
    const lista = INTEGRA.extract.blocosParaLeitura(raiz);
    if (!lista.length) {
      estado.status = "parado";
      estado.motivoErro = "sem_texto";
      estado.mensagemErro = MENSAGENS_ERRO.sem_texto;
      estado.total = 0;
      estado.indice = -1;
      return { ok: false, motivo: "sem_texto", erro: estado.mensagemErro, estado: resumo() };
    }

    blocos = lista;
    estado.total = lista.length;
    estado.indice = 0;
    estado.status = "lendo";
    estado.motivoErro = "";
    estado.mensagemErro = "";

    const minhaGeracao = ++geracao;
    falarBloco(minhaGeracao, 0);
    notificar();
    if (estado.status === "parado" && estado.motivoErro) {
      return { ok: false, motivo: estado.motivoErro, erro: estado.mensagemErro, estado: resumo() };
    }
    return { ok: true, estado: resumo() };
  }

  function pausar() {
    if (estado.status !== "lendo" || !suportado()) return resumo();
    try {
      synth().pause();
    } catch (_) {
      /* tenta a pausa simulada abaixo */
    }
    estado.status = "pausado";
    if (!synth().paused) {
      // Navegador não pausou de verdade: interrompe e retoma do trecho atual.
      pausaSimulada = true;
      try {
        synth().cancel();
      } catch (_) {
        /* ignore */
      }
    }
    notificar();
    return resumo();
  }

  function continuar() {
    if (estado.status !== "pausado" || !suportado()) return resumo();
    if (pausaSimulada || estado.velocidade !== velocidadeAtual) {
      pausaSimulada = false;
      estado.status = "lendo";
      const indiceAtual = Math.max(0, estado.indice);
      const novaGeracao = ++geracao;
      try {
        synth().cancel();
      } catch (_) {
        /* ignore */
      }
      falarBloco(novaGeracao, indiceAtual);
    } else {
      estado.status = "lendo";
      try {
        synth().resume();
      } catch (_) {
        /* ignore */
      }
    }
    notificar();
    return resumo();
  }

  function parar(opcoes) {
    const silencioso = Boolean(opcoes && opcoes.silencioso);
    const estavaAtivo = estado.status !== "parado" || estado.indice >= 0;
    geracao += 1;
    pausaSimulada = false;
    if (suportado()) {
      try {
        synth().cancel();
      } catch (_) {
        /* ignore */
      }
    }
    utteranceAtual = null;
    estado.status = "parado";
    estado.indice = -1;
    estado.total = 0;
    estado.motivoErro = "";
    estado.mensagemErro = "";
    blocos = [];
    removerDestaque();
    if (!silencioso && estavaAtivo) notificar();
    return resumo();
  }

  INTEGRA.speech = {
    MENSAGENS_ERRO,
    resumo,
    suportado,
    configurar,
    definirVelocidade,
    iniciar,
    pausar,
    continuar,
    parar
  };
})();
