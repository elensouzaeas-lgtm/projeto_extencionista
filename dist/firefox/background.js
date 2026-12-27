/*
 * Integra — script de segundo plano.
 *
 * - Chrome, Edge, Brave, Opera e Safari: roda como service worker (MV3) e
 *   carrega os módulos compartilhados com importScripts.
 * - Firefox: roda como event page (background.scripts no manifesto), que já
 *   carrega os módulos compartilhados antes deste arquivo.
 *
 * Responsabilidades:
 * 1. Repassar a todas as abas o pedido de restauração das configurações
 *    (parar leitura, fechar modo de leitura, remover cursor etc.).
 * 2. Renovar a sessão do Supabase ao instalar/atualizar/iniciar o navegador.
 */
(function () {
  "use strict";

  const root = globalThis;

  if (typeof importScripts === "function" && !(root.INTEGRA && root.INTEGRA.auth)) {
    importScripts("shared/browser-compat.js", "shared/settings.js", "shared/auth.js");
  }

  const INTEGRA = root.INTEGRA;
  if (!INTEGRA || !INTEGRA.compat || !INTEGRA.auth) return;
  const compat = INTEGRA.compat;

  const MSG_RESET_ALL = "INTEGRA_BROADCAST_RESET";
  const MSG_APPLY_RESET = "INTEGRA_APPLY_RESET";

  async function transmitirReset() {
    let abas = [];
    try {
      abas = await compat.tabsQuery({});
    } catch (_) {
      abas = [];
    }
    const envios = (abas || [])
      .filter((aba) => aba && typeof aba.id === "number")
      .map((aba) =>
        compat.tabsSendMessage(aba.id, { type: MSG_APPLY_RESET }).catch(() => null)
      );
    const respostas = await Promise.all(envios);
    return { ok: true, abas: respostas.filter(Boolean).length };
  }

  compat.onMessage((mensagem) => {
    if (!mensagem || typeof mensagem !== "object") return undefined;
    if (mensagem.type === MSG_RESET_ALL) return transmitirReset();
    return undefined;
  });

  function renovarSessao() {
    INTEGRA.auth.ensureFreshSession().catch(() => {});
  }

  try {
    const runtime = compat.api && compat.api.runtime;
    if (runtime && runtime.onInstalled) runtime.onInstalled.addListener(renovarSessao);
    if (runtime && runtime.onStartup) runtime.onStartup.addListener(renovarSessao);
  } catch (_) {
    /* sem eventos de ciclo de vida: a renovação também ocorre ao abrir o popup */
  }
})();
