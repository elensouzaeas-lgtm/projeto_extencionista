#!/usr/bin/env python3
"""Infraestrutura dos testes ponta a ponta do Integra.

- Servidor de site de teste (páginas em memória: artigo, destino, simples, vazia).
- Acesso ao "mundo isolado" do script de conteúdo via CDP (Runtime.evaluate com
  contextId), permitindo instalar uma fala sintética (speechSynthesis falso)
  dentro do mundo do content script — o mundo da página não é o mesmo.
- Utilitários de espera e de popup.

Dependências de desenvolvimento: playwright e pillow (não vão para o pacote da
extensão).
"""
from __future__ import annotations

import base64
import io
import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

# ---------------------------------------------------------------------------
# Páginas de teste
# ---------------------------------------------------------------------------

PAGINA_ARTIGO = """<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<title>Cuidar de plantas em casa — Jornal Teste</title>
<meta property="og:title" content="Cuidar de plantas em casa">
<style>
  body { font-family: Georgia, "Times New Roman", serif; margin: 0; background: #ffffff; color: #222222; }
  header.site-header { background: #112233; color: #ffffff; padding: 10px 16px; }
  header.site-header .logo { font-weight: bold; font-size: 20px; margin-bottom: 6px; }
  nav a { color: #ffff66; margin-right: 14px; }
  #cookie-banner { position: fixed; left: 0; right: 0; bottom: 0; background: #2b2b2b; color: #ffffff; padding: 10px 16px; z-index: 50; font-family: Arial, sans-serif; font-size: 14px; }
  #cookie-banner button { margin-left: 10px; padding: 6px 12px; }
  .publicidade { background: #ffeeee; border-bottom: 2px dashed #cc0000; padding: 12px 16px; color: #aa0000; font-family: Arial, sans-serif; font-weight: bold; text-align: center; }
  main { max-width: 760px; margin: 0 auto; padding: 18px 16px 90px; }
  h1 { font-size: 34px; line-height: 1.2; margin: 8px 0 6px; }
  .byline { color: #666666; font-size: 15px; margin-top: 0; }
  .materia p { font-size: 19px; line-height: 1.65; }
  .materia h2 { margin-top: 28px; }
  a { color: #0055aa; }
  figure { margin: 18px 0; }
  figcaption { color: #666666; font-size: 14px; }
  aside.sidebar { max-width: 760px; margin: 0 auto 16px; padding: 12px 16px; background: #f2f2f2; font-family: Arial, sans-serif; }
  footer { padding: 16px; background: #eeeeee; font-family: Arial, sans-serif; }
  footer input, footer button { padding: 8px; font-size: 15px; }
</style>
</head>
<body>
<header class="site-header">
  <div class="logo">Jornal Teste</div>
  <nav role="navigation" aria-label="Menu principal">
    <a href="/artigo.html">Início</a>
    <a href="/destino.html">Notícias</a>
    <a href="#menu">Sobre</a>
    <a href="/destino.html">Contato</a>
  </nav>
</header>

<div id="cookie-banner" class="lgpd-aviso" role="region" aria-label="Aviso de cookies">
  Usamos cookies para melhorar sua experiência. Ao continuar navegando, você concorda com o aviso.
  <button type="button" id="aceitar-cookies">Aceitar cookies</button>
</div>

<div class="publicidade banner-anuncio">PUBLICIDADE: compre agora com 50% de desconto!</div>

<main id="conteudo">
  <article class="materia conteudo-principal">
    <h1>Cuidar de plantas em casa</h1>
    <p class="byline">Por Redação — 12 de março</p>
    <p id="p1">Ter plantas em casa traz bem-estar e deixa qualquer ambiente mais bonito. <a href="/destino.html">Saiba mais</a> sobre os benefícios de cultivar em casa.</p>
    <p id="p2">O primeiro passo é escolher espécies adaptadas à luz do local. Plantas como a zamioculca e o lírio-da-paz gostam de sombra e precisam de pouca água.</p>
    <h2 id="regras">Regras de ouro</h2>
    <ul>
      <li>Regue apenas quando a terra estiver seca.</li>
      <li>Use vasos com furos para a água escoar.</li>
      <li>Limpe as folhas com um pano úmido.</li>
    </ul>
    <p id="p3">Também é importante adubar a cada dois meses e observar as folhas: manchas amarelas costumam indicar excesso de água.</p>
    <figure>
      <img id="foto" data-src="/img.png" alt="Vaso de barro com uma planta verde" width="240" height="120">
      <figcaption>Plantas deixam a casa mais agradável.</figcaption>
    </figure>
    <h2 id="conclusao">Conclusão</h2>
    <p id="p4">Com cuidados simples, as plantas crescem saudáveis e duram muitos anos. Comece por uma espécie fácil e amplie aos poucos a sua coleção.</p>
    <blockquote>Quem planta com carinho colhe flores.</blockquote>
    <p id="p5">Para saber mais, visite a nossa seção de <a href="/destino.html">jardinagem</a>, leia o <a href="#conclusao">resumo no final</a> ou deixe sua dúvida nos comentários.</p>
    <section id="comentarios" class="comments">
      <h3>Comentários</h3>
      <p>Ótimo artigo! Vou tentar com a minha zamioculca.</p>
      <p>Achei as dicas muito úteis, obrigado.</p>
    </section>
  </article>
</main>

<aside class="sidebar related-posts">
  <h2>Leia também</h2>
  <ul>
    <li><a href="/destino.html">Outra matéria</a></li>
    <li><a href="/destino.html">Mais uma</a></li>
  </ul>
</aside>

<footer role="contentinfo">
  <p>© Jornal Teste</p>
  <form id="newsletter" action="/newsletter" method="post">
    <label for="email-news">Receba novidades</label>
    <input id="email-news" type="email" name="email" placeholder="Seu e-mail">
    <button type="submit" id="assinar">Assinar</button>
  </form>
</footer>

<script>
  document.getElementById("aceitar-cookies").addEventListener("click", function () {
    var banner = document.getElementById("cookie-banner");
    banner.setAttribute("data-clicado", "sim");
    // Como em sites reais, o aviso some depois de aceito (deixa de cobrir o rodapé).
    banner.hidden = true;
  });
  document.getElementById("newsletter").addEventListener("submit", function (evento) {
    evento.preventDefault();
    document.getElementById("newsletter").setAttribute("data-enviado", "sim");
  });
</script>
</body>
</html>
"""

