"""Casos de teste: recursos aplicados à página (tamanho, alto contraste, cursor)."""
from __future__ import annotations

import re
import time

from e2e_playwright import caso, esperar_texto, verificar
from harness import aguardar


def preparar_app(amb):
    """Abre o popup, entra com o usuário de teste e espera a página responder."""
    popup = amb.abrir_popup()
    amb.login(popup)
    esperar_texto(popup, "#status-fala", "Leitura parada.")
    return popup


def classe_html(amb):
    return (amb.js("() => document.documentElement.className") or "").split()


def zoom_html(amb):
    return amb.js("() => document.documentElement.style.zoom || ''")


# ---------------------------------------------------------------------------
# Bloqueio sem login
# ---------------------------------------------------------------------------


@caso("bloqueio_sem_login")
def _(amb):
    # Preferências "ligadas" gravadas antes de qualquer login.
    amb.definir_sync(
        {"escala": 1.5, "contraste": True, "cursorEstilo": "amarelo", "vozVelocidade": 1.4, "leitorTamanho": 30}
    )
    amb.navegar("/artigo.html")
    time.sleep(0.6)  # tempo para qualquer aplicação indevida aparecer

    verificar(zoom_html(amb) == "", f"zoom não deveria ser aplicado sem login: {zoom_html(amb)!r}")
    classes = classe_html(amb)
    for proibida in ("integra-contraste", "integra-cursor-amarelo", "integra-leitor-ativo"):
        verificar(proibida not in classes, f"classe {proibida} não deveria existir sem login: {classes}")
    verificar(
        not amb.js("() => Boolean(document.querySelector('#integra-reader-root, .integra-lendo, #integra-aviso'))"),
        "nenhum elemento da extensão deveria existir sem login",
    )

    # Pedidos diretos do popup também são recusados sem sessão.
    respostas = amb.sw_eval(
        """async (tabId) => {
            const tentativas = [
                { type: "INTEGRA_SPEECH_START", velocidade: 1 },
                { type: "INTEGRA_SPEECH_PAUSE" },
                { type: "INTEGRA_SPEECH_RESUME" },
                { type: "INTEGRA_TOGGLE_READER" }
            ];
            const saida = [];
            for (const msg of tentativas) {
                try { saida.push(await chrome.tabs.sendMessage(tabId, msg)); }
                catch (e) { saida.push({ erroTransporte: String(e) }); }
            }
            return saida;
        }""",
        amb.tab_id,
    )
    for resposta in respostas:
        verificar(
            isinstance(resposta, dict) and resposta.get("ok") is False and resposta.get("motivo") == "nao_autenticado",
            f"deveria recusar sem login: {resposta}",
        )
        verificar("Entre na sua conta" in str(resposta.get("erro", "")), f"mensagem amigável: {resposta}")

    estado = amb.sw_eval(
        "async (tabId) => await chrome.tabs.sendMessage(tabId, { type: 'INTEGRA_GET_PAGE_STATE' })", amb.tab_id
    )
    verificar(estado.get("ok") is True and estado.get("autenticado") is False, f"estado inesperado: {estado}")
    verificar(estado.get("leitorAberto") is False)
    verificar((estado.get("fala") or {}).get("status") == "parado")
    # Preferências continuam guardadas (só não são aplicadas).
    verificar(amb.mock["contador"]["login"] == 0, "nenhum login deveria ter acontecido")


# ---------------------------------------------------------------------------
# Tamanho da página (recurso original preservado)
# ---------------------------------------------------------------------------


