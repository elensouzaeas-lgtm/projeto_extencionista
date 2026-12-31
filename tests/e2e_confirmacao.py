#!/usr/bin/env python3
"""Testes da página de confirmação de e-mail (supabase/confirmacao.html).

A página real do repositório é servida por um servidor estático local e as
chamadas para o Supabase são interceptadas pelo Playwright, com um Supabase
Auth simulado em memória (tests/confirmacao_apoio.py). Os dois fluxos aceitos
pela página são exercitados:

- link direto com token_hash (modelo de e-mail personalizado): POST /auth/v1/verify;
- redirecionamento padrão do Supabase com tokens no #: GET /auth/v1/user.

Como rodar:
    python -u tests/e2e_confirmacao.py --navegadores chromium,msedge

Artefatos (screenshots e relatorio.json): %TEMP%/integra-confirmacao-artefatos.
"""
from __future__ import annotations

import argparse
import asyncio
import json
import re
import sys
import time
import traceback
from pathlib import Path
from urllib.parse import urljoin

from playwright.async_api import async_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent))
from confirmacao_apoio import (  # noqa: E402
    BOAS_VINDAS, CHAVE_PUBLICA, PAGINA, PAGINA_PROD, RAIZ, SUPABASE_ORIGEM, TOKEN,
    MockSupabase, aguardar_ate, iniciar_site, normalizar_quebras, pasta_padrao_artefatos,
    tokens_na_url, url_limpa,
)

CASOS = []


def caso(nome, navegadores=None):
    def deco(fn):
        fn._caso_nome = nome
        fn._caso_navegadores = navegadores
        CASOS.append(fn)
        return fn

    return deco


def verificar(condicao, mensagem="condição não atendida"):
    if not condicao:
        raise AssertionError(mensagem)


# ---------------------------------------------------------------------------
# Ambiente de um caso
# ---------------------------------------------------------------------------

class Ambiente:
    def __init__(self, navegador, nome_navegador: str, base_url: str, artefatos: Path):
        self.navegador = navegador
        self.nome_navegador = nome_navegador
        self.base_url = base_url
        self.artefatos = artefatos
        self.contextos = []
        self.erros = []

    def url(self, sufixo: str = "") -> str:
        return self.base_url + PAGINA + sufixo

    async def novo_contexto(self, mock: MockSupabase, **opcoes):
        config = {"viewport": {"width": 1280, "height": 900}, "locale": "pt-BR"}
        config.update(opcoes)
        contexto = await self.navegador.new_context(**config)
        contexto.set_default_timeout(8000)
        await contexto.route(SUPABASE_ORIGEM + "/**", mock.tratar)
        self.contextos.append(contexto)
        return contexto

    async def nova_pagina(self, contexto):
        pagina = await contexto.new_page()
        self.instrumentar(pagina)
        return pagina

    def instrumentar(self, pagina):
        pagina.on("pageerror", lambda erro: self.erros.append(f"pageerror: {erro}"))

        def ao_console(msg):
            if msg.type != "error":
                return
            texto = msg.text or ""
            # Falhas de rede/HTTP provocadas de propósito nos casos de erro.
            if texto.startswith("Failed to load resource"):
                return
            self.erros.append("console.error: " + texto)

        pagina.on("console", ao_console)

    async def screenshot(self, pagina, nome, full_page=True) -> Path:
        self.artefatos.mkdir(parents=True, exist_ok=True)
        caminho = self.artefatos / f"{self.nome_navegador}-{nome}.png"
        await pagina.screenshot(path=str(caminho), full_page=full_page)
        return caminho

    async def fechar(self):
        for contexto in self.contextos:
            try:
                await contexto.close()
            except Exception:  # noqa: BLE001
                pass
        self.contextos.clear()


# ---------------------------------------------------------------------------
# Asserções e leituras auxiliares
# ---------------------------------------------------------------------------

async def esperar_estado(pagina, nome: str, timeout: float = 8000) -> None:
    await pagina.wait_for_selector(f"#estado-{nome}:not([hidden])", state="visible", timeout=timeout)


async def texto(pagina, seletor: str) -> str:
    return normalizar_quebras(await pagina.text_content(seletor) or "")


async def visivel(pagina, seletor: str) -> bool:
    return await pagina.is_visible(seletor)


async def corpo_texto(pagina) -> str:
    return await pagina.inner_text("body")


async def foco(pagina) -> str:
    return await pagina.evaluate("() => (document.activeElement && document.activeElement.id) || ''")


async def estado_cartao(pagina) -> str:
    return await pagina.get_attribute("#cartao", "data-estado") or ""


async def titulo_visivel(pagina) -> tuple[str, str]:
    """Devolve (id, texto) do único h1 visível."""
    visiveis = []
    for h1 in await pagina.query_selector_all("h1"):
        if await h1.is_visible():
            visiveis.append((await h1.get_attribute("id") or "", normalizar_quebras(await h1.text_content() or "")))
    verificar(len(visiveis) == 1, f"deve haver exatamente um h1 visível; há {visiveis!r}")
    return visiveis[0]


async def sem_detalhes_tecnicos(pagina, termos) -> None:
    corpo = (await corpo_texto(pagina)).lower()
    for termo in termos:
        verificar(termo.lower() not in corpo, f"detalhe técnico {termo!r} apareceu no texto visível da página")


async def esperar_url_limpa(pagina, esperada: str) -> None:
    await aguardar_ate(lambda: _comparar_url(pagina, esperada), 4, f"URL limpa {esperada!r} (atual: {pagina.url!r})")


async def _comparar_url(pagina, esperada: str) -> bool:
    return pagina.url == esperada


def conferir_url_limpa(pagina, esperada: str, contexto: str = "") -> None:
    verificar(pagina.url == esperada, f"URL deveria estar limpa{(' ' + contexto) if contexto else ''}: {pagina.url!r}")
    verificar(url_limpa(pagina.url), f"URL ainda contém parâmetros{(' ' + contexto) if contexto else ''}: {pagina.url!r}")
    verificar(not tokens_na_url(pagina.url), f"URL ainda contém tokens: {pagina.url!r}")


async def esperar_texto(pagina, seletor: str, trecho: str, timeout: float = 8.0) -> str:
    async def ok():
        atual = await texto(pagina, seletor)
        return trecho in atual

    await aguardar_ate(ok, timeout, f"{seletor} conter {trecho!r}")
    return await texto(pagina, seletor)


# JS: contraste dos textos visíveis (WCAG 2.1 AA: 4,5:1 normal; 3:1 texto grande).
JS_CONTRASTE = r"""
(seletores) => {
  function cor(texto) {
    const m = String(texto || "").match(/rgba?\(([^)]+)\)/);
    if (!m) return null;
    const p = m[1].split(",").map((v) => parseFloat(v));
    return { r: p[0], g: p[1], b: p[2], a: p.length > 3 ? p[3] : 1 };
  }
  function luminancia(c) {
    function canal(v) {
      v /= 255;
      return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4);
    }
    return 0.2126 * canal(c.r) + 0.7152 * canal(c.g) + 0.0722 * canal(c.b);
  }
  function fundo(el) {
    let atual = el;
    while (atual) {
      const c = cor(getComputedStyle(atual).backgroundColor);
      if (c && c.a > 0.99) return c;
      atual = atual.parentElement;
    }
    return { r: 255, g: 255, b: 255, a: 1 };
  }
  const falhas = [];
  for (const sel of seletores) {
    for (const el of document.querySelectorAll(sel)) {
      const r = el.getBoundingClientRect();
      const st = getComputedStyle(el);
      if (r.width === 0 || r.height === 0 || st.visibility === "hidden" || parseFloat(st.opacity) === 0) continue;
      if (el.offsetParent === null && st.position !== "fixed") continue;
      const frente = cor(st.color);
      if (!frente) continue;
      const tras = fundo(el);
      const l1 = luminancia(frente);
      const l2 = luminancia(tras);
      const razao = (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05);
      const tamanho = parseFloat(st.fontSize);
      const peso = parseInt(st.fontWeight, 10) || 400;
      const grande = tamanho >= 24 || (tamanho >= 18.66 && peso >= 700);
      const minimo = grande ? 3 : 4.5;
      if (razao + 0.01 < minimo) {
        falhas.push({ sel, texto: (el.textContent || "").trim().slice(0, 50), razao: Math.round(razao * 100) / 100, minimo });
      }
    }
  }
  return falhas;
}
"""
SELETORES_CONTRASTE = [
    "h1", ".texto", ".selo", ".chip-email", ".botao.primario", ".botao.secundario",
    ".redirecionar", ".botao-ficar", ".rodape", ".marca-nome", ".marca-frase",
    ".reenvio h2", ".reenvio label", ".texto-reenvio", ".status-reenvio.sucesso", ".status-reenvio.erro",
]


async def conferir_contraste(pagina, rotulo: str) -> None:
    falhas = await pagina.evaluate(JS_CONTRASTE, SELETORES_CONTRASTE)
    verificar(not falhas, f"contraste abaixo do mínimo em {rotulo}: {falhas!r}")


JS_SEM_OVERFLOW = r"""
() => {
  const largura = window.innerWidth;
  const doc = document.documentElement;
  const problemas = [];
  if (doc.scrollWidth > largura + 1) problemas.push("documento com " + doc.scrollWidth + "px de largura em janela de " + largura + "px");
  if (document.body.scrollWidth > largura + 1) problemas.push("corpo com " + document.body.scrollWidth + "px de largura");
  const cartao = document.getElementById("cartao");
  if (cartao) {
    const r = cartao.getBoundingClientRect();
    if (r.left < -1 || r.right > largura + 1) problemas.push("cartão fora da janela: " + Math.round(r.left) + ".." + Math.round(r.right));
  }
  for (const el of document.querySelectorAll("#cartao *")) {
    const r = el.getBoundingClientRect();
    const st = getComputedStyle(el);
    if (r.width === 0 || r.height === 0 || st.visibility === "hidden") continue;
    if (el.closest(".barra-redirecionar")) continue;
    if (r.right > largura + 1 || r.left < -1) {
      problemas.push((el.id || el.className || el.tagName) + " fora da janela: " + Math.round(r.left) + ".." + Math.round(r.right));
    }
  }
  return problemas;
}
"""