PAGINA_DESTINO = """<!DOCTYPE html>
<html lang="pt-BR">
<head><meta charset="utf-8"><title>Destino</title>
<style>body{font-family:Arial,sans-serif;padding:24px}</style></head>
<body>
  <h1>Você chegou ao destino</h1>
  <p id="destino-texto">Esta é a segunda página do site de teste, usada para conferir links e navegação.</p>
  <p><a href="/artigo.html" id="voltar-artigo">Voltar para o artigo</a></p>
</body>
</html>
"""

PAGINA_SIMPLES = """<!DOCTYPE html>
<html lang="pt-BR">
<head><meta charset="utf-8"><title>Painel de acesso</title>
<style>body{font-family:Arial,sans-serif;padding:24px} label{display:block;margin-top:10px}</style></head>
<body>
  <header><h1>Painel</h1></header>
  <main>
    <p>Entre com seus dados.</p>
    <form id="form-painel" action="/entrar" method="post">
      <label for="usuario">Usuário</label>
      <input id="usuario" name="usuario" type="text">
      <label for="senha">Senha</label>
      <input id="senha" name="senha" type="password">
      <button type="submit" id="entrar">Entrar</button>
    </form>
  </main>
</body>
</html>
"""

PAGINA_VAZIA = """<!DOCTYPE html>
<html lang="pt-BR">
<head><meta charset="utf-8"><title>Sem texto</title></head>
<body>
  <main><img src="/img.png" alt="" width="240" height="120"></main>
</body>
</html>
"""

PAGINAS = {
    "/artigo.html": ("text/html; charset=utf-8", PAGINA_ARTIGO),
    "/destino.html": ("text/html; charset=utf-8", PAGINA_DESTINO),
    "/simples.html": ("text/html; charset=utf-8", PAGINA_SIMPLES),
    "/vazia.html": ("text/html; charset=utf-8", PAGINA_VAZIA),
}

IMAGEM_FALLBACK_B64 = (
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="
)