@caso("escala_pagina")
def _(amb):
    popup = preparar_app(amb)
    largura_normal = amb.js("() => document.getElementById('p1').getBoundingClientRect().width")

    verificar(popup.get_attribute("#padrao", "aria-pressed") == "true", "tamanho normal deveria iniciar selecionado")
    verificar(popup.is_disabled("#menos"), "A− deveria começar desabilitado no tamanho normal")
    verificar(not popup.is_disabled("#mais"), "A+ deveria começar habilitado")
    verificar(amb.texto("#nivel") == "Tamanho: normal", f"nível inicial: {amb.texto('#nivel')!r}")

    popup.click("#mais")
    aguardar(lambda: zoom_html(amb) == "1.15", 5, "zoom 1.15")
    verificar(amb.texto("#nivel") == "Tamanho: um pouco maior", f"nível: {amb.texto('#nivel')!r}")
    verificar(popup.get_attribute("#padrao", "aria-pressed") == "false")
    verificar(not popup.is_disabled("#menos"))
    aguardar(lambda: amb.sync(popup).get("escala") == 1.15, 4, "escala 1.15 salva em storage.sync")

    popup.click("#mais")
    aguardar(lambda: zoom_html(amb) == "1.3", 5, "zoom 1.3")
    verificar(amb.texto("#nivel") == "Tamanho: grande", f"nível: {amb.texto('#nivel')!r}")
    largura_ampliada = amb.js("() => document.getElementById('p1').getBoundingClientRect().width")
    fator = largura_ampliada / largura_normal
    verificar(1.27 <= fator <= 1.33, f"o conteúdo deveria estar ~1,3x maior (fator {fator:.3f})")

    # Recarregar a página mantém o tamanho salvo.
    amb.navegar("/artigo.html")
    aguardar(lambda: zoom_html(amb) == "1.3", 6, "zoom 1.3 após recarregar a página")

    # Nível máximo: 4 cliques a partir do normal.
    popup.click("#mais")  # 1.5
    aguardar(lambda: amb.sync(popup).get("escala") == 1.5, 5, "escala 1.5 salva")
    aguardar(lambda: zoom_html(amb) == "1.5", 5, "zoom 1.5")
    popup.click("#mais")  # 1.75
    aguardar(lambda: zoom_html(amb) == "1.75", 5, "zoom 1.75")
    verificar(amb.texto("#nivel") == "Tamanho: enorme", f"nível máximo: {amb.texto('#nivel')!r}")
    aguardar(lambda: popup.is_disabled("#mais"), 4, "A+ deveria desabilitar no tamanho máximo")
    verificar(not popup.is_disabled("#menos"))
    amb.screenshot(popup, "popup-tamanho-maximo", full_page=False)

    # Voltar direto ao padrão.
    popup.click("#padrao")
    aguardar(lambda: zoom_html(amb) == "", 5, "zoom removido no tamanho padrão")
    verificar(amb.texto("#nivel") == "Tamanho: normal")
    verificar(popup.get_attribute("#padrao", "aria-pressed") == "true")
    aguardar(lambda: popup.is_disabled("#menos") and not popup.is_disabled("#mais"), 4, "botões no padrão")
    aguardar(lambda: amb.sync(popup).get("escala") == 1, 4, "escala 1 salva")
    estilo = amb.js("() => document.documentElement.getAttribute('style') || ''")
    verificar("zoom" not in estilo, f"não deveria sobrar zoom no style: {estilo!r}")
    largura_final = amb.js("() => document.getElementById('p1').getBoundingClientRect().width")
    verificar(abs(largura_final - largura_normal) < 0.5, "largura deveria voltar à original")


# ---------------------------------------------------------------------------
# Alto contraste (recurso original preservado)
# ---------------------------------------------------------------------------