async def conferir_sem_overflow(pagina, rotulo: str) -> None:
    problemas = await pagina.evaluate(JS_SEM_OVERFLOW)
    verificar(not problemas, f"rolagem horizontal/estouro em {rotulo}: {problemas[:6]!r}")


async def conferir_alvos_toque(pagina, rotulo: str) -> None:
    """Botões, links-botão e campo visíveis precisam de pelo menos 44 px de altura."""
    medidas = await pagina.evaluate(r"""
    () => {
      const itens = [];
      for (const el of document.querySelectorAll(".botao, .botao-ficar, #form-reenvio input")) {
        const r = el.getBoundingClientRect();
        const st = getComputedStyle(el);
        if (r.width === 0 || r.height === 0 || st.visibility === "hidden") continue;
        if (el.offsetParent === null && st.position !== "fixed") continue;
        itens.push({ id: el.id || el.className, altura: Math.round(r.height), largura: Math.round(r.width), desabilitado: el.disabled === true });
      }
      return itens;
    }
    """)
    for item in medidas:
        verificar(item["altura"] >= 44, f"alvo de toque pequeno em {rotulo}: {item!r}")
    return medidas


async def conferir_sem_rolagem_e_foco_visivel(pagina, seletor: str) -> None:
    """Foca pelo teclado (Tab) e confere o contorno de foco visível."""
    await pagina.keyboard.press("Tab")
    ativo = await foco(pagina)
    verificar(ativo == seletor, f"Tab deveria focar #{seletor}; focou {ativo!r}")
    contorno = await pagina.evaluate(
        """(sel) => { const st = getComputedStyle(document.querySelector(sel));
             return { estilo: st.outlineStyle, largura: st.outlineWidth, cor: st.outlineColor }; }""",
        "#" + seletor,
    )
    verificar(contorno["estilo"] == "solid" and float(contorno["largura"].replace("px", "")) >= 2,
              f"foco visível ausente em #{seletor}: {contorno!r}")


# ---------------------------------------------------------------------------
# Verificação estática do arquivo publicado
# ---------------------------------------------------------------------------

def verificar_estatico() -> None:
    caminho = RAIZ / "supabase" / "confirmacao.html"
    verificar(caminho.is_file(), "supabase/confirmacao.html não existe")
    html = caminho.read_text(encoding="utf-8")
    config = json.loads((RAIZ / "config" / "supabase.json").read_text(encoding="utf-8"))
    verificar(html.startswith("<!DOCTYPE html>"), "documento sem DOCTYPE")
    verificar('<html lang="pt-BR">' in html, "html sem lang pt-BR")
    verificar('name="viewport"' in html, "sem meta viewport")
    verificar("<title>Confirmação de e-mail — Integra</title>" in html, "título da página inesperado")
    verificar(f'var SUPABASE_URL = "{config["supabaseUrl"]}";' in html, "SUPABASE_URL diferente de config/supabase.json")
    verificar(f'var SUPABASE_ANON_KEY = "{config["supabaseAnonKey"]}";' in html, "chave da página diferente da configurada")
    verificar(config["supabaseAnonKey"] == CHAVE_PUBLICA, "config/supabase.json não usa a chave publishable esperada")
    verificar(SUPABASE_ORIGEM == config["supabaseUrl"], "origem do Supabase inesperada")
    # Só a chave pública; nenhuma chave secreta ou JWT antigo.
    chaves = re.findall(r"sb_(?:publishable|secret)_[A-Za-z0-9_-]+", html)
    verificar(chaves and set(chaves) == {CHAVE_PUBLICA}, f"chaves encontradas na página: {chaves!r}")
    verificar("sb_secret" not in html and "service_role" not in html, "menção a chave secreta na página")
    verificar(not re.search(r"eyJ[A-Za-z0-9_-]{20,}", html), "há um JWT embutido na página")
    verificar('name="referrer" content="no-referrer"' in html, "sem meta referrer no-referrer")
    verificar('name="robots" content="noindex, nofollow"' in html, "sem meta robots noindex")
    verificar("default-src 'none'" in html and f"connect-src {SUPABASE_ORIGEM}" in html, "CSP sem connect-src restrito ao Supabase")
    verificar("unsafe-eval" not in html, "CSP permite unsafe-eval")
    # Página estática e autocontida: sem bibliotecas, fontes ou folhas externas.
    verificar(not re.search(r"<script[^>]+\bsrc=", html), "há script externo")
    verificar(not re.search(r"<link[^>]+rel=[\"']stylesheet", html), "há folha de estilo externa")
    verificar(not re.search(r"@import|url\(\s*[\"']?https?://", html), "há recurso externo em CSS")
    verificar(not re.search(r"(?:src|href)=[\"']https?://", html), "há src/href absoluto para outro site")
    verificar(not re.search(r"target=[\"']_blank", html), "há link abrindo nova aba")
    verificar("innerHTML" not in html and "document.write" not in html and not re.search(r"\beval\s*\(", html),
              "uso de HTML dinâmico/avaliação de texto insegura")
    # Textos obrigatórios dos estados e da ação de continuar.
    for trecho in (
        "Estamos verificando seu e-mail...",
        "E-mail confirmado com sucesso!",
        "Link inválido ou expirado",
        "Não foi possível confirmar agora",
        "Seu e-mail já está confirmado",
        'href="../gerenciador/boas-vindas.html"',
        "Continuar para a Integra",
    ):
        verificar(trecho in html, f"texto obrigatório ausente: {trecho!r}")
    verificar('http-equiv="Content-Security-Policy"' in html, "CSP ausente")


# ---------------------------------------------------------------------------
# Casos (parte 1)
# ---------------------------------------------------------------------------

@caso("token_hash_sucesso_redirecionamento_automatico")
async def caso_sucesso_auto(amb: Ambiente):
    mock = MockSupabase()
    email = "maria@exemplo.com"
    mock.usuario(email, confirmado=False)
    mock.adicionar_token(TOKEN, email)
    mock.segurar_verify = True
    contexto = await amb.novo_contexto(mock)
    pagina = await amb.nova_pagina(contexto)

    await pagina.goto(amb.url(f"?token_hash={TOKEN}&type=email"), wait_until="domcontentloaded")
    await esperar_estado(pagina, "verificando")
    verificar(await titulo_visivel(pagina) == ("titulo-verificando", "Estamos verificando seu e-mail..."), "título de verificação")
    verificar(await estado_cartao(pagina) == "verificando", "data-estado deveria ser verificando")
    verificar(await pagina.get_attribute("#cartao", "aria-busy") == "true", "aria-busy deveria ser true durante a verificação")
    verificar(await texto(pagina, "#estado-verificando .texto") == "Só um instante. Estamos confirmando o link com segurança.",
              "texto de apoio da verificação")
    await asyncio.wait_for(mock.verify_iniciado.wait(), 5)
    conferir_url_limpa(pagina, amb.url(), "antes de chamar o Supabase")
    verificar(len(mock.chamadas("/auth/v1/verify")) == 1, "deveria haver uma chamada de verificação")
    await amb.screenshot(pagina, "confirmado-01-verificando-desktop")

    mock.liberar_verify.set()
    await esperar_estado(pagina, "confirmado")
    t_sucesso = time.monotonic()

    verificar(await titulo_visivel(pagina) == ("titulo-confirmado", "E-mail confirmado com sucesso!"), "título de sucesso")
    verificar(await visivel(pagina, "#chip-email-confirmado"), "chip do e-mail confirmado deveria estar visível")
    verificar(await texto(pagina, "#email-confirmado") == email, "e-mail confirmado incorreto")
    href = await pagina.get_attribute("#continuar-confirmado", "href") or ""
    verificar(href == "../gerenciador/boas-vindas.html", f"href do botão continuar inesperado: {href!r}")
    verificar(urljoin(pagina.url, href) == amb.base_url + BOAS_VINDAS, "botão continuar não aponta para boas-vindas.html")
    verificar("Continuar para a Integra" == await texto(pagina, "#continuar-confirmado"), "texto do botão continuar")
    verificar(await estado_cartao(pagina) == "confirmado", "data-estado deveria ser confirmado")
    verificar(await pagina.get_attribute("#cartao", "aria-busy") == "false", "aria-busy deveria ser false após confirmar")
    verificar(await foco(pagina) == "titulo-confirmado", "foco deveria ir para o título de sucesso")
    conferir_url_limpa(pagina, amb.url(), "após confirmar")
    aviso = await texto(pagina, "#redirecionar-aviso")
    verificar("15 segundos" in aviso and "boas-vindas" in aviso, f"aviso de redirecionamento inesperado: {aviso!r}")
    verificar(await visivel(pagina, "#redirecionar-aviso") and await visivel(pagina, "#ficar-pagina")
              and await visivel(pagina, "#barra-redirecionar"), "aviso, barra e botão de ficar deveriam estar visíveis")

    # Requisição de verificação: método, corpo, chave pública.
    verifies = mock.chamadas("/auth/v1/verify")
    verificar(len(verifies) == 1 and verifies[0]["metodo"] == "POST", "deveria haver um POST /auth/v1/verify")
    verificar(verifies[0]["corpo"] == {"type": "email", "token_hash": TOKEN},
              f"corpo da verificação inesperado: {verifies[0]['corpo']!r}")
    verificar(verifies[0]["apikey"] == CHAVE_PUBLICA, "verificação não usou a chave publishable")
    verificar(mock.tokens[TOKEN][1] is True, "token deveria ter sido consumido no Supabase simulado")
    verificar(mock.usuarios[email]["confirmado"] is True, "usuário deveria estar confirmado no Supabase simulado")

    # A sessão temporária não é guardada e é encerrada em seguida.
    await aguardar_ate(lambda: _existe_logout(mock), 4, "logout da sessão temporária")
    logout = mock.chamadas("/auth/v1/logout")[0]
    verificar(logout["authorization"].startswith("Bearer access-"), f"logout sem o token temporário: {logout['authorization']!r}")
    await aguardar_ate(lambda: _sessoes_vazias(mock), 4, "sessão temporária removida do Supabase simulado")

    # Armazenamento local: só a marca de confirmação, sem tokens nem e-mail.
    armazenamento = await pagina.evaluate(
        "() => ({ local: Object.entries(localStorage), sessao: Object.entries(sessionStorage) })")
    verificar([chave for chave, _ in armazenamento["local"]] == ["integraEmailConfirmado"],
              f"chaves inesperadas em localStorage: {armazenamento['local']!r}")
    marca = json.loads(armazenamento["local"][0][1])
    verificar(set(marca.keys()) == {"chave", "usuarioId", "quando"}, f"formato da marca inesperado: {marca!r}")
    verificar(re.fullmatch(r"[0-9a-f]{64}", marca["chave"] or "") is not None, "marca deveria guardar só o hash SHA-256 do token")
    verificar(marca["usuarioId"] == mock.usuarios[email]["id"], "marca sem o id do usuário")
    verificar(isinstance(marca["quando"], (int, float)), "marca sem data")
    verificar([chave for chave, _ in armazenamento["sessao"]] == ["integraConfirmacaoAba"],
              f"sessionStorage inesperado: {armazenamento['sessao']!r}")
    bruto = json.dumps(armazenamento, ensure_ascii=False)
    for segredo in (TOKEN, email, "access-", "refresh-"):
        verificar(segredo not in bruto, f"segredo {segredo!r} encontrado no armazenamento do navegador")
    verificar(await contexto.cookies() == [], "a página não deveria gravar cookies")

    # Espera o desenho do selo de sucesso terminar antes da captura.
    await asyncio.sleep(1.3)
    await amb.screenshot(pagina, "confirmado-02-sucesso-desktop")
    await conferir_contraste(pagina, "sucesso (desktop)")
    await conferir_alvos_toque(pagina, "sucesso (desktop)")

    # Contagem regressiva visível e barra animada.
    await esperar_texto(pagina, "#redirecionar-segundos", "14", timeout=3)
    animacao = await pagina.evaluate("getComputedStyle(document.querySelector('#barra-redirecionar span')).animationName")
    verificar(animacao == "encolher", f"barra de redirecionamento sem animação esperada: {animacao!r}")

    # Redireciona sozinho para a página de boas-vindas depois de ~15 s.
    await pagina.wait_for_url(re.compile(r"/gerenciador/boas-vindas\.html$"), timeout=18000)
    decorrido = time.monotonic() - t_sucesso
    verificar(13.5 <= decorrido <= 18.5, f"redirecionamento automático fora do esperado: {decorrido:.1f}s")
    verificar(pagina.url == amb.base_url + BOAS_VINDAS, f"URL final inesperada: {pagina.url!r}")
    boas_vindas = await corpo_texto(pagina)
    verificar("Integra" in boas_vindas, "página de boas-vindas não carregou o conteúdo esperado")