def criar_imagem_teste() -> bytes:
    """Desenha uma pequena ilustração de planta (240x120) para o artigo de teste."""
    try:
        from PIL import Image, ImageDraw

        img = Image.new("RGB", (240, 120), (240, 246, 238))
        d = ImageDraw.Draw(img)
        d.rectangle([0, 96, 240, 120], fill=(222, 232, 214))
        # vaso
        d.polygon([(92, 70), (148, 70), (140, 108), (100, 108)], fill=(190, 110, 70))
        d.rectangle([88, 62, 152, 74], fill=(171, 95, 58))
        # caule e folhas
        d.line([(120, 66), (120, 30)], fill=(60, 120, 70), width=4)
        for cx, cy, rx, ry, cor in (
            (100, 40, 24, 12, (76, 160, 92)),
            (140, 44, 24, 12, (64, 148, 84)),
            (120, 24, 16, 14, (92, 176, 104)),
            (108, 54, 20, 9, (86, 168, 98)),
            (134, 56, 20, 9, (70, 152, 88)),
        ):
            d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=cor)
        saida = io.BytesIO()
        img.save(saida, "PNG")
        return saida.getvalue()
    except Exception:  # pragma: no cover - Pillow ausente
        return base64.b64decode(IMAGEM_FALLBACK_B64)


class _SiteHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, formato, *args):  # noqa: A003
        return

    def _responder(self, status: int, tipo: str, dados: bytes, cache: bool = False) -> None:
        self.send_response(status)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(dados)))
        self.send_header("Cache-Control", "public, max-age=3600" if cache else "no-store")
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(dados)

    def do_GET(self):  # noqa: N802
        caminho = urlsplit(self.path).path or "/"
        if caminho == "/":
            caminho = "/artigo.html"
        if caminho in PAGINAS:
            tipo, html = PAGINAS[caminho]
            self._responder(200, tipo, html.encode("utf-8"))
            return
        if caminho == "/img.png":
            self._responder(200, "image/png", self.server.imagem_png, cache=True)
            return
        if caminho == "/favicon.ico":
            self._responder(204, "image/x-icon", b"")
            return
        self._responder(404, "text/html; charset=utf-8", b"<!DOCTYPE html><meta charset='utf-8'><h1>404</h1>")

    def do_HEAD(self):  # noqa: N802
        self.do_GET()