@caso("alto_contraste")
def _(amb):
    popup = preparar_app(amb)
    fundo_original = amb.js("() => getComputedStyle(document.body).backgroundColor")
    verificar(fundo_original == "rgb(255, 255, 255)", f"fundo original: {fundo_original}")

    popup.click("#contraste")
    aguardar(lambda: "integra-contraste" in classe_html(amb), 5, "classe integra-contraste no <html>")
    verificar(popup.get_attribute("#contraste", "aria-pressed") == "true")
    verificar(popup.inner_text("#contraste").strip() == "Alto contraste ativado")
    estilos = amb.js(
        """() => ({
            fundoCorpo: getComputedStyle(document.body).backgroundColor,
            corCorpo: getComputedStyle(document.body).color,
            fundoHeader: getComputedStyle(document.querySelector('.site-header')).backgroundColor,
            corLink: getComputedStyle(document.querySelector('#p1 a')).color,
            corBotao: getComputedStyle(document.querySelector('#assinar')).color,
            fundoBotao: getComputedStyle(document.querySelector('#assinar')).backgroundColor,
            filtroImagem: getComputedStyle(document.getElementById('foto')).filter
        })"""
    )
    verificar(estilos["fundoCorpo"] == "rgb(0, 0, 0)", f"fundo preto esperado: {estilos['fundoCorpo']}")
    verificar(estilos["corCorpo"] == "rgb(255, 255, 255)", f"texto branco esperado: {estilos['corCorpo']}")
    verificar(estilos["fundoHeader"] == "rgb(0, 0, 0)", f"cabeçalho preto: {estilos['fundoHeader']}")
    verificar(estilos["corLink"] == "rgb(255, 255, 0)", f"links amarelos: {estilos['corLink']}")
    verificar(estilos["fundoBotao"] == "rgb(0, 0, 0)" and estilos["corBotao"] == "rgb(255, 255, 255)",
              f"botões preto e branco: {estilos['fundoBotao']} / {estilos['corBotao']}")
    verificar(estilos["filtroImagem"] in ("none", ""), f"imagens não devem ser alteradas: {estilos['filtroImagem']}")
    aguardar(lambda: amb.sync(popup).get("contraste") is True, 4, "contraste salvo em storage.sync")
    amb.screenshot(amb.page, "pagina-contraste")

    # Recarregar a página mantém o contraste.
    amb.navegar("/artigo.html")
    aguardar(lambda: "integra-contraste" in classe_html(amb), 6, "contraste após recarregar")
    verificar(popup.get_attribute("#contraste", "aria-pressed") == "true")

    # Desligar volta às cores originais.
    popup.click("#contraste")
    aguardar(lambda: "integra-contraste" not in classe_html(amb), 5, "classe removida")
    verificar(popup.get_attribute("#contraste", "aria-pressed") == "false")
    verificar(popup.inner_text("#contraste").strip() == "Ativar alto contraste")
    aguardar(lambda: amb.sync(popup).get("contraste") is False, 4, "contraste desligado salvo")
    fundo = amb.js("() => getComputedStyle(document.body).backgroundColor")
    verificar(fundo == "rgb(255, 255, 255)", f"fundo original deveria voltar: {fundo}")


# ---------------------------------------------------------------------------
# Cursor personalizado
# ---------------------------------------------------------------------------


def cursor_em(amb, seletor):
    return amb.js("(s) => getComputedStyle(document.querySelector(s)).cursor", seletor)


def url_do_cursor(valor):
    achado = re.search(r'url\("?([^")]+)"?\)', valor or "")
    return achado.group(1) if achado else ""


ESPERADOS_ARTIGO = [
    ("body", "seta", "auto"),
    ("#p1", "seta", "auto"),
    ("#p1 a", "mao", "pointer"),
    ("#assinar", "mao", "pointer"),
    ("#aceitar-cookies", "mao", "pointer"),
    ("#email-news", "texto", "text"),
]


def conferir_cursor(amb, estilo, esperados=None):
    """Confere seta (tudo), mão (links/botões) e texto (campos) no estilo dado."""
    esperados = esperados or ESPERADOS_ARTIGO
    for seletor, tipo, fallback in esperados:
        valor = cursor_em(amb, seletor)
        url = url_do_cursor(valor)
        verificar(
            url == f"{amb.ext_base}/assets/cursors/{estilo}-{tipo}.png",
            f"{seletor}: esperado {estilo}-{tipo}.png, veio {valor!r}",
        )
        verificar(valor.rstrip().endswith(fallback), f"{seletor}: fallback {fallback!r} ausente em {valor!r}")