async def _existe_logout(mock: MockSupabase) -> bool:
    return len(mock.chamadas("/auth/v1/logout")) >= 1


async def _sessoes_vazias(mock: MockSupabase) -> bool:
    return len(mock.sessoes) == 0


@caso("token_hash_ficar_na_pagina_cancela_redirecionamento")
async def caso_ficar(amb: Ambiente):
    mock = MockSupabase()
    email = "maria@exemplo.com"
    mock.usuario(email, confirmado=False)
    mock.adicionar_token(TOKEN, email)
    contexto = await amb.novo_contexto(mock)
    pagina = await amb.nova_pagina(contexto)

    await pagina.goto(amb.url(f"?token_hash={TOKEN}&type=email"), wait_until="domcontentloaded")
    await esperar_estado(pagina, "confirmado")
    await esperar_texto(pagina, "#redirecionar-segundos", "14", timeout=3)
    await pagina.click("#ficar-pagina")
    verificar(await texto(pagina, "#redirecionar-aviso") == "Tudo bem. Você pode continuar para a Integra quando quiser.",
              "texto após clicar em ficar nesta página")
    verificar(not await visivel(pagina, "#barra-redirecionar"), "barra de redirecionamento deveria sumir")
    verificar(not await visivel(pagina, "#ficar-pagina"), "botão de ficar deveria sumir")
    verificar(not await visivel(pagina, "#estado-confirmado #redirecionar-segundos"), "contador deveria sumir")
    await asyncio.sleep(2.2)
    verificar(pagina.url == amb.url(), f"redirecionamento não foi cancelado: {pagina.url!r}")
    verificar(await visivel(pagina, "#estado-confirmado"), "tela de sucesso deveria continuar visível")

    await pagina.click("#continuar-confirmado")
    await pagina.wait_for_url(re.compile(r"/gerenciador/boas-vindas\.html$"), timeout=8000)
    verificar(pagina.url == amb.base_url + BOAS_VINDAS, "botão continuar deveria abrir a página de boas-vindas")


@caso("token_hash_link_reusado_no_mesmo_navegador_ja_confirmado")
async def caso_reusado_mesma_maquina(amb: Ambiente):
    mock = MockSupabase()
    email = "maria@exemplo.com"
    mock.usuario(email, confirmado=False)
    mock.adicionar_token(TOKEN, email)
    contexto = await amb.novo_contexto(mock)
    primeira = await amb.nova_pagina(contexto)
    await primeira.goto(amb.url(f"?token_hash={TOKEN}&type=email"), wait_until="domcontentloaded")
    await esperar_estado(primeira, "confirmado")
    await primeira.close()

    segunda = await amb.nova_pagina(contexto)
    await segunda.goto(amb.url(f"?token_hash={TOKEN}&type=email"), wait_until="domcontentloaded")
    await esperar_estado(segunda, "ja-confirmado")
    verificar(await titulo_visivel(segunda) == ("titulo-ja-confirmado", "Seu e-mail já está confirmado"), "título de já confirmado")
    corpo = await corpo_texto(segunda)
    verificar("Este link já foi usado" in corpo and "Não é preciso confirmar de novo" in corpo, "orientação de já confirmado")
    verificar(await estado_cartao(segunda) == "ja-confirmado", "data-estado deveria ser ja-confirmado")
    verificar(not await visivel(segunda, "#chip-email-ja"), "sem e-mail identificado o chip deveria ficar oculto")
    verificar(not await visivel(segunda, "#estado-confirmado"), "tela de sucesso novo não deveria aparecer")
    verificar(not await visivel(segunda, "#redirecionar-aviso") and not await visivel(segunda, "#ficar-pagina")
              and not await visivel(segunda, "#barra-redirecionar"), "já confirmado não deve redirecionar sozinho")
    verificar(not await visivel(segunda, "#bloco-reenvio"), "já confirmado não deve pedir novo link")
    href = await segunda.get_attribute("#estado-ja-confirmado a.botao.primario", "href")
    verificar(href == "../gerenciador/boas-vindas.html", f"href inesperado em já confirmado: {href!r}")
    verificar(await foco(segunda) == "titulo-ja-confirmado", "foco deveria ir para o título de já confirmado")
    conferir_url_limpa(segunda, amb.url())
    verificar(len(mock.chamadas("/auth/v1/verify")) == 2, "deveria ter verificado o link duas vezes")
    await asyncio.sleep(1.6)
    verificar(segunda.url == amb.url(), "já confirmado não pode redirecionar automaticamente")
    await amb.screenshot(segunda, "confirmado-03-ja-confirmado-desktop")
    await conferir_contraste(segunda, "já confirmado")


@caso("token_hash_link_reusado_sem_marca_invalido_expirado")
async def caso_reusado_sem_marca(amb: Ambiente):
    mock = MockSupabase()
    email = "maria@exemplo.com"
    mock.usuario(email, confirmado=True)
    mock.adicionar_token(TOKEN, email, usado=True)
    contexto = await amb.novo_contexto(mock)
    pagina = await amb.nova_pagina(contexto)
    await pagina.goto(amb.url(f"?token_hash={TOKEN}&type=email"), wait_until="domcontentloaded")
    await esperar_estado(pagina, "invalido")
    verificar(await titulo_visivel(pagina) == ("titulo-invalido", "Link inválido ou expirado"), "título de link inválido")
    corpo = await corpo_texto(pagina)
    verificar("expirou ou já foi usado" in corpo and "peça um novo link" in corpo.lower()
              and "Se você já confirmou seu e-mail, é só entrar na Integra." in corpo, "orientação de link inválido")
    verificar(await visivel(pagina, "#bloco-reenvio") and await visivel(pagina, "#form-reenvio"),
              "formulário de novo link deveria aparecer")
    verificar(not await visivel(pagina, "#estado-confirmado") and not await visivel(pagina, "#estado-erro"),
              "outros estados não deveriam aparecer")
    verificar(await foco(pagina) == "titulo-invalido", "foco deveria ir para o título de inválido")
    conferir_url_limpa(pagina, amb.url())
    await sem_detalhes_tecnicos(pagina, ["otp_expired", "403", "token_hash", "supabase", "invalid", "expired", "http"])
    await asyncio.sleep(0.55)
    await amb.screenshot(pagina, "confirmado-04-invalido-desktop")
    await conferir_contraste(pagina, "link inválido")
    await conferir_alvos_toque(pagina, "link inválido")
    verificar(len(mock.chamadas("/auth/v1/verify")) == 1, "deveria ter tentado verificar uma vez")