class SiteTeste(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True

    def __init__(self, endereco, imagem_png: bytes):
        super().__init__(endereco, _SiteHandler)
        self.imagem_png = imagem_png


def iniciar_site(porta: int = 8765) -> tuple[SiteTeste, str]:
    servidor = SiteTeste(("127.0.0.1", porta), criar_imagem_teste())
    thread = threading.Thread(target=servidor.serve_forever, name="site-teste", daemon=True)
    thread.start()
    return servidor, f"http://127.0.0.1:{servidor.server_address[1]}"


# ---------------------------------------------------------------------------
# Fala sintética instalada no mundo isolado do content script
# ---------------------------------------------------------------------------

JS_STUB_FALA = r"""
(() => {
  const antigo = globalThis.__integraFakeSpeech;
  const state = antigo || { falas: [], atual: null, canceladas: 0, pausas: 0, resumes: 0 };
  if (!antigo) {
    class FakeUtterance {
      constructor(texto) {
        this.text = texto; this.lang = ""; this.rate = 1; this.voice = null;
        this.pitch = 1; this.volume = 1; this.onstart = null; this.onend = null; this.onerror = null;
      }
    }
    state.FakeUtterance = FakeUtterance;
    state.finish = function () {
      const u = state.atual;
      if (!u) return false;
      state.atual = null;
      try { if (u.onend) u.onend({}); } catch (e) { state.erroNoHandler = String(e); }
      return true;
    };
    state.fail = function (erro) {
      const u = state.atual;
      if (!u) return false;
      state.atual = null;
      try { if (u.onerror) u.onerror({ error: erro || "synthesis-failed" }); } catch (e) { state.erroNoHandler = String(e); }
      return true;
    };
    // Dispara onend sem encerrar a fala atual: simula um evento atrasado da
    // síntese (ex.: enquanto a leitura está pausada).
    state.dispararFimAtrasado = function () {
      const u = state.atual;
      if (!u || !u.onend) return false;
      try { u.onend({}); } catch (e) { state.erroNoHandler = String(e); }
      return true;
    };
  }
  const FakeUtterance = state.FakeUtterance;
  const voices = [
    { name: "English (United States)", lang: "en-US", localService: true, default: true, voiceURI: "en-US" },
    { name: "Português (Portugal)", lang: "pt-PT", localService: true, default: false, voiceURI: "pt-PT" },
    { name: "Luciana", lang: "pt-BR", localService: true, default: false, voiceURI: "pt-BR" }
  ];
  const synth = {
    paused: false, speaking: false, pending: false, _vozesCb: null,
    getVoices() { return voices.slice(); },
    addEventListener(tipo, cb) { if (tipo === "voiceschanged") this._vozesCb = cb; },
    removeEventListener() {},
    speak(u) {
      state.falas.push(u);
      state.atual = u;
      this.speaking = true;
      this.paused = false;
      Promise.resolve().then(() => {
        if (state.atual === u && u.onstart) { try { u.onstart({}); } catch (e) { state.erroNoHandler = String(e); } }
      });
    },
    pause() { this.paused = true; state.pausas += 1; },
    resume() { this.paused = false; state.resumes += 1; },
    cancel() {
      const u = state.atual;
      state.atual = null;
      this.paused = false;
      this.speaking = false;
      state.canceladas += 1;
      if (u && u.onerror) { try { u.onerror({ error: "canceled" }); } catch (e) { state.erroNoHandler = String(e); } }
    }
  };
  Object.defineProperty(globalThis, "speechSynthesis", { value: synth, configurable: true, writable: true });
  Object.defineProperty(globalThis, "SpeechSynthesisUtterance", { value: FakeUtterance, configurable: true, writable: true });
  globalThis.__integraFakeSpeech = state;
  return "instalado";
})()
"""

JS_REMOVER_FALA = r"""
(() => {
  Object.defineProperty(globalThis, "speechSynthesis", { value: undefined, configurable: true, writable: true });
  return "sem-fala";
})()
"""

JS_RESUMO_FALAS = r"""
(() => {
  const s = globalThis.__integraFakeSpeech;
  if (!s) return null;
  return {
    total: s.falas.length,
    canceladas: s.canceladas,
    pausas: s.pausas,
    resumes: s.resumes,
    atual: s.atual ? s.atual.text : null,
    itens: s.falas.map((f) => ({
      text: f.text, lang: f.lang, rate: f.rate,
      voice: f.voice ? { name: f.voice.name, lang: f.voice.lang, localService: f.voice.localService } : null
    }))
  };
})()
"""


def js_finish() -> str:
    return "globalThis.__integraFakeSpeech.finish()"


def js_fail(erro: str = "synthesis-failed") -> str:
    return "globalThis.__integraFakeSpeech.fail(%s)" % json.dumps(erro)


def js_concluir(n: int) -> str:
    """Conclui n trechos seguidos (cada onend dispara o próximo)."""
    return """
    (() => {
      const s = globalThis.__integraFakeSpeech;
      let feitos = 0;
      for (let i = 0; i < %d; i += 1) { if (s && s.finish()) feitos += 1; }
      return feitos;
    })()
    """ % int(n)


class MundoConteudo:
    """Acesso ao mundo isolado do script de conteúdo de uma página via CDP."""

    def __init__(self, context, page):
        self.page = page
        self.cdp = context.new_cdp_session(page)
        self.contextos: dict[int, dict] = {}
        self.cdp.on("Runtime.executionContextCreated", self._ao_criar)
        self.cdp.on("Runtime.executionContextDestroyed", self._ao_destruir)
        self.cdp.on("Runtime.executionContextsCleared", self._ao_limpar)
        self.cdp.send("Runtime.enable")

    def _ao_criar(self, params):
        ctx = params["context"]
        self.contextos[ctx["id"]] = ctx

    def _ao_destruir(self, params):
        self.contextos.pop(params.get("executionContextId"), None)

    def _ao_limpar(self, _params=None):
        self.contextos.clear()

    def descricoes(self) -> list[dict]:
        return [
            {
                "id": c["id"],
                "name": c.get("name"),
                "origin": c.get("origin"),
                "aux": c.get("auxData"),
            }
            for c in self.contextos.values()
        ]

    def id_isolado(self) -> int | None:
        # Os eventos de criação de contexto chegam de forma assíncrona após
        # Runtime.enable; espera um pouco antes de desistir.
        limite = time.time() + 3.0
        while True:
            candidatos = []
            for ctx in list(self.contextos.values()):
                aux = ctx.get("auxData") or {}
                if aux.get("type") == "isolated" or (aux.get("isDefault") is False and ctx.get("name")):
                    candidatos.append(ctx)
            # O mundo do content script tem o nome da extensão; ignora mundos de outros scripts.
            por_nome = [c for c in candidatos if c.get("name") == "Integra — Tecnologia que inclui."]
            escolhidos = por_nome or candidatos
            if escolhidos:
                return max(escolhidos, key=lambda c: c["id"])["id"]
            if time.time() >= limite:
                return None
            time.sleep(0.03)

    def avaliar(self, expressao: str):
        cid = self.id_isolado()
        if cid is None:
            raise RuntimeError("mundo isolado do content script não encontrado: %r" % (self.descricoes(),))
        resposta = self.cdp.send(
            "Runtime.evaluate",
            {
                "expression": expressao,
                "contextId": cid,
                "returnByValue": True,
                "awaitPromise": True,
            },
        )
        if "exceptionDetails" in resposta:
            detalhes = resposta["exceptionDetails"]
            descricao = (detalhes.get("exception") or {}).get("description") or detalhes.get("text")
            raise RuntimeError("erro em Runtime.evaluate: %s" % descricao)
        return (resposta.get("result") or {}).get("value")

    def aguardar_integra(self, timeout: float = 10.0) -> None:
        aguardar(
            lambda: self.avaliar("Boolean(globalThis.INTEGRA && INTEGRA.speech && INTEGRA.reader && INTEGRA.effects)") is True,
            timeout,
            "scripts de conteúdo carregarem no mundo isolado",
        )

    def instalar_fala(self) -> None:
        self.avaliar(JS_STUB_FALA)

    def remover_fala(self) -> None:
        self.avaliar(JS_REMOVER_FALA)

    def resumo_falas(self) -> dict | None:
        return self.avaliar(JS_RESUMO_FALAS)

    def concluir(self, n: int) -> int:
        return self.avaliar(js_concluir(n))

    def finish(self) -> bool:
        return self.avaliar(js_finish())

    def fail(self, erro: str = "synthesis-failed") -> bool:
        return self.avaliar(js_fail(erro))

    def estado_fala(self) -> dict:
        return self.avaliar("INTEGRA.speech.resumo()")

    def invalidar_caches(self) -> None:
        """Descarta os contextos antigos (após navegação) e relê os atuais."""
        self.cdp.send("Runtime.disable")
        self.contextos.clear()
        self.cdp.send("Runtime.enable")


# ---------------------------------------------------------------------------
# Utilidades
# ---------------------------------------------------------------------------

def aguardar(condicao, timeout: float = 8.0, descricao: str = "condição", intervalo: float = 0.05):
    limite = time.time() + timeout
    ultimo_erro = None
    while time.time() < limite:
        try:
            valor = condicao()
            if valor:
                return valor
        except Exception as exc:  # noqa: BLE001
            ultimo_erro = exc
        time.sleep(intervalo)
    extra = f" (último erro: {ultimo_erro})" if ultimo_erro else ""
    raise TimeoutError(f"Tempo esgotado aguardando: {descricao}{extra}")


def script_popup(tab_id: int) -> str:
    """Faz o popup de teste enxergar a aba de conteúdo como a aba ativa."""
    return r"""
(() => {
  const TAB_ID = %d;
  function patch() {
    if (!globalThis.chrome || !chrome.tabs || !chrome.tabs.query) return false;
    if (chrome.tabs.query.__integraPatch) return true;
    const original = chrome.tabs.query.bind(chrome.tabs);
    const patchFn = function (info, cb) {
      if (info && info.active && info.currentWindow) {
        const res = [{ id: TAB_ID, windowId: 1, active: true, index: 0, title: "Aba de teste", url: "http://127.0.0.1/" }];
        if (typeof cb === "function") { setTimeout(() => cb(res), 0); return; }
        return Promise.resolve(res);
      }
      return original(info, cb);
    };
    patchFn.__integraPatch = true;
    chrome.tabs.query = patchFn;
    return true;
  }
  if (!patch()) {
    const timer = setInterval(() => { if (patch()) clearInterval(timer); }, 1);
  }
})();
""" % int(tab_id)


def ler_arquivo_ou_none(caminho):
    try:
        with open(caminho, "r", encoding="utf-8") as fh:
            return fh.read()
    except OSError:
        return None