@caso("cursor_personalizado")
def _(amb):
    popup = preparar_app(amb)

    # A página tenta impor o próprio cursor com !important: a extensão deve vencer.
    amb.js(
        """() => {
            const st = document.createElement('style');
            st.id = 'estilo-conflitante';
            st.textContent = '#p1 a, #assinar, #email-news { cursor: wait !important; }';
            document.head.appendChild(st);
            return true;
        }"""
    )
    verificar(cursor_em(amb, "#p1 a") == "wait", "pré-condição: página com cursor próprio")

    verificar(popup.get_attribute("#cursor-toggle", "aria-pressed") == "false")
    verificar(popup.inner_text("#cursor-toggle").strip() == "Cursor personalizado: desligado")
    verificar(amb.texto("#status-cursor") == "Cursor personalizado desligado.")
    verificar(cursor_em(amb, "body") == "auto", f"sem cursor da extensão: {cursor_em(amb, 'body')}")
    verificar(
        popup.evaluate(
            "() => Array.from(document.querySelectorAll('.opcao-cursor img')).every((i) => i.complete && i.naturalWidth > 0)"
        ),
        "prévias dos cursores no popup deveriam carregar",
    )

    # Ligar pelo botão: usa o primeiro estilo (amarelo).
    popup.click("#cursor-toggle")
    aguardar(lambda: "integra-cursor-amarelo" in classe_html(amb), 5, "cursor amarelo aplicado")
    verificar(popup.get_attribute("#cursor-toggle", "aria-pressed") == "true")
    verificar(popup.inner_text("#cursor-toggle").strip() == "Cursor personalizado: ligado")
    verificar(popup.get_attribute("#cursor-amarelo", "aria-pressed") == "true")
    verificar(popup.get_attribute("#cursor-preto", "aria-pressed") == "false")
    verificar("amarelo ampliado" in amb.texto("#status-cursor"), f"status: {amb.texto('#status-cursor')!r}")
    verificar(amb.sync(popup).get("cursorEstilo") == "amarelo")
    conferir_cursor(amb, "amarelo")

    popup.locator("#cursor-toggle").scroll_into_view_if_needed()
    amb.screenshot(popup, "popup-cursor", full_page=False)

    # Trocar de estilo.
    for estilo, botao in (("preto", "#cursor-preto"), ("branco", "#cursor-branco"), ("amarelo", "#cursor-amarelo")):
        popup.click(botao)
        aguardar(lambda e=estilo: f"integra-cursor-{e}" in classe_html(amb), 5, f"cursor {estilo} aplicado")
        verificar(popup.get_attribute(botao, "aria-pressed") == "true", f"{botao} selecionado")
        aguardar(lambda e=estilo: amb.sync(popup).get("cursorEstilo") == e, 4, f"cursor {estilo} salvo")
        classes_cursor = [c for c in classe_html(amb) if c.startswith("integra-cursor-")]
        verificar(classes_cursor == [f"integra-cursor-{estilo}"], f"apenas uma classe de cursor por vez: {classes_cursor}")
        conferir_cursor(amb, estilo)

    # Todas as imagens de cursor são acessíveis pela página e têm 48x48.
    for estilo in ("amarelo", "preto", "branco"):
        for tipo in ("seta", "mao", "texto"):
            info = amb.js(
                """async (url) => {
                    const r = await fetch(url);
                    const buf = new Uint8Array(await r.arrayBuffer());
                    const dv = new DataView(buf.buffer);
                    return { status: r.status, w: dv.getUint32(16), h: dv.getUint32(20), bytes: buf.length };
                }""",
                f"{amb.ext_base}/assets/cursors/{estilo}-{tipo}.png",
            )
            verificar(info["status"] == 200, f"{estilo}-{tipo}.png deveria ser acessível: {info}")
            verificar(info["w"] == 48 and info["h"] == 48, f"{estilo}-{tipo}.png deveria ter 48x48: {info}")
            verificar(info["bytes"] > 200, f"{estilo}-{tipo}.png parece vazio: {info}")

    # O cursor não bloqueia cliques: botão e link continuam funcionando.
    amb.page.click("#aceitar-cookies")
    verificar(
        amb.js("() => document.getElementById('cookie-banner').getAttribute('data-clicado')") == "sim",
        "clique no botão deveria funcionar com o cursor ligado",
    )
    amb.page.click("#p1 a")
    amb.page.wait_for_url("**/destino.html")
    amb.reabrir_mundo()
    aguardar(lambda: "integra-cursor-amarelo" in classe_html(amb), 6, "cursor aplicado após navegar para outra página")
    valor = cursor_em(amb, "body")
    verificar(url_do_cursor(valor).endswith("/amarelo-seta.png"), f"cursor na página nova: {valor!r}")
    verificar(
        cursor_em(amb, "#voltar-artigo").rstrip().endswith("pointer"),
        "links da página nova deveriam usar a mão amarela",
    )

    # Cursor + alto contraste juntos, sem conflito.
    popup.click("#contraste")
    aguardar(lambda: "integra-contraste" in classe_html(amb), 5, "contraste ligado junto com o cursor")
    classes = classe_html(amb)
    verificar("integra-contraste" in classes and "integra-cursor-amarelo" in classes, f"classes: {classes}")
    # Na página de destino só existem o body e o link de voltar.
    conferir_cursor(amb, "amarelo", [("body", "seta", "auto"), ("#voltar-artigo", "mao", "pointer")])
    popup.click("#contraste")
    aguardar(lambda: "integra-contraste" not in classe_html(amb), 5, "contraste desligado")

    # Desligar o cursor.
    popup.click("#cursor-toggle")
    aguardar(lambda: not any(c.startswith("integra-cursor-") for c in classe_html(amb)), 5, "cursor desligado")
    verificar(popup.inner_text("#cursor-toggle").strip() == "Cursor personalizado: desligado")
    verificar(popup.get_attribute("#cursor-toggle", "aria-pressed") == "false")
    verificar(amb.texto("#status-cursor") == "Cursor personalizado desligado.")
    aguardar(lambda: amb.sync(popup).get("cursorEstilo") == "desligado", 4, "cursor desligado salvo")
    for botao in ("#cursor-amarelo", "#cursor-preto", "#cursor-branco"):
        verificar(popup.get_attribute(botao, "aria-pressed") == "false", f"{botao} não deveria estar selecionado")
    verificar(cursor_em(amb, "body") == "auto", f"cursor normal deveria voltar: {cursor_em(amb, 'body')}")
    verificar(cursor_em(amb, "#voltar-artigo") == "pointer", "links voltam ao cursor padrão do navegador")

    # Escolher uma opção com o cursor desligado já liga o cursor.
    popup.locator("#cursor-preto").scroll_into_view_if_needed()
    popup.click("#cursor-preto")
    aguardar(lambda: "integra-cursor-preto" in classe_html(amb), 5, "opção preto liga o cursor")
    verificar(popup.get_attribute("#cursor-toggle", "aria-pressed") == "true")
    verificar(amb.sync(popup).get("cursorEstilo") == "preto")

    # O popup não é afetado pelo cursor personalizado (só páginas).
    classes_popup = (popup.evaluate("() => document.documentElement.className") or "").split()
    verificar(not any(c.startswith("integra-cursor-") for c in classes_popup), "cursor não deve ser aplicado no popup")
    cursor_popup = popup.evaluate("() => getComputedStyle(document.body).cursor")
    verificar("url(" not in cursor_popup, f"cursor do popup não deveria ser imagem: {cursor_popup}")
