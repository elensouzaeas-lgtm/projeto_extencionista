/*
 * Integra — camada de compatibilidade entre navegadores.
 *
 * Todos os demais arquivos falam com a extensão por meio de INTEGRA.compat.
 * - Firefox e Safari expõem o namespace `browser` (baseado em Promises).
 * - Chrome, Edge, Brave e Opera expõem `chrome`; nas versões atuais os
 *   mesmos métodos também devolvem Promises. Quando não devolvem, esta
 *   camada converte automaticamente o callback em Promise.
 */
(function () {
  "use strict";

  const root = globalThis;
  const INTEGRA = (root.INTEGRA = root.INTEGRA || {});
  const api = root.browser || root.chrome || null;
  const usaNamespaceBrowser = typeof root.browser !== "undefined" && Boolean(root.browser);

  function erro(mensagem) {
    return new Error(mensagem || "API de extensão indisponível");
  }

  function resolverCaminho(caminho) {
    const partes = String(caminho).split(".");
    let pai = api;
    for (let i = 0; i < partes.length - 1; i += 1) {
      if (!pai) break;
      pai = pai[partes[i]];
    }
    const nome = partes[partes.length - 1];
    return { pai, fn: pai ? pai[nome] : null, nome };
  }

  // Converte uma chamada no estilo callback (chrome.*) em Promise.
  function chamarComCallback(caminho, args) {
    return new Promise((resolve, reject) => {
      const alvo = resolverCaminho(caminho);
      if (!alvo.fn) {
        reject(erro("Método indisponível: " + caminho));
        return;
      }
      let resolvido = false;
      const concluir = (falha, valor) => {
        if (resolvido) return;
        resolvido = true;
        if (falha) reject(falha);
        else resolve(valor);
      };
      const callback = (valor) => {
        let ultimoErro = null;
        try {
          ultimoErro = api.runtime && api.runtime.lastError;
        } catch (_) {
          ultimoErro = null;
        }
        if (ultimoErro) concluir(erro(ultimoErro.message));
        else concluir(null, valor);
      };
      let retorno;
      try {
        retorno = alvo.fn.apply(alvo.pai, args.concat(callback));
      } catch (e) {
        concluir(e);
        return;
      }
      if (retorno && typeof retorno.then === "function") {
        retorno.then(
          (valor) => concluir(null, valor),
          (falha) => concluir(falha)
        );
      }
    });
  }

  function chamar(caminho, ...args) {
    if (!api) return Promise.reject(erro("Extensão fora do contexto do navegador"));
    if (usaNamespaceBrowser) {
      try {
        const alvo = resolverCaminho(caminho);
        if (!alvo.fn) return Promise.reject(erro("Método indisponível: " + caminho));
        return Promise.resolve(alvo.fn.apply(alvo.pai, args));
      } catch (e) {
        return Promise.reject(e);
      }
    }
    return chamarComCallback(caminho, args);
  }

  function areaStorage(area) {
    const nome = area === "local" ? "local" : "sync";
    return "storage." + nome;
  }

  const compat = {
    api,
    usaNamespaceBrowser,

    /** Chamada genérica: compat.call("tabs.query", {active:true}). */
    call: chamar,

    storageGet(area, chaves) {
      return chamar(areaStorage(area) + ".get", chaves);
    },
    storageSet(area, valores) {
      return chamar(areaStorage(area) + ".set", valores);
    },
    storageRemove(area, chaves) {
      return chamar(areaStorage(area) + ".remove", chaves);
    },
    onStorageChanged(listener) {
      if (!api || !api.storage || !api.storage.onChanged) return () => {};
      api.storage.onChanged.addListener(listener);
      return () => {
        try {
          api.storage.onChanged.removeListener(listener);
        } catch (_) {
          /* ignore */
        }
      };
    },

    sendMessage(mensagem) {
      return chamar("runtime.sendMessage", mensagem);
    },
    /**
     * Registra um ouvinte de mensagens que pode responder de forma síncrona
     * ou devolver uma Promise. Funciona com sendResponse em todos os navegadores.
     */
    onMessage(handler) {
      if (!api || !api.runtime || !api.runtime.onMessage) return () => {};
      const listener = (mensagem, remetente, sendResponse) => {
        let resultado;
        try {
          resultado = handler(mensagem, remetente);
        } catch (e) {
          resultado = { ok: false, erro: (e && e.message) || String(e) };
        }
        if (resultado && typeof resultado.then === "function") {
          resultado.then(
            (resposta) => {
              try {
                sendResponse(resposta);
              } catch (_) {
                /* canal fechado */
              }
            },
            (falha) => {
              try {
                sendResponse({ ok: false, erro: (falha && falha.message) || String(falha) });
              } catch (_) {
                /* canal fechado */
              }
            }
          );
          return true;
        }
        // undefined = "não tratei esta mensagem"; deixa outro ouvinte responder.
        if (resultado === undefined) return false;
        try {
          sendResponse(resultado);
        } catch (_) {
          /* canal fechado */
        }
        return false;
      };
      api.runtime.onMessage.addListener(listener);
      return () => {
        try {
          api.runtime.onMessage.removeListener(listener);
        } catch (_) {
          /* ignore */
        }
      };
    },

    getURL(caminho) {
      if (!api || !api.runtime || !api.runtime.getURL) return "";
      return api.runtime.getURL(caminho);
    },

    tabsQuery(filtro) {
      return chamar("tabs.query", filtro || {});
    },
    tabsSendMessage(tabId, mensagem) {
      return chamar("tabs.sendMessage", tabId, mensagem);
    },

    permissionsContains(origens) {
      if (!api || !api.permissions || !api.permissions.contains) {
        return Promise.resolve(true);
      }
      return chamar("permissions.contains", { origins: origens || [] }).catch(() => false);
    },
    permissionsRequest(origens) {
      if (!api || !api.permissions || !api.permissions.request) {
        return Promise.resolve(true);
      }
      return chamar("permissions.request", { origins: origens || [] }).catch(() => false);
    },

    contextoValido() {
      try {
        return Boolean(api && api.runtime && api.runtime.id);
      } catch (_) {
        return false;
      }
    },

    /** Nome amigável do navegador (apenas informativo; não decide recursos). */
    navegador() {
      const ua = (root.navigator && root.navigator.userAgent) || "";
      if (/Firefox\//.test(ua)) return "firefox";
      if (/Edg\//.test(ua)) return "edge";
      if (/OPR\//.test(ua)) return "opera";
      if (/Chrome\//.test(ua)) return "chromium";
      if (/Safari\//.test(ua)) return "safari";
      return "desconhecido";
    }
  };

  INTEGRA.compat = compat;
})();