@caso("entradas_invalidas_nao_chamam_o_supabase")
async def caso_entradas_invalidas(amb: Ambiente):
    mock = MockSupabase()
    mock.adicionar_token(TOKEN, "maria@exemplo.com")
    contexto = await amb.novo_contexto(mock)
    pagina = await amb.nova_pagina(contexto)

    # Token curto/em formato errado: nem sai do navegador.
    await pagina.goto(amb.url("?token_hash=curto&type=email"), wait_until="domcontentloaded")
    await esperar_estado(pagina, "invalido")
    verificar(await titulo_visivel(pagina) == ("titulo-invalido", "Link inválido ou expirado"), "token curto deveria ser inválido")
    verificar("Não foi possível ler este link de confirmação" in await corpo_texto(pagina), "texto de link malformado")
    conferir_url_limpa(pagina, amb.url())
    verificar(await visivel(pagina, "#bloco-reenvio"), "reenvio deveria aparecer para link malformado")

    # Token com espaço depois de decodificado (%20): também recusado localmente.
    await pagina.goto(amb.url("?token_hash=abc%20def%20ghi%20jkl%20mno&type=email"), wait_until="domcontentloaded")
    await esperar_estado(pagina, "invalido")
    verificar(await titulo_visivel(pagina) == ("titulo-invalido", "Link inválido ou expirado"), "token com espaço deveria ser inválido")
    verificar("Não foi possível ler este link de confirmação" in await corpo_texto(pagina), "texto de token malformado")
    conferir_url_limpa(pagina, amb.url())

    # Tipos que não são de confirmação de cadastro (recuperação é encaminhada
    # para recovery.html e tem casos próprios em tests/e2e_recuperacao.py).
    for tipo in ("invite", "magiclink", "email_change"):
        await pagina.goto(amb.url(f"?token_hash={TOKEN}&type={tipo}"), wait_until="domcontentloaded")
        await esperar_estado(pagina, "invalido")
        verificar(await titulo_visivel(pagina) == ("titulo-invalido", "Este link não é de confirmação"),
                  f"tipo {tipo!r} deveria ser recusado sem chamar o Supabase")
        corpo = await corpo_texto(pagina)
        verificar("O link aberto serve para outra finalidade" in corpo, f"orientação para tipo {tipo!r}")
        conferir_url_limpa(pagina, amb.url())

    # Código PKCE (code) não é trocado pela página: pede novo link.
    await pagina.goto(amb.url("?code=abc123def456"), wait_until="domcontentloaded")
    await esperar_estado(pagina, "invalido")
    verificar(await titulo_visivel(pagina) == ("titulo-invalido", "Link inválido ou expirado"), "code sozinho deveria ser inválido")
    verificar(await visivel(pagina, "#bloco-reenvio"), "reenvio deveria aparecer para code")
    conferir_url_limpa(pagina, amb.url())

    verificar(mock.chamadas() == [], f"nenhuma chamada ao Supabase deveria ter sido feita: {mock.chamadas()!r}")


@caso("sem_parametros_pede_novo_link")
async def caso_sem_parametros(amb: Ambiente):
    mock = MockSupabase()
    contexto = await amb.novo_contexto(mock)
    pagina = await amb.nova_pagina(contexto)
    await pagina.goto(amb.url(), wait_until="domcontentloaded")
    await esperar_estado(pagina, "invalido")
    verificar(await titulo_visivel(pagina) == ("titulo-invalido", "Link de confirmação não encontrado"),
              "título ao abrir a página sem link")
    corpo = await corpo_texto(pagina)
    verificar("precisa do link que chegou no seu e-mail" in corpo, "orientação sem link")
    verificar(await visivel(pagina, "#bloco-reenvio"), "formulário de novo link deveria aparecer")
    verificar(await foco(pagina) == "titulo-invalido", "foco deveria ir para o título")
    verificar(pagina.url == amb.url(), "URL sem parâmetros não deveria mudar")
    verificar(mock.chamadas() == [], "não deveria chamar o Supabase sem parâmetros")
    await asyncio.sleep(0.55)
    await amb.screenshot(pagina, "confirmado-05-sem-link-desktop")
    await conferir_contraste(pagina, "sem link")

    # Recarregar sem parâmetros continua pedindo um novo link (não inventa confirmação).
    await pagina.reload(wait_until="domcontentloaded")
    await esperar_estado(pagina, "invalido")
    verificar(await titulo_visivel(pagina) == ("titulo-invalido", "Link de confirmação não encontrado"), "recarga sem link")
    verificar(mock.chamadas() == [], "recarregar sem link não deveria chamar o Supabase")


@caso("token_hash_tipos_signup_e_omitido")
async def caso_tipos(amb: Ambiente):
    mock = MockSupabase()
    token_a = "tok_signup_Confirmacao_0123456789abcdef"
    token_b = "tok_omitido_Confirmacao_0123456789abcdef"
    mock.usuario("ana@exemplo.com", confirmado=False)
    mock.adicionar_token(token_a, "ana@exemplo.com")
    mock.usuario("bia@exemplo.com", confirmado=False)
    mock.adicionar_token(token_b, "bia@exemplo.com")
    contexto = await amb.novo_contexto(mock)

    pagina = await amb.nova_pagina(contexto)
    await pagina.goto(amb.url(f"?token_hash={token_a}&type=signup"), wait_until="domcontentloaded")
    await esperar_estado(pagina, "confirmado")
    verificar(await texto(pagina, "#email-confirmado") == "ana@exemplo.com", "e-mail da ana")
    verificar(await estado_cartao(pagina) == "confirmado", "confirmação com type=signup")
    await pagina.close()

    pagina = await amb.nova_pagina(contexto)
    await pagina.goto(amb.url(f"?token_hash={token_b}"), wait_until="domcontentloaded")
    await esperar_estado(pagina, "confirmado")
    verificar(await texto(pagina, "#email-confirmado") == "bia@exemplo.com", "e-mail da bia")
    conferir_url_limpa(pagina, amb.url())

    corpos = [r["corpo"] for r in mock.chamadas("/auth/v1/verify")]
    verificar(corpos == [
        {"type": "signup", "token_hash": token_a},
        {"type": "email", "token_hash": token_b},
    ], f"tipos enviados ao Supabase inesperados: {corpos!r}")


# ---------------------------------------------------------------------------
# Fluxo padrão do Supabase: tokens no # da URL
# ---------------------------------------------------------------------------

@caso("fragmento_sucesso_e_reabertura_ja_confirmado_com_email")
async def caso_fragmento(amb: Ambiente):
    mock = MockSupabase()
    email = "ana@exemplo.com"
    mock.adicionar_sessao("sessao-ana-1", email, confirmado=True)
    mock.adicionar_sessao("sessao-ana-2", email, confirmado=True)
    contexto = await amb.novo_contexto(mock)

    pagina = await amb.nova_pagina(contexto)
    await pagina.goto(
        amb.url("#access_token=sessao-ana-1&refresh_token=refresh-ana-1&expires_in=3600&token_type=bearer&type=signup"),
        wait_until="domcontentloaded")
    await esperar_estado(pagina, "confirmado")
    verificar(await titulo_visivel(pagina) == ("titulo-confirmado", "E-mail confirmado com sucesso!"), "título do fluxo padrão")
    verificar(await texto(pagina, "#email-confirmado") == email, "e-mail no fluxo padrão")
    conferir_url_limpa(pagina, amb.url(), "após tokens no #")
    verificar("sessao-ana" not in pagina.url and "access_token" not in pagina.url, "tokens não podem sobrar na URL")
    verificar(await foco(pagina) == "titulo-confirmado", "foco no título do fluxo padrão")

    users = mock.chamadas("/auth/v1/user")
    verificar(len(users) == 1 and users[0]["metodo"] == "GET", "deveria conferir a sessão com GET /auth/v1/user")
    verificar(users[0]["authorization"] == "Bearer sessao-ana-1", f"token enviado ao /user: {users[0]['authorization']!r}")
    verificar(users[0]["apikey"] == CHAVE_PUBLICA, "/user sem a chave publishable")
    verificar(mock.chamadas("/auth/v1/verify") == [], "fluxo com tokens no # não deve chamar /verify")
    await aguardar_ate(lambda: _existe_logout(mock), 4, "logout da sessão temporária")
    verificar(mock.chamadas("/auth/v1/logout")[0]["authorization"] == "Bearer sessao-ana-1", "logout do fluxo padrão")
    await aguardar_ate(lambda: "sessao-ana-1" not in mock.sessoes, 4, "sessão temporária revogada")

    armazenamento = await pagina.evaluate(
        "() => ({ local: Object.entries(localStorage), sessao: Object.entries(sessionStorage) })")
    marca = json.loads(armazenamento["local"][0][1])
    verificar(marca["usuarioId"] == mock.usuarios[email]["id"] and marca["chave"] == "",
              f"marca do fluxo padrão inesperada: {marca!r}")
    bruto = json.dumps(armazenamento, ensure_ascii=False)
    for segredo in ("sessao-ana", "refresh-ana", email):
        verificar(segredo not in bruto, f"segredo {segredo!r} não pode ser guardado no navegador")
    verificar(await visivel(pagina, "#redirecionar-aviso"), "aviso de redirecionamento no fluxo padrão")
    await asyncio.sleep(1.3)
    await amb.screenshot(pagina, "confirmado-06-sucesso-fragmento-desktop")
    await pagina.close()

    # O mesmo link abrindo de novo (em outra aba do mesmo navegador): a sessão é
    # confirmada de novo e o e-mail já confirmado é identificado pela marca local.
    segundo_token = "sessao-ana-2"
    pagina2 = await amb.nova_pagina(contexto)
    await pagina2.goto(amb.url(f"#access_token={segundo_token}&refresh_token=refresh-ana-2&type=signup"),
                       wait_until="domcontentloaded")
    await esperar_estado(pagina2, "ja-confirmado")
    verificar(await titulo_visivel(pagina2) == ("titulo-ja-confirmado", "Seu e-mail já está confirmado"), "título de já confirmado")
    verificar(await visivel(pagina2, "#chip-email-ja"), "e-mail já confirmado deveria ser identificado")
    verificar(await texto(pagina2, "#email-ja-confirmado") == email, "e-mail identificado em já confirmado")
    verificar(not await visivel(pagina2, "#estado-confirmado"), "não deveria mostrar sucesso novo")
    verificar(not await visivel(pagina2, "#redirecionar-aviso"), "já confirmado não deve redirecionar sozinho")
    conferir_url_limpa(pagina2, amb.url())
    await aguardar_ate(lambda: "sessao-ana-2" not in mock.sessoes, 4, "sessão temporária revogada (2)")
    await asyncio.sleep(1.5)
    verificar(pagina2.url == amb.url(), "já confirmado não pode redirecionar")
    verificar(len(mock.chamadas("/auth/v1/user")) == 2, "deveria ter conferido as duas sessões")


@caso("fragmento_usuario_ainda_nao_confirmado_e_retry")
async def caso_fragmento_nao_confirmado(amb: Ambiente):
    mock = MockSupabase()
    email = "bia@exemplo.com"
    mock.adicionar_sessao("sessao-bia-1", email, confirmado=False)
    contexto = await amb.novo_contexto(mock)
    pagina = await amb.nova_pagina(contexto)
    await pagina.goto(amb.url("#access_token=sessao-bia-1&refresh_token=refresh-bia&type=signup"),
                      wait_until="domcontentloaded")
    await esperar_estado(pagina, "erro")
    verificar(await titulo_visivel(pagina) == ("titulo-erro", "A confirmação ainda não foi concluída"),
              "título quando o usuário ainda não está confirmado")
    corpo = await corpo_texto(pagina)
    verificar("ainda não marcou seu e-mail como confirmado" in corpo, "orientação quando ainda não confirmado")
    verificar(await visivel(pagina, "#btn-tentar") and await visivel(pagina, "#bloco-reenvio"),
              "tentar novamente e reenvio deveriam aparecer")
    verificar(await foco(pagina) == "titulo-erro", "foco no título de erro")
    conferir_url_limpa(pagina, amb.url())
    verificar(not await visivel(pagina, "#estado-confirmado"), "não pode mostrar sucesso sem confirmação")
    await asyncio.sleep(0.4)
    verificar(mock.chamadas("/auth/v1/logout") == [], "não deveria encerrar sessão sem confirmação")
    await sem_detalhes_tecnicos(pagina, ["email_confirmed_at", "confirmed_at", "bad_jwt", "403"])
    await asyncio.sleep(0.55)
    await amb.screenshot(pagina, "confirmado-07-erro-nao-confirmado-desktop")
    await conferir_contraste(pagina, "erro na confirmação")

    # O e-mail é confirmado (ex.: pelo próprio link) e a pessoa tenta de novo.
    mock.confirmar(email)
    await pagina.click("#btn-tentar")
    await esperar_estado(pagina, "confirmado")
    verificar(await texto(pagina, "#email-confirmado") == email, "e-mail após retry")
    await aguardar_ate(lambda: "sessao-bia-1" not in mock.sessoes, 4, "logout após confirmação no retry")
    users = mock.chamadas("/auth/v1/user")
    verificar(len(users) == 2 and all(u["authorization"] == "Bearer sessao-bia-1" for u in users),
              "retry deveria conferir a mesma sessão de novo")
    verificar(mock.chamadas("/auth/v1/verify") == [], "fluxo por sessão não deve chamar /verify")


@caso("verify_confere_usuario_quando_necessario")
async def caso_verify_confere_usuario(amb: Ambiente):
    # A) /verify responde 200 com usuário sem confirmação e access_token:
    #    a página confere em /user antes de mostrar sucesso.
    mock = MockSupabase()
    email = "carla@exemplo.com"
    mock.usuario(email, confirmado=True)
    mock.adicionar_token(TOKEN, email)
    mock.adicionar_sessao("sessao-temp-carla", email, confirmado=True)

    def verify_sem_confirmacao(_request, _corpo):
        usuario = mock.publico(email, confirmado=False)
        return 200, {
            "access_token": "sessao-temp-carla", "token_type": "bearer", "expires_in": 3600,
            "refresh_token": "refresh-carla", "user": usuario,
        }

    mock.overrides["verify"].append(verify_sem_confirmacao)
    contexto = await amb.novo_contexto(mock)
    pagina = await amb.nova_pagina(contexto)
    await pagina.goto(amb.url(f"?token_hash={TOKEN}&type=email"), wait_until="domcontentloaded")
    await esperar_estado(pagina, "confirmado")
    verificar(await texto(pagina, "#email-confirmado") == email, "e-mail confirmado após conferir /user")
    users = mock.chamadas("/auth/v1/user")
    verificar(len(users) == 1 and users[0]["authorization"] == "Bearer sessao-temp-carla",
              f"deveria conferir o access_token devolvido pelo /verify: {users!r}")
    await aguardar_ate(lambda: "sessao-temp-carla" not in mock.sessoes, 4, "logout da sessão conferida em /user")
    await pagina.close()

    # B) /verify responde 200 com usuário sem confirmação e sem access_token:
    #    erro amigável, sem chamar /user; tentar de novo faz a verificação normal.
    mock_b = MockSupabase()
    email_b = "diego@exemplo.com"
    mock_b.usuario(email_b, confirmado=False)
    mock_b.adicionar_token(TOKEN, email_b)
    mock_b.overrides["verify"].append(lambda _r, _c: (200, {"user": mock_b.publico(email_b, confirmado=False)}))
    contexto_b = await amb.novo_contexto(mock_b)
    pagina_b = await amb.nova_pagina(contexto_b)
    await pagina_b.goto(amb.url(f"?token_hash={TOKEN}&type=email"), wait_until="domcontentloaded")
    await esperar_estado(pagina_b, "erro")
    verificar(await titulo_visivel(pagina_b) == ("titulo-erro", "A confirmação ainda não foi concluída"), "título sem confirmação")
    verificar(mock_b.chamadas("/auth/v1/user") == [], "/user não deveria ser chamado sem access_token")
    verificar(not await visivel(pagina_b, "#estado-confirmado"), "sucesso não pode aparecer antes de confirmar")
    await pagina_b.click("#btn-tentar")
    await esperar_estado(pagina_b, "confirmado")
    verificar(await texto(pagina_b, "#email-confirmado") == email_b, "e-mail após retry de verificação")
    verificar(len(mock_b.chamadas("/auth/v1/verify")) == 2, "retry deveria chamar /verify de novo")
    verificar(mock_b.chamadas("/auth/v1/user") == [], "/user não deveria ser chamado no fluxo com token_hash")
    conferir_url_limpa(pagina_b, amb.url())


@caso("verify_falhas_servidor_taxa_generica_rede_e_retry")
async def caso_verify_falhas(amb: Ambiente):
    mock = MockSupabase()
    email = "eva@exemplo.com"
    mock.usuario(email, confirmado=False)
    mock.adicionar_token(TOKEN, email)
    fila = mock.overrides["verify"]
    fila.append((500, {"code": 500, "error_code": "unexpected_failure", "msg": "Internal server error"}))
    fila.append((429, {"code": 429, "error_code": "over_request_rate_limit", "msg": "Request rate limit reached"}))
    fila.append((418, {"code": 418, "error_code": "teapot", "msg": "detalhe interno"}))
    fila.append("abort")
    contexto = await amb.novo_contexto(mock)
    pagina = await amb.nova_pagina(contexto)
    await pagina.goto(amb.url(f"?token_hash={TOKEN}&type=email"), wait_until="domcontentloaded")

    # 1) Erro 500 do servidor: mensagem amigável, sem detalhes técnicos.
    await esperar_estado(pagina, "erro")
    await esperar_texto(pagina, "#titulo-erro", "Não foi possível confirmar agora")
    corpo = normalizar_quebras(await corpo_texto(pagina))
    verificar("servidor de confirmação não respondeu como esperado" in corpo and "Sua conta continua como estava" in corpo,
              f"texto de erro de servidor inesperado: {corpo[:200]!r}")
    verificar(await visivel(pagina, "#btn-tentar") and await visivel(pagina, "#bloco-reenvio"), "retry e reenvio no erro 500")
    verificar(await estado_cartao(pagina) == "erro" and await pagina.get_attribute("#cartao", "aria-busy") == "false",
              "estado do cartão no erro")
    verificar(await foco(pagina) == "titulo-erro", "foco no título de erro (500)")
    conferir_url_limpa(pagina, amb.url(), "após erro 500")
    await sem_detalhes_tecnicos(pagina, ["500", "unexpected_failure", "internal server error", "supabase"])
    await asyncio.sleep(0.55)
    await amb.screenshot(pagina, "confirmado-08-erro-servidor-desktop")
    await conferir_contraste(pagina, "erro de servidor")

    # 2) Limite de requisições (429).
    await pagina.click("#btn-tentar")
    await esperar_estado(pagina, "erro")
    await esperar_texto(pagina, "#titulo-erro", "Aguarde um pouco para tentar de novo")
    corpo = normalizar_quebras(await corpo_texto(pagina))
    verificar("Muitas tentativas seguidas" in corpo, "texto de limite de requisições")
    verificar(await visivel(pagina, "#btn-tentar"), "retry no erro 429")
    await sem_detalhes_tecnicos(pagina, ["429", "over_request_rate_limit", "rate limit"])

    # 3) Resposta inesperada (418): erro genérico, sem vazar o código.
    await pagina.click("#btn-tentar")
    await esperar_estado(pagina, "erro")
    await esperar_texto(pagina, "#titulo-erro", "Não foi possível confirmar agora")
    corpo = normalizar_quebras(await corpo_texto(pagina))
    verificar("Algo inesperado aconteceu" in corpo, "texto de erro genérico")
    await sem_detalhes_tecnicos(pagina, ["418", "teapot", "detalhe interno"])

    # 4) Sem rede: mensagem de conexão e retry preservando o link em memória.
    await pagina.click("#btn-tentar")
    await esperar_estado(pagina, "erro")
    await aguardar_ate(lambda: _contem(pagina, "#texto-erro", "Parece que a internet oscilou"), 6,
                       "mensagem de falha de rede")
    corpo = normalizar_quebras(await corpo_texto(pagina))
    verificar("Confira sua conexão e tente novamente" in corpo, "orientação de falha de rede")
    await sem_detalhes_tecnicos(pagina, ["err_failed", "failed to fetch", "typeerror"])
    conferir_url_limpa(pagina, amb.url(), "após falha de rede")
    await asyncio.sleep(0.55)
    await amb.screenshot(pagina, "confirmado-09-erro-rede-desktop")

    # 5) Tentar de novo funciona: o token foi mantido só na memória da página.
    await pagina.click("#btn-tentar")
    await esperar_estado(pagina, "confirmado")
    verificar(await texto(pagina, "#email-confirmado") == email, "e-mail após sucesso no retry")
    verificar(await foco(pagina) == "titulo-confirmado", "foco no título de sucesso")
    verifies = mock.chamadas("/auth/v1/verify")
    verificar(len(verifies) == 5, f"deveria ter tentado 5 vezes; tentou {len(verifies)}")
    for req in verifies:
        verificar(req["corpo"] == {"type": "email", "token_hash": TOKEN}, f"corpo inesperado no retry: {req['corpo']!r}")
        verificar(req["apikey"] == CHAVE_PUBLICA, "retry sem a chave publishable")
    await aguardar_ate(lambda: _existe_logout(mock), 4, "logout após o sucesso no retry")
    await pagina.close()


async def _contem(pagina, seletor: str, trecho: str) -> bool:
    return trecho in await texto(pagina, seletor)


@caso("erros_redirecionamento_supabase")
async def caso_erros_redirecionamento(amb: Ambiente):
    mock = MockSupabase()
    contexto = await amb.novo_contexto(mock)
    pagina = await amb.nova_pagina(contexto)

    # Link expirado devolvido pelo Supabase no # (modelo padrão).
    await pagina.goto(
        amb.url("#error=access_denied&error_code=otp_expired&error_description=Email+link+is+invalid+or+has+expired"),
        wait_until="domcontentloaded")
    await esperar_estado(pagina, "invalido")
    verificar(await titulo_visivel(pagina) == ("titulo-invalido", "Link inválido ou expirado"), "título de link expirado")
    corpo = await corpo_texto(pagina)
    verificar("expirou ou já foi usado" in corpo and "Se você já confirmou seu e-mail" in corpo, "orientação de link expirado")
    verificar(await visivel(pagina, "#bloco-reenvio"), "reenvio depois de link expirado")
    conferir_url_limpa(pagina, amb.url())
    await sem_detalhes_tecnicos(pagina, ["access_denied", "otp_expired", "error_description", "email link is invalid", "supabase"])
    verificar(mock.chamadas() == [], "erro de link não deve chamar o Supabase")

    # Erro desconhecido: mensagem neutra, sem detalhes e sem botão de repetir.
    await pagina.goto(
        amb.url("?error=server_error&error_code=unexpected_failure&error_description=Database+error+saving+new+user"),
        wait_until="domcontentloaded")
    await esperar_estado(pagina, "erro")
    verificar(await titulo_visivel(pagina) == ("titulo-erro", "Não foi possível confirmar agora"), "título de erro desconhecido")
    corpo = normalizar_quebras(await corpo_texto(pagina))
    verificar("Algo inesperado aconteceu" in corpo and "Sua conta continua como estava" in corpo, "texto de erro desconhecido")
    verificar(not await visivel(pagina, "#btn-tentar"), "erro devolvido pelo redirecionamento não tem o que repetir na página")
    verificar(await visivel(pagina, "#bloco-reenvio"), "reenvio deveria aparecer no erro desconhecido")
    verificar(await foco(pagina) == "titulo-erro", "foco no título do erro desconhecido")
    conferir_url_limpa(pagina, amb.url())
    await sem_detalhes_tecnicos(pagina, ["server_error", "unexpected_failure", "database error", "error_description", "supabase"])

    # Só error_code no #, sem error: ainda é reconhecido como link expirado.
    await pagina.goto("about:blank")
    await pagina.goto(amb.url("#error_code=otp_expired"), wait_until="domcontentloaded")
    await esperar_estado(pagina, "invalido")
    verificar(await titulo_visivel(pagina) == ("titulo-invalido", "Link inválido ou expirado"), "error_code sozinho")
    conferir_url_limpa(pagina, amb.url())

    verificar(mock.chamadas() == [], "erros no redirecionamento não devem chamar o Supabase")


@caso("fragmento_token_invalido_e_erro_de_servidor_com_retry")
async def caso_fragmento_invalido(amb: Ambiente):
    mock = MockSupabase()
    mock.adicionar_sessao("sessao-ana-1", "ana@exemplo.com", confirmado=True)
    contexto = await amb.novo_contexto(mock)
    pagina = await amb.nova_pagina(contexto)

    token_invalido = "token-que-nao-existe-123"
    await pagina.goto(amb.url(f"#access_token={token_invalido}&refresh_token=r&type=signup"), wait_until="domcontentloaded")
    await esperar_estado(pagina, "invalido")
    verificar(await titulo_visivel(pagina) == ("titulo-invalido", "Link inválido ou expirado"),
              "sessão inválida deveria virar link inválido (o # não é confiado)")
    corpo = normalizar_quebras(await corpo_texto(pagina))
    verificar("expirou ou já foi usado" in corpo, "orientação de link inválido no fluxo por sessão")
    verificar(await visivel(pagina, "#bloco-reenvio"), "reenvio no fluxo por sessão inválido")
    verificar(await foco(pagina) == "titulo-invalido", "foco no título de inválido (fragmento)")
    conferir_url_limpa(pagina, amb.url())
    await sem_detalhes_tecnicos(pagina, ["bad_jwt", "jwt", token_invalido, "403", "supabase"])
    users = mock.chamadas("/auth/v1/user")
    verificar(len(users) == 1 and users[0]["authorization"] == f"Bearer {token_invalido}",
              f"/user deveria ter sido chamado com o token do #: {users!r}")
    verificar(mock.chamadas("/auth/v1/verify") == [], "não deveria chamar /verify com tokens do #")
    verificar(not await visivel(pagina, "#estado-confirmado"), "não pode mostrar sucesso com sessão inválida")
    await asyncio.sleep(0.55)
    await amb.screenshot(pagina, "confirmado-10-fragmento-invalido-desktop")

    # Erro 500 ao conferir a sessão: erro amigável, retry e depois sucesso.
    mock.overrides["user"].append((500, {"code": 500, "error_code": "unexpected_failure", "msg": "Internal error"}))
    await pagina.goto("about:blank")
    await pagina.goto(amb.url("#access_token=sessao-ana-1&refresh_token=r2&type=signup"), wait_until="domcontentloaded")
    await esperar_estado(pagina, "erro")
    verificar(await titulo_visivel(pagina) == ("titulo-erro", "Não foi possível confirmar agora"), "título de erro 500 em /user")
    verificar("servidor de confirmação não respondeu como esperado" in normalizar_quebras(await corpo_texto(pagina)),
              "texto de erro de servidor em /user")
    verificar(await visivel(pagina, "#btn-tentar"), "retry deveria aparecer no erro 500 em /user")
    await sem_detalhes_tecnicos(pagina, ["500", "unexpected_failure", "internal error"])
    conferir_url_limpa(pagina, amb.url())

    await pagina.click("#btn-tentar")
    await esperar_estado(pagina, "confirmado")
    verificar(await texto(pagina, "#email-confirmado") == "ana@exemplo.com", "e-mail após retry em /user")
    users = mock.chamadas("/auth/v1/user")
    verificar(len(users) == 3, f"deveria ter chamado /user 3 vezes; chamou {len(users)}")
    verificar(users[1]["authorization"] == users[2]["authorization"] == "Bearer sessao-ana-1",
              "retry deveria usar a mesma sessão em memória")
    await aguardar_ate(lambda: "sessao-ana-1" not in mock.sessoes, 4, "logout após retry em /user")


@caso("reenvio_formulario_validacao_e_respostas")
async def caso_reenvio(amb: Ambiente):
    mock = MockSupabase()
    email = "maria@exemplo.com"
    mock.usuario(email, confirmado=False)
    token_ruim = "tok_inexistente_0123456789abcdef"
    contexto = await amb.novo_contexto(mock)
    pagina = await amb.nova_pagina(contexto)
    await pagina.goto(amb.url(f"?token_hash={token_ruim}&type=email"), wait_until="domcontentloaded")
    await esperar_estado(pagina, "invalido")
    verificar(await visivel(pagina, "#bloco-reenvio"), "bloco de reenvio deveria estar visível")
    verificar(await pagina.get_attribute("#status-reenvio", "role") == "status"
              and await pagina.get_attribute("#status-reenvio", "aria-live") == "polite",
              "status do reenvio deveria ser uma região viva educada")
    verificar(await pagina.get_by_label("Seu e-mail", exact=True).count() == 1, "campo de e-mail sem rótulo associado")

    async def resend_qtd() -> int:
        return len(mock.chamadas("/auth/v1/resend"))

    # 1) Envio vazio e e-mail sem formato válido: validação local, sem requisição.
    await pagina.click("#btn-reenvio")
    await esperar_texto(pagina, "#status-reenvio", "Digite um e-mail válido, como voce@exemplo.com.")
    verificar("erro" in (await pagina.get_attribute("#status-reenvio", "class") or ""), "status de e-mail inválido")
    verificar(await foco(pagina) == "email-reenvio", "foco deveria voltar para o campo de e-mail")
    await pagina.fill("#email-reenvio", "maria")
    await pagina.click("#btn-reenvio")
    await asyncio.sleep(0.2)
    verificar("Digite um e-mail válido" in await texto(pagina, "#status-reenvio"), "validação de e-mail sem @")
    verificar(await resend_qtd() == 0, "e-mail inválido não pode chamar /resend")
    verificar(not await pagina.is_disabled("#btn-reenvio"), "botão de reenvio deveria seguir habilitado")

    async def enviar(texto_esperado: str, classe: str, n: int) -> None:
        await pagina.fill("#email-reenvio", email)
        await pagina.click("#btn-reenvio")

        async def pronto():
            atual = await texto(pagina, "#status-reenvio")
            classes = (await pagina.get_attribute("#status-reenvio", "class") or "").split()
            return (await resend_qtd() == n and atual == texto_esperado and classe in classes
                    and not await pagina.is_disabled("#btn-reenvio")
                    and await texto(pagina, "#btn-reenvio") == "Enviar novo link")

        await aguardar_ate(pronto, 5, f"resposta do reenvio #{n} ({classe})")

    msg_ok = ("Se este e-mail estiver cadastrado e ainda não tiver sido confirmado, o novo link chegará em alguns instantes. "
              "Confira também a caixa de spam.")
    msg_ja = ("Se este e-mail estiver cadastrado e ainda não tiver sido confirmado, o novo link chegará em alguns instantes. "
              "Se a conta já estiver confirmada, é só entrar na Integra.")
    msg_erro_geral = "Não foi possível pedir um novo link agora. Tente novamente em alguns minutos."
    msg_email = "Digite um e-mail válido, como voce@exemplo.com."
    msg_taxa = "Muitos pedidos seguidos. Aguarde alguns minutos e tente novamente."
    msg_taxa_emails = (
        "Muitos e-mails foram enviados em pouco tempo. Aguarde um pouco (pode levar até uma hora) e tente novamente."
    )
    msg_nao_autorizado = "Não foi possível enviar o e-mail para este endereço. Fale com quem cuida da Integra."
    msg_rede = "Não foi possível conectar ao servidor. Verifique sua internet e tente novamente."

    # 2) 200: mensagem neutra de sucesso e campo limpo.
    mock.overrides["resend"].append((200, {}))
    await enviar(msg_ok, "sucesso", 1)
    verificar(await pagina.input_value("#email-reenvio") == "", "campo deveria ser limpo após o envio")
    verificar(await pagina.get_attribute("#status-reenvio", "role") == "status", "status deveria manter o papel")

    # 3) 429 de limite de e-mails: orienta a aguardar o limite do Supabase.
    mock.overrides["resend"].append((429, {"code": 429, "error_code": "over_email_send_rate_limit", "msg": "Email rate limit exceeded"}))
    await enviar(msg_taxa_emails, "erro", 2)

    # 4) 429 de limite de requisições: mensagem diferente do limite de e-mails.
    mock.overrides["resend"].append((429, {"code": 429, "error_code": "over_request_rate_limit", "msg": "Request rate limit reached"}))
    await enviar(msg_taxa, "erro", 3)

    # 5) 400 de e-mail não autorizado no envio padrão do Supabase.
    mock.overrides["resend"].append((400, {"code": 400, "error_code": "email_address_not_authorized", "msg": "Email address not authorized"}))
    await enviar(msg_nao_autorizado, "erro", 4)

    # 6) 500: falha do servidor.
    mock.overrides["resend"].append((500, {"code": 500, "error_code": "unexpected_failure", "msg": "Internal error"}))
    await enviar(msg_erro_geral, "erro", 5)

    # 7) Falha de rede.
    mock.overrides["resend"].append("abort")
    await enviar(msg_rede, "erro", 6)

    # 8) 400 de e-mail inválido devolvido pelo servidor.
    mock.overrides["resend"].append((400, {"code": 400, "error_code": "email_address_invalid", "msg": "Email address is invalid"}))
    await enviar(msg_email, "erro", 7)

    # 9) 400 de conta já confirmada: mensagem neutra orientando a entrar.
    mock.overrides["resend"].append((400, {"code": 400, "error_code": "user_already_confirmed", "msg": "User already confirmed"}))
    await enviar(msg_ja, "sucesso", 8)

    # 10) 400 de recurso desligado: mensagem genérica (não acusa e-mail inválido).
    mock.overrides["resend"].append((400, {"code": 400, "error_code": "signup_disabled", "msg": "Signups not allowed for this instance"}))
    await enviar(msg_erro_geral, "erro", 9)

    # 11) 422 de validação: pede e-mail válido.
    mock.overrides["resend"].append((422, {"code": 422, "error_code": "validation_failed", "msg": "Invalid email address"}))
    await enviar(msg_email, "erro", 10)

    requests = mock.chamadas("/auth/v1/resend")
    verificar(len(requests) == 10, f"deveria haver 10 chamadas de reenvio: {len(requests)}")
    for req in requests:
        verificar(req["metodo"] == "POST", "reenvio deveria ser POST")
        verificar(req["corpo"] == {"type": "signup", "email": email}, f"corpo do reenvio inesperado: {req['corpo']!r}")
        verificar(req["consulta"].get("redirect_to") == [amb.url()],
                  f"redirect_to do reenvio deveria ser a página limpa: {req['consulta']!r}")
        verificar(req["apikey"] == CHAVE_PUBLICA, "reenvio sem a chave publishable")
    await sem_detalhes_tecnicos(pagina, [
        "over_email_send_rate_limit", "over_request_rate_limit", "email rate limit", "email_address_not_authorized",
        "email address not authorized", "internal error", "email_address_invalid", "user_already_confirmed",
        "signup_disabled", "validation_failed", "failed to fetch", "supabase",
    ])
    conferir_url_limpa(pagina, amb.url())
    # O endereço enviado no redirect_to precisa ser o mesmo cadastrado em Redirect URLs.
    verificar(amb.url().replace(amb.base_url, "https://elensouzaeas-lgtm.github.io/projeto_extensionista") == PAGINA_PROD,
              "URL local não corresponde à URL de produção esperada")


@caso("acessibilidade_movimento_reduzido_foco_e_contraste")
async def caso_acessibilidade(amb: Ambiente):
    mock = MockSupabase()
    email = "maria@exemplo.com"
    mock.usuario(email, confirmado=False)
    mock.adicionar_token(TOKEN, email)
    mock.segurar_verify = True
    contexto = await amb.novo_contexto(mock, reduced_motion="reduce")
    pagina = await amb.nova_pagina(contexto)
    await pagina.goto(amb.url(f"?token_hash={TOKEN}&type=email"), wait_until="domcontentloaded")
    await esperar_estado(pagina, "verificando")
    await asyncio.wait_for(mock.verify_iniciado.wait(), 5)

    verificar(await pagina.get_attribute("html", "lang") == "pt-BR", "idioma da página deveria ser pt-BR")
    verificar(await titulo_visivel(pagina) == ("titulo-verificando", "Estamos verificando seu e-mail..."), "um único h1 visível")
    anim_aro = await pagina.evaluate("getComputedStyle(document.querySelector('.medalha-verificando .aro')).animationName")
    verificar(anim_aro == "none", f"com movimento reduzido o aro não deveria girar: {anim_aro!r}")

    mock.liberar_verify.set()
    await esperar_estado(pagina, "confirmado")

    # Movimento reduzido: animações e transições praticamente instantâneas, barra escondida.
    duracoes = await pagina.evaluate(r"""
    (seletores) => {
      function ms(valor) {
        return Math.max.apply(null, String(valor).split(",").map((v) => {
          v = v.trim();
          return v.endsWith("ms") ? parseFloat(v) : parseFloat(v) * 1000;
        }));
      }
      return seletores.map((sel) => {
        const el = document.querySelector(sel);
        const st = getComputedStyle(el);
        return { sel, animacao: ms(st.animationDuration), transicao: ms(st.transitionDuration) };
      });
    }
    """, [".estado-confirmado", ".estado-confirmado .anel", ".estado-confirmado .marca-check",
          ".estado-confirmado .pulso", ".botao.primario"])
    for item in duracoes:
        verificar(item["animacao"] <= 1 and item["transicao"] <= 1,
                  f"duração não reduzida em {item['sel']}: {item!r}")
    exibicao_barra = await pagina.evaluate("getComputedStyle(document.getElementById('barra-redirecionar')).display")
    verificar(exibicao_barra == "none", f"barra de redirecionamento deveria sumir com movimento reduzido: {exibicao_barra!r}")
    aviso = await texto(pagina, "#redirecionar-aviso")
    verificar("15 segundos" in aviso and await visivel(pagina, "#ficar-pagina"), "aviso e botão de ficar continuam disponíveis")
    verificar(await visivel(pagina, "#continuar-confirmado"), "botão continuar visível")
    await conferir_contraste(pagina, "sucesso (movimento reduzido)")
    medidas = await conferir_alvos_toque(pagina, "sucesso (movimento reduzido)")
    ids = {m["id"]: m["altura"] for m in medidas}
    verificar(ids.get("continuar-confirmado", 0) >= 44 and ids.get("ficar-pagina", 0) >= 44,
              f"botões principais deveriam ter pelo menos 44 px de altura: {medidas!r}")

    # Foco visível ao navegar com Tab: botão continuar e depois ficar nesta página.
    verificar(await foco(pagina) == "titulo-confirmado", "foco inicial no título de sucesso")
    await conferir_sem_rolagem_e_foco_visivel(pagina, "continuar-confirmado")
    await conferir_sem_rolagem_e_foco_visivel(pagina, "ficar-pagina")

    # Ícones decorativos ficam escondidos de leitores de tela; selos têm texto próprio.
    svgs_sem_ocultar = await pagina.evaluate(
        "Array.from(document.querySelectorAll('svg')).filter(s => !s.closest('[aria-hidden=\"true\"]') && s.getAttribute('aria-hidden') !== 'true' && !s.querySelector('title')).map(s => s.getAttribute('class'))")
    verificar(svgs_sem_ocultar == [], f"SVGs decorativos sem aria-hidden: {svgs_sem_ocultar!r}")

    # Clicar em ficar cancela o redirecionamento; o botão continuar funciona com Enter.
    await pagina.click("#ficar-pagina")
    await asyncio.sleep(0.3)
    await pagina.focus("#continuar-confirmado")
    await pagina.keyboard.press("Enter")
    await pagina.wait_for_url(re.compile(r"/gerenciador/boas-vindas\.html$"), timeout=8000)
    verificar(pagina.url == amb.base_url + BOAS_VINDAS, "Enter no botão continuar deveria abrir boas-vindas")


@caso("layout_mobile_320_estados_e_alvos_de_toque")
async def caso_mobile(amb: Ambiente):
    mock = MockSupabase()
    email_longo = "maria.aparecida.dos.santos.almeida@exemplo-muito-comprido.com.br"
    mock.usuario(email_longo, confirmado=False)
    mock.adicionar_token(TOKEN, email_longo)
    mock.segurar_verify = True
    opcoes_mobile = {"viewport": {"width": 390, "height": 844}, "device_scale_factor": 2, "is_mobile": True, "has_touch": True}
    contexto = await amb.novo_contexto(mock, **opcoes_mobile)
    pagina = await amb.nova_pagina(contexto)
    await pagina.goto(amb.url(f"?token_hash={TOKEN}&type=email"), wait_until="domcontentloaded")
    await esperar_estado(pagina, "verificando")
    await asyncio.wait_for(mock.verify_iniciado.wait(), 5)
    await conferir_sem_overflow(pagina, "verificando (390 px)")
    await amb.screenshot(pagina, "confirmado-11-verificando-mobile")

    mock.liberar_verify.set()
    await esperar_estado(pagina, "confirmado")
    verificar(await texto(pagina, "#email-confirmado") == email_longo, "e-mail longo deveria aparecer inteiro")
    chips = await pagina.evaluate(r"""
    () => {
      const c = document.getElementById("chip-email-confirmado").getBoundingClientRect();
      const k = document.getElementById("cartao").getBoundingClientRect();
      return { chipEsq: c.left, chipDir: c.right, cartaoEsq: k.left, cartaoDir: k.right, altura: c.height };
    }
    """)
    verificar(chips["chipEsq"] >= chips["cartaoEsq"] and chips["chipDir"] <= chips["cartaoDir"] + 1,
              f"chip de e-mail vazou do cartão: {chips!r}")
    await conferir_sem_overflow(pagina, "sucesso (390 px)")
    await conferir_contraste(pagina, "sucesso (mobile)")
    await conferir_alvos_toque(pagina, "sucesso (390 px)")
    await asyncio.sleep(1.3)
    await amb.screenshot(pagina, "confirmado-12-sucesso-mobile")

    # Tela estreita (320 px): nada de rolagem horizontal; botões continuam inteiros.
    await pagina.set_viewport_size({"width": 320, "height": 640})
    await asyncio.sleep(0.25)
    await conferir_sem_overflow(pagina, "sucesso (320 px)")
    await conferir_alvos_toque(pagina, "sucesso (320 px)")
    await amb.screenshot(pagina, "confirmado-13-sucesso-320")
    await pagina.click("#ficar-pagina")
    await asyncio.sleep(0.2)

    # Link inválido no celular, com formulário de novo link.
    contexto2 = await amb.novo_contexto(mock, **opcoes_mobile)
    pagina2 = await amb.nova_pagina(contexto2)
    await pagina2.goto(amb.url("?token_hash=tok_invalido_0123456789abcdef&type=email"), wait_until="domcontentloaded")
    await esperar_estado(pagina2, "invalido")
    verificar(await visivel(pagina2, "#bloco-reenvio"), "reenvio deveria aparecer no celular")
    await conferir_sem_overflow(pagina2, "link inválido (390 px)")
    await conferir_contraste(pagina2, "link inválido (mobile)")
    await conferir_alvos_toque(pagina2, "link inválido (390 px)")
    await asyncio.sleep(0.55)
    await amb.screenshot(pagina2, "confirmado-14-invalido-mobile")

    # Erro de servidor no celular, com botão de tentar novamente e reenvio.
    mock.overrides["verify"].append((500, {"code": 500, "error_code": "unexpected_failure", "msg": "Internal error"}))
    contexto3 = await amb.novo_contexto(mock, **opcoes_mobile)
    pagina3 = await amb.nova_pagina(contexto3)
    await pagina3.goto(amb.url("?token_hash=tok_erro_0123456789abcdefghij&type=email"), wait_until="domcontentloaded")
    await esperar_estado(pagina3, "erro")
    await esperar_texto(pagina3, "#titulo-erro", "Não foi possível confirmar agora")
    verificar(await visivel(pagina3, "#btn-tentar") and await visivel(pagina3, "#bloco-reenvio"),
              "retry e reenvio deveriam aparecer no erro (mobile)")
    await conferir_sem_overflow(pagina3, "erro (390 px)")
    await conferir_contraste(pagina3, "erro (mobile)")
    await conferir_alvos_toque(pagina3, "erro (390 px)")
    await asyncio.sleep(0.55)
    await amb.screenshot(pagina3, "confirmado-15-erro-mobile")


# ---------------------------------------------------------------------------
# Execução
# ---------------------------------------------------------------------------

async def executar(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Testes da página de confirmação de e-mail da Integra.")
    parser.add_argument("--navegadores", default="chromium,msedge", help="lista separada por vírgulas (chromium, msedge, chrome)")
    parser.add_argument("--caso", default="", help="roda só casos cujo nome contém um destes textos (separados por vírgula)")
    parser.add_argument("--artefatos", default="", help="pasta para screenshots e relatório")
    args = parser.parse_args(argv)

    artefatos = Path(args.artefatos) if args.artefatos else pasta_padrao_artefatos()
    artefatos.mkdir(parents=True, exist_ok=True)
    navegadores = [n.strip() for n in args.navegadores.split(",") if n.strip()]
    filtros = [f.strip() for f in args.caso.split(",") if f.strip()]
    resultados = []
    falhas = 0

    def registrar(navegador: str, nome: str, inicio: float, erro: str | None) -> None:
        nonlocal falhas
        duracao = time.time() - inicio
        resultados.append({"navegador": navegador, "caso": nome, "ok": erro is None,
                           "duracao": round(duracao, 2), "erro": erro})
        if erro is None:
            print(f"  [ok]   {navegador:<9} {nome} ({duracao:.1f}s)")
        else:
            falhas += 1
            print(f"  [FALHA] {navegador:<9} {nome} ({duracao:.1f}s)\n         {erro[:900]}")

    if not filtros or any(f in "estatico_arquivo_publicado" for f in filtros):
        inicio = time.time()
        erro = None
        try:
            verificar_estatico()
        except Exception as exc:  # noqa: BLE001
            erro = f"{type(exc).__name__}: {exc}"
            traceback.print_exc()
        registrar("estatico", "estatico_arquivo_publicado", inicio, erro)

    casos = [c for c in CASOS if not filtros or any(f in c._caso_nome for f in filtros)]
    if not casos:
        print("Nenhum caso de navegador encontrado.")
        return 1 if falhas else 0

    servidor, base_url = iniciar_site()
    print(f"Site local: {base_url}")
    print(f"Artefatos:  {artefatos}")
    try:
        async with async_playwright() as playwright:
            for nome_navegador in navegadores:
                navegador = await playwright.chromium.launch(channel=nome_navegador, headless=True)
                try:
                    for fn in casos:
                        restrito = fn._caso_navegadores
                        if restrito and nome_navegador not in restrito:
                            continue
                        nome = fn._caso_nome
                        inicio = time.time()
                        amb = Ambiente(navegador, nome_navegador, base_url, artefatos)
                        erro = None
                        try:
                            await fn(amb)
                            if amb.erros:
                                raise AssertionError("Erros de JavaScript detectados: " + " | ".join(amb.erros[:5]))
                        except Exception as exc:  # noqa: BLE001
                            erro = f"{type(exc).__name__}: {exc}"
                            if not isinstance(exc, AssertionError):
                                traceback.print_exc()
                            try:
                                for i, contexto in enumerate(amb.contextos):
                                    for j, pagina in enumerate(contexto.pages):
                                        await pagina.screenshot(
                                            path=str(artefatos / f"{nome_navegador}-falha-{nome}-{i}-{j}.png"),
                                            full_page=True)
                            except Exception:  # noqa: BLE001
                                pass
                        finally:
                            await amb.fechar()
                        registrar(nome_navegador, nome, inicio, erro)
                finally:
                    await navegador.close()
    finally:
        servidor.shutdown()
        servidor.server_close()

    relatorio = {
        "quando": time.strftime("%Y-%m-%d %H:%M:%S"),
        "total": len(resultados),
        "falhas": falhas,
        "resultados": resultados,
    }
    (artefatos / "relatorio.json").write_text(json.dumps(relatorio, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nResumo: {len(resultados) - falhas}/{len(resultados)} testes passaram.")
    return 1 if falhas else 0


if __name__ == "__main__":
    sys.exit(asyncio.run(executar()))
