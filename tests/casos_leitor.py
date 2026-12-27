"""Casos de teste: modo de leitura simplificada."""
from __future__ import annotations

import time

from casos_fala import _aviso, _destaque, _iniciar
from casos_pagina import classe_html, preparar_app, zoom_html
from e2e_playwright import caso, esperar_texto, verificar
from harness import aguardar

TEXTO_PROIBIDO_NO_LEITOR = (
    "PUBLICIDADE",
    "Usamos cookies",
    "Aceitar cookies",
    "Leia também",
    "Outra matéria",
    "Comentários",
    "Ótimo artigo",
    "Receba novidades",
    "Assinar",
    "Jornal Teste",
    "Menu principal",
)

TEXTO_ESPERADO_NO_LEITOR = (
    "Ter plantas em casa traz bem-estar",
    "O primeiro passo é escolher espécies adaptadas à luz do local.",
    "Regue apenas quando a terra estiver seca.",
    "Use vasos com furos para a água escoar.",
    "Limpe as folhas com um pano úmido.",
    "adubar a cada dois meses",
    "Com cuidados simples, as plantas crescem saudáveis",
    "Quem planta com carinho colhe flores.",
    "jardinagem",
)


def abrir_leitor(amb, popup=None):
    p = popup or amb.popup
    p.click("#btn-leitor")
    aguardar(lambda: amb.js("() => Boolean(document.getElementById('integra-reader-root'))"), 6, "leitor abrir na página")
    aguardar(lambda: p.inner_text("#btn-leitor").strip() == "Sair do modo de leitura", 6, "popup indicar leitor aberto")
    return p


def texto_do_leitor(amb, seletor="#integra-reader-root"):
    return amb.js("(s) => { const el = document.querySelector(s); return el ? el.textContent : ''; }", seletor)


def contraste(amb, sel_fg, sel_bg):
    return amb.js(
        """([fgSel, bgSel]) => {
            const numeros = (s) => (String(s).match(/[\\d.]+/g) || []).slice(0, 3).map(Number);
            const lum = (c) => {
                const v = c.map((x) => { x /= 255; return x <= 0.03928 ? x / 12.92 : Math.pow((x + 0.055) / 1.055, 2.4); });
                return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2];
            };
            const fg = numeros(getComputedStyle(document.querySelector(fgSel)).color);
            const bg = numeros(getComputedStyle(document.querySelector(bgSel)).backgroundColor);
            const l1 = Math.max(lum(fg), lum(bg));
            const l2 = Math.min(lum(fg), lum(bg));
            return { fg: fg.join(','), bg: bg.join(','), ratio: (l1 + 0.05) / (l2 + 0.05) };
        }""",
        [sel_fg, sel_bg],
    )


@caso("leitor_abrir_e_conteudo")
def _(amb):
    popup = preparar_app(amb)
    original = amb.js(
        """() => {
            window.__integraArtigo = document.querySelector('article.materia');
            window.__integraP1 = document.getElementById('p1');
            window.__integraHtml = document.body.innerHTML;
            return { temArtigo: Boolean(window.__integraArtigo), tamanho: window.__integraHtml.length };
        }"""
    )
    verificar(original["temArtigo"], "pré-condição: artigo original presente")

    abrir_leitor(amb, popup)
    verificar(popup.get_attribute("#btn-leitor", "aria-pressed") == "true", "aria-pressed do botão do leitor")
    verificar("Modo de leitura aberto." in amb.texto("#status-leitor"), f"status do leitor: {amb.texto('#status-leitor')!r}")
    verificar("ok" in (popup.get_attribute("#status-leitor", "class") or ""), "status do leitor com classe ok")

    info = amb.js(
        """() => {
            const raiz = document.getElementById('integra-reader-root');
            const html = document.documentElement;
            const body = document.body;
            const titulo = document.getElementById('integra-reader-titulo');
            return {
                raizExiste: Boolean(raiz),
                paiEhHtml: raiz.parentElement === html,
                raizDepoisDoBody: Array.from(html.children).indexOf(raiz) > Array.from(html.children).indexOf(body),
                classeHtml: html.className,
                bodyInert: body.inert === true,
                bodyAttrInert: body.hasAttribute('inert'),
                bodyAriaHidden: body.getAttribute('aria-hidden'),
                overflowHtml: getComputedStyle(html).overflow,
                pointerBody: getComputedStyle(body).pointerEvents,
                role: raiz.getAttribute('role'),
                ariaModal: raiz.getAttribute('aria-modal'),
                ariaLabelledby: raiz.getAttribute('aria-labelledby'),
                tituloTexto: titulo ? titulo.textContent : null,
                tituloTag: titulo ? titulo.tagName : null,
                tituloFocado: document.activeElement === titulo,
                fonte: (document.querySelector('#integra-reader-root .integra-reader-fonte') || {}).textContent || null,
                fonteAriaHidden: document.querySelector('#integra-reader-root .integra-reader-fonte').getAttribute('aria-hidden')
            };
        }"""
    )
    verificar(info["raizExiste"] and info["paiEhHtml"], "o leitor deveria ser filho de <html>")
    verificar(info["raizDepoisDoBody"], "o leitor deveria ficar depois do <body>")
    verificar("integra-leitor-ativo" in info["classeHtml"].split(), f"classe no <html>: {info['classeHtml']!r}")
    verificar(info["bodyInert"] and info["bodyAttrInert"], "o body original deveria ficar inerte")
    verificar(info["bodyAriaHidden"] == "true", "body deveria receber aria-hidden=true")
    verificar(info["overflowHtml"] == "hidden", f"rolagem bloqueada: {info['overflowHtml']}")
    verificar(info["pointerBody"] == "none", f"body sem eventos de ponteiro: {info['pointerBody']}")
    verificar(info["role"] == "dialog" and info["ariaModal"] == "true", "leitor como diálogo modal")
    verificar(info["ariaLabelledby"] == "integra-reader-titulo", "diálogo rotulado pelo título")
    verificar(info["tituloTag"] == "H1" and info["tituloTexto"] == "Cuidar de plantas em casa",
              f"título do leitor: {info['tituloTexto']!r}")
    verificar(info["tituloFocado"], "o foco deveria ir para o título do leitor")
    verificar(info["fonte"] == "Conteúdo de 127.0.0.1", f"linha de origem: {info['fonte']!r}")
    verificar(info["fonteAriaHidden"] == "true", "linha de origem não deve ser lida por leitores de tela")

    texto = texto_do_leitor(amb, "#integra-reader-root .integra-reader-conteudo")
    for esperado in TEXTO_ESPERADO_NO_LEITOR:
        verificar(esperado in texto, f"conteúdo do leitor deveria conter {esperado!r}")
    for proibido in TEXTO_PROIBIDO_NO_LEITOR:
        verificar(proibido not in texto, f"conteúdo do leitor não deveria conter {proibido!r}")

    limpeza = amb.js(
        """() => {
            const raiz = document.querySelector('#integra-reader-root');
            const conteudo = raiz.querySelector('.integra-reader-conteudo');
            return {
                forms: conteudo.querySelectorAll('form, input, select, textarea, button, script, iframe, nav, aside, footer').length,
                h1: conteudo.querySelectorAll('h1').length,
                links: Array.from(conteudo.querySelectorAll('a')).map((a) => ({ texto: a.textContent.trim(), href: a.getAttribute('href') })),
                ancoraResumo: Boolean(conteudo.querySelector('a[href="#conclusao"]')),
                ids: Array.from(conteudo.querySelectorAll('[id]')).map((e) => e.id),
                classes: Array.from(conteudo.querySelectorAll('[class]')).map((e) => e.className),
                comOn: Array.from(conteudo.querySelectorAll('*')).filter((e) => Array.from(e.attributes).some((a) => /^on/i.test(a.name))).length
            };
        }"""
    )
    verificar(limpeza["forms"] == 0, f"leitor não deve ter formulários/scripts/navegação: {limpeza['forms']}")
    verificar(limpeza["h1"] == 0, "o título não deve ser repetido dentro do conteúdo")
    verificar(limpeza["ancoraResumo"] is False, "links de âncora interna (#) deveriam ser desembrulhados")
    verificar(len(limpeza["links"]) == 2, f"deveria manter os 2 links externos: {limpeza['links']}")
    verificar({l["texto"] for l in limpeza["links"]} == {"Saiba mais", "jardinagem"}, f"textos dos links: {limpeza['links']}")
    verificar(all(l["href"] == "/destino.html" for l in limpeza["links"]), f"hrefs dos links: {limpeza['links']}")
    verificar(limpeza["ids"] == [] and limpeza["classes"] == [], f"sem ids/classes do site: {limpeza['ids']} {limpeza['classes']}")
    verificar(limpeza["comOn"] == 0, "sem manipuladores inline no clone")

    imagem = aguardar(
        lambda: amb.js(
            """() => {
                const img = document.querySelector('#integra-reader-root .integra-reader-conteudo img');
                if (!img) return null;
                return { src: img.getAttribute('src'), alt: img.getAttribute('alt'), carregou: img.complete && img.naturalWidth > 0, w: img.naturalWidth };
            }"""
        ),
        5,
        "imagem preguiçosa aparecer no leitor",
    )
    verificar(imagem and imagem["src"] == "/img.png", f"imagem: {imagem}")
    verificar(imagem["carregou"] and imagem["w"] == 240, f"imagem deveria carregar: {imagem}")
    verificar(imagem["alt"] == "Vaso de barro com uma planta verde", f"alt preservado: {imagem}")

    # DOM original intacto.
    preservado = amb.js(
        """() => ({
            mesmoArtigo: window.__integraArtigo === document.querySelector('article.materia') && window.__integraArtigo.isConnected,
            mesmoP1: window.__integraP1 === document.getElementById('p1') && window.__integraP1.isConnected,
            htmlIgual: document.body.innerHTML === window.__integraHtml,
            p1DentroDoLeitor: document.getElementById('integra-reader-root').contains(document.getElementById('p1')),
            p1Texto: document.getElementById('p1').textContent.slice(0, 30),
            temFormulario: Boolean(document.querySelector('#newsletter #email-news')),
            temBanner: Boolean(document.getElementById('cookie-banner'))
        })"""
    )
    verificar(preservado["mesmoArtigo"] and preservado["mesmoP1"], f"nós originais deveriam continuar no DOM: {preservado}")
    verificar(preservado["htmlIgual"], "o HTML do body não deveria ser alterado")
    verificar(not preservado["p1DentroDoLeitor"], "o leitor usa uma cópia, não os nós originais")
    verificar(preservado["p1Texto"].startswith("Ter plantas em casa"), f"parágrafo original intacto: {preservado}")
    verificar(preservado["temFormulario"] and preservado["temBanner"], "formulário e banner originais continuam no body")

    # Tipografia e contraste do leitor no tema normal.
    tipografia = amb.js(
        """() => {
            const p = document.querySelector('#integra-reader-root .integra-reader-conteudo p');
            const artigo = document.querySelector('#integra-reader-root .integra-reader-artigo');
            const st = getComputedStyle(p);
            return {
                fonte: st.fontFamily,
                tamanho: parseFloat(st.fontSize),
                alturaLinha: parseFloat(st.lineHeight),
                largura: artigo.getBoundingClientRect().width,
                varFonte: getComputedStyle(artigo).getPropertyValue('--integra-reader-font').trim()
            };
        }"""
    )
    verificar(tipografia["fonte"].split(",")[0].strip().strip('"') == "Arial", f"fonte legível: {tipografia['fonte']}")
    verificar(tipografia["tamanho"] == 22, f"tamanho inicial 22px: {tipografia['tamanho']}")
    verificar(abs(tipografia["alturaLinha"] / tipografia["tamanho"] - 1.75) < 0.03,
              f"entrelinha 1.75: {tipografia['alturaLinha']} / {tipografia['tamanho']}")
    verificar(540 <= tipografia["largura"] <= 760, f"largura de leitura confortável: {tipografia['largura']}")
    verificar(tipografia["varFonte"] == "22px", f"variável de fonte: {tipografia['varFonte']!r}")

    normal = contraste(amb, "#integra-reader-root .integra-reader-conteudo p", "#integra-reader-root .integra-reader-rolagem")
    verificar(normal["ratio"] >= 4.5, f"contraste do texto no leitor: {normal}")
    link = contraste(amb, "#integra-reader-root .integra-reader-conteudo a", "#integra-reader-root .integra-reader-rolagem")
    verificar(link["ratio"] >= 4.5, f"contraste dos links no leitor: {link}")

    amb.screenshot(amb.page, "pagina-leitor", full_page=False)
    amb.screenshot(popup, "popup-leitor-aberto", full_page=False)

    # Sair pelo botão do leitor: tudo volta ao normal e a página original funciona.
    amb.page.click('#integra-reader-root [data-acao="sair"]')
    aguardar(lambda: amb.js("() => !document.getElementById('integra-reader-root')"), 5, "leitor fechar")
    aguardar(lambda: popup.inner_text("#btn-leitor").strip() == "Modo de leitura", 6, "popup voltar a Modo de leitura")
    depois = amb.js(
        """() => {
            const atual = document.body.innerHTML;
            const antes = window.__integraHtml;
            let i = 0;
            while (i < atual.length && i < antes.length && atual[i] === antes[i]) i += 1;
            return {
                classeHtml: document.documentElement.className,
                bodyInert: document.body.inert === true,
                bodyAttrInert: document.body.hasAttribute('inert'),
                bodyAriaHidden: document.body.getAttribute('aria-hidden'),
                // O Playwright, ao tirar screenshot, esconde o cursor de texto
                // com um style temporário e depois o limpa, deixando style=""
                // em um campo; isso não é alteração da extensão.
                htmlIgual: atual.replace(/ style=""/g, '') === antes.replace(/ style=""/g, ''),
                diferenca: { indice: i, atual: atual.slice(Math.max(0, i - 50), i + 90), antes: antes.slice(Math.max(0, i - 50), i + 90), tamAtual: atual.length, tamAntes: antes.length }
            };
        }"""
    )
    verificar("integra-leitor-ativo" not in depois["classeHtml"].split(), f"classe removida: {depois['classeHtml']!r}")
    verificar(depois["bodyInert"] is False and depois["bodyAttrInert"] is False, "body deveria voltar a ser interativo")
    verificar(depois["bodyAriaHidden"] is None, f"aria-hidden removido do body: {depois['bodyAriaHidden']!r}")
    verificar(depois["htmlIgual"], f"o body continua exatamente como era: {depois['diferenca']}")
    verificar(popup.get_attribute("#btn-leitor", "aria-pressed") == "false", "aria-pressed do leitor")
    verificar(amb.texto("#status-leitor") == "", f"status do leitor limpo: {amb.texto('#status-leitor')!r}")

    # Formulário e botões originais funcionam depois de fechar.
    amb.page.click("#aceitar-cookies")
    verificar(amb.js("() => document.getElementById('cookie-banner').getAttribute('data-clicado')") == "sim",
              "botão original deveria responder a cliques")
    amb.page.fill("#email-news", "maria@exemplo.com")
    amb.page.click("#assinar")
    verificar(amb.js("() => document.getElementById('newsletter').getAttribute('data-enviado')") == "sim",
              "formulário original deveria funcionar depois do leitor")


@caso("leitor_tamanho_texto")
def _(amb):
    popup = preparar_app(amb)
    abrir_leitor(amb, popup)
    artigo = "#integra-reader-root .integra-reader-artigo"
    paragrafo = "#integra-reader-root .integra-reader-conteudo p"
    status = "#integra-reader-root .integra-reader-barra .integra-sr-only"
    mais = '#integra-reader-root [data-acao="aumentar"]'
    menos = '#integra-reader-root [data-acao="diminuir"]'

    def tamanho():
        return amb.js(
            """([sel]) => {
                const art = document.querySelector('#integra-reader-root .integra-reader-artigo');
                const p = document.querySelector(sel);
                return {
                    varFonte: art.style.getPropertyValue('--integra-reader-font'),
                    calculado: parseFloat(getComputedStyle(p).fontSize),
                    status: document.querySelector('#integra-reader-root .integra-reader-barra .integra-sr-only').textContent,
                    menosDesabilitado: document.querySelector('#integra-reader-root [data-acao="diminuir"]').disabled,
                    maisDesabilitado: document.querySelector('#integra-reader-root [data-acao="aumentar"]').disabled
                };
            }""",
            [paragrafo],
        )

    inicial = tamanho()
    verificar(inicial["calculado"] == 22 and inicial["varFonte"] == "22px", f"fonte inicial: {inicial}")
    verificar(inicial["status"] == "Tamanho do texto: 22.", f"status inicial: {inicial['status']!r}")
    verificar(inicial["menosDesabilitado"] is False and inicial["maisDesabilitado"] is False, f"botões: {inicial}")

    # Clique real de mouse no botão A+ (funciona com a sobreposição aberta).
    amb.page.click(mais)
    aguardar(lambda: tamanho()["calculado"] == 24, 4, "A+ aumentar para 24px")
    atual = tamanho()
    verificar(atual["varFonte"] == "24px", f"variável de fonte: {atual}")
    verificar(atual["status"] == "Texto aumentado. Tamanho 24.", f"status ao aumentar: {atual['status']!r}")
    aguardar(lambda: amb.sync(popup).get("leitorTamanho") == 24, 5, "tamanho 24 salvo em storage.sync")
    verificar("Modo de leitura aberto." in amb.texto("#status-leitor"), "popup segue indicando o leitor aberto")
    altura = amb.js(
        "() => parseFloat(getComputedStyle(document.querySelector('#integra-reader-root .integra-reader-conteudo p')).lineHeight)"
    )
    verificar(abs(altura / 24 - 1.75) < 0.03, f"entrelinha acompanha o tamanho: {altura}")
    lista = amb.js(
        "() => parseFloat(getComputedStyle(document.querySelector('#integra-reader-root .integra-reader-conteudo li')).fontSize)"
    )
    verificar(lista == 24, f"itens de lista acompanham o tamanho: {lista}")
    amb.screenshot(amb.page, "pagina-leitor-aumentado", full_page=False)

    amb.page.click(menos)
    aguardar(lambda: tamanho()["calculado"] == 22, 4, "A− diminuir para 22px")
    verificar(tamanho()["status"] == "Texto diminuído. Tamanho 22.", f"status ao diminuir: {tamanho()['status']!r}")

    # Fechar e reabrir usa o tamanho salvo.
    amb.page.click(mais)
    aguardar(lambda: amb.sync(popup).get("leitorTamanho") == 24, 5, "tamanho 24 salvo de novo")
    amb.page.keyboard.press("Escape")
    aguardar(lambda: amb.js("() => !document.getElementById('integra-reader-root')"), 5, "fechar com Escape")
    aguardar(lambda: popup.inner_text("#btn-leitor").strip() == "Modo de leitura", 5, "popup atualizar")
    abrir_leitor(amb, popup)
    reaberto = tamanho()
    verificar(reaberto["calculado"] == 24 and reaberto["varFonte"] == "24px", f"reabrir com o tamanho salvo: {reaberto}")
    verificar(reaberto["status"] == "Tamanho do texto: 24.", f"status ao reabrir: {reaberto['status']!r}")

    # Mínimo: 24 -> 22 -> 20 -> 18 -> 16.
    for esperado, texto in ((22, "22"), (20, "20"), (18, "18"), (16, "16")):
        amb.page.click(menos)
        aguardar(lambda e=esperado: tamanho()["calculado"] == e, 4, f"diminuir para {esperado}px")
    minimo = tamanho()
    verificar(minimo["menosDesabilitado"] is True, "A− deveria desabilitar no mínimo (16px)")
    verificar(minimo["maisDesabilitado"] is False, "A+ continua habilitado no mínimo")
    verificar(minimo["status"] == "Texto diminuído. Tamanho 16.", f"status no mínimo: {minimo['status']!r}")
    aguardar(lambda: amb.sync(popup).get("leitorTamanho") == 16, 5, "tamanho mínimo salvo")

    # Máximo: 16 -> ... -> 36 (10 cliques).
    for passo in range(10):
        amb.page.click(mais)
        esperado = 18 + passo * 2
        aguardar(lambda e=esperado: tamanho()["calculado"] == e, 4, f"aumentar para {esperado}px")
    maximo = tamanho()
    verificar(maximo["calculado"] == 36, f"máximo de 36px: {maximo}")
    verificar(maximo["maisDesabilitado"] is True, "A+ deveria desabilitar no máximo (36px)")
    verificar(maximo["menosDesabilitado"] is False, "A− continua habilitado no máximo")
    verificar(maximo["status"] == "Texto aumentado. Tamanho 36.", f"status no máximo: {maximo['status']!r}")
    aguardar(lambda: amb.sync(popup).get("leitorTamanho") == 36, 5, "tamanho máximo salvo")
    amb.screenshot(amb.page, "pagina-leitor-maximo", full_page=False)


@caso("leitor_fechar_formas")
def _(amb):
    popup = preparar_app(amb)
    html_antes = amb.js("() => document.body.innerHTML")

    def fechado(descricao):
        aguardar(lambda: amb.js("() => !document.getElementById('integra-reader-root')"), 5, descricao + ": raiz removida")
        aguardar(lambda: popup.inner_text("#btn-leitor").strip() == "Modo de leitura", 5, descricao + ": popup atualizado")
        estado = amb.js(
            "() => ({ classe: document.documentElement.className, inerte: document.body.hasAttribute('inert'), oculto: document.body.getAttribute('aria-hidden') })"
        )
        verificar("integra-leitor-ativo" not in estado["classe"].split(), f"{descricao}: classe deveria sair")
        verificar(estado["inerte"] is False and estado["oculto"] is None, f"{descricao}: body deveria ser restaurado: {estado}")

    # 1) Escape.
    abrir_leitor(amb, popup)
    amb.page.keyboard.press("Escape")
    fechado("Escape")

    # 2) Botão "Sair da leitura" com clique real.
    abrir_leitor(amb, popup)
    amb.page.click('#integra-reader-root [data-acao="sair"]')
    fechado("botão Sair da leitura")

    # 3) Botão do popup.
    abrir_leitor(amb, popup)
    popup.click("#btn-leitor")
    fechado("botão do popup")
    verificar(popup.get_attribute("#btn-leitor", "aria-pressed") == "false", "aria-pressed volta a false")
    verificar(amb.texto("#status-leitor") == "", "status do leitor limpo após fechar pelo popup")

    # 4) Armadilha de foco (Tab/Shift+Tab) dentro do leitor. A ordem de foco é
    # a do DOM: botões da barra (A−, A+, Sair da leitura) e depois os links do
    # conteúdo (Saiba mais, jardinagem); o Tab dá a volta no fim.
    abrir_leitor(amb, popup)
    descricao_foco = (
        "() => { const a = document.activeElement; if (!a) return '';"
        " const acao = a.getAttribute('data-acao'); if (acao) return acao;"
        " return (a.textContent || a.tagName || '').trim().slice(0, 30); }"
    )
    sequencia = []
    for _ in range(6):
        amb.page.keyboard.press("Tab")
        sequencia.append(amb.js(descricao_foco))
    verificar(sequencia == ["diminuir", "aumentar", "sair", "Saiba mais", "jardinagem", "diminuir"],
              f"Tab deveria percorrer botões e links do leitor e voltar ao início: {sequencia}")
    amb.page.keyboard.press("Shift+Tab")
    verificar(amb.js(descricao_foco) == "jardinagem",
              f"Shift+Tab no primeiro item deveria ir para o último (último link): {amb.js(descricao_foco)!r}")
    amb.page.keyboard.press("Tab")
    verificar(amb.js(descricao_foco) == "diminuir", "Tab no último link deveria voltar ao primeiro botão")
    verificar(amb.js("() => document.getElementById('integra-reader-root').contains(document.activeElement)"),
              "o foco não deveria escapar do leitor")
    for _ in range(3):
        amb.page.keyboard.press("Shift+Tab")
    verificar(amb.js(descricao_foco) == "sair", f"foco deveria estar em Sair da leitura: {amb.js(descricao_foco)!r}")
    amb.page.keyboard.press("Escape")
    fechado("Escape com foco nos botões")

    verificar(amb.js("() => document.body.innerHTML") == html_antes, "abrir/fechar várias vezes não altera o body original")


@caso("leitor_com_zoom_contraste_cursor")
def _(amb):
    popup = preparar_app(amb)

    popup.click("#mais")
    aguardar(lambda: zoom_html(amb) == "1.15", 5, "zoom 1.15")
    popup.click("#mais")
    aguardar(lambda: zoom_html(amb) == "1.3", 5, "zoom 1.3")
    popup.click("#contraste")
    aguardar(lambda: "integra-contraste" in classe_html(amb), 5, "alto contraste aplicado")
    popup.click("#cursor-amarelo")
    aguardar(lambda: "integra-cursor-amarelo" in classe_html(amb), 5, "cursor amarelo aplicado")

    abrir_leitor(amb, popup)
    estado = amb.js(
        """() => {
            const classe = document.documentElement.className.split(/\\s+/);
            return { zoom: document.documentElement.style.zoom || '', classe };
        }"""
    )
    verificar(estado["zoom"] == "", f"o zoom deveria ficar suspenso com o leitor aberto: {estado['zoom']!r}")
    for esperada in ("integra-leitor-ativo", "integra-contraste", "integra-cursor-amarelo"):
        verificar(esperada in estado["classe"], f"classe {esperada} deveria coexistir: {estado['classe']}")

    # Cores do leitor em alto contraste.
    cores = amb.js(
        """() => {
            const p = getComputedStyle(document.querySelector('#integra-reader-root .integra-reader-conteudo p'));
            const rolagem = getComputedStyle(document.querySelector('#integra-reader-root .integra-reader-rolagem'));
            const titulo = getComputedStyle(document.getElementById('integra-reader-titulo'));
            const link = getComputedStyle(document.querySelector('#integra-reader-root .integra-reader-conteudo a'));
            return {
                texto: p.color, fundo: rolagem.backgroundColor, titulo: titulo.color, link: link.color,
                cursorParagrafo: p.cursor, cursorBotao: getComputedStyle(document.querySelector('#integra-reader-root .integra-reader-btn')).cursor
            };
        }"""
    )
    verificar(cores["texto"] == "rgb(255, 255, 255)", f"texto branco no alto contraste: {cores}")
    verificar(cores["fundo"] == "rgb(0, 0, 0)", f"fundo preto no alto contraste: {cores}")
    verificar(cores["titulo"] == "rgb(255, 255, 255)", f"título branco: {cores}")
    verificar(cores["link"] == "rgb(255, 255, 0)", f"links amarelos: {cores}")
    verificar("amarelo-seta.png" in cores["cursorParagrafo"], f"cursor personalizado no texto do leitor: {cores['cursorParagrafo']!r}")
    # Com o cursor personalizado ligado, os botões do leitor (que ficam dentro
    # da página) usam a mão amarela com "pointer" como reserva.
    verificar(
        "amarelo-mao.png" in cores["cursorBotao"] and cores["cursorBotao"].rstrip().endswith("pointer"),
        f"botões do leitor deveriam usar a mão personalizada com reserva pointer: {cores['cursorBotao']!r}",
    )

    texto = contraste(amb, "#integra-reader-root .integra-reader-conteudo p", "#integra-reader-root .integra-reader-rolagem")
    verificar(texto["ratio"] >= 7, f"contraste do texto no alto contraste deveria ser ≥ 7: {texto}")
    link = contraste(amb, "#integra-reader-root .integra-reader-conteudo a", "#integra-reader-root .integra-reader-rolagem")
    verificar(link["ratio"] >= 7, f"contraste do link no alto contraste deveria ser ≥ 7: {link}")
    amb.screenshot(amb.page, "pagina-leitor-contraste", full_page=False)

    # Fechar o leitor devolve o zoom; contraste e cursor continuam.
    amb.page.keyboard.press("Escape")
    aguardar(lambda: amb.js("() => !document.getElementById('integra-reader-root')"), 5, "fechar o leitor")
    aguardar(lambda: zoom_html(amb) == "1.3", 5, "zoom 1.3 restaurado")
    classes = classe_html(amb)
    verificar("integra-contraste" in classes and "integra-cursor-amarelo" in classes, f"demais recursos continuam: {classes}")


@caso("leitor_sem_conteudo")
def _(amb):
    popup = preparar_app(amb)
    amb.navegar("/vazia.html")
    popup.reload(wait_until="load")
    popup.wait_for_selector("#tela-app:not([hidden])", timeout=8000)
    aguardar(lambda: not popup.is_disabled("#btn-leitor"), 6, "página responder ao popup")

    popup.click("#btn-leitor")
    aguardar(
        lambda: "Não foi possível identificar o conteúdo principal desta página." in (amb.texto("#status-leitor")),
        6,
        "mensagem amigável quando não há conteúdo principal",
    )
    verificar(amb.texto("#status-leitor") == "Não foi possível identificar o conteúdo principal desta página.",
              f"texto exato: {amb.texto('#status-leitor')!r}")
    verificar("erro" in (popup.get_attribute("#status-leitor", "class") or ""), "mensagem como erro")
    verificar(popup.inner_text("#btn-leitor").strip() == "Modo de leitura", "botão continua Modo de leitura")
    verificar(popup.get_attribute("#btn-leitor", "aria-pressed") == "false", "leitor não abriu")
    estado = amb.js(
        """() => ({ raiz: Boolean(document.getElementById('integra-reader-root')), classe: document.documentElement.className, inerte: document.body.hasAttribute('inert') })"""
    )
    verificar(estado["raiz"] is False and "integra-leitor-ativo" not in estado["classe"].split() and estado["inerte"] is False,
              f"nada deveria ser aberto: {estado}")

    direto = amb.mundo.avaliar("INTEGRA.reader.abrir(INTEGRA.settings.PADRAO)")
    verificar(direto.get("ok") is False and direto.get("ativo") is False, f"abrir direto deveria falhar: {direto}")
    verificar(direto.get("motivo") == "sem_conteudo", f"motivo: {direto}")
    verificar(direto.get("erro") == "Não foi possível identificar o conteúdo principal desta página.", f"erro: {direto}")
    amb.screenshot(popup, "popup-leitor-sem-conteudo", full_page=False)

    # Navegar para uma página com conteúdo limpa a mensagem e permite abrir.
    amb.navegar("/artigo.html")
    popup.reload(wait_until="load")
    popup.wait_for_selector("#tela-app:not([hidden])", timeout=8000)
    aguardar(lambda: not popup.is_disabled("#btn-leitor"), 6, "página com artigo responder")
    verificar(amb.texto("#status-leitor") == "", "mensagem antiga não deveria reaparecer")
    abrir_leitor(amb, popup)


@caso("leitor_com_fala")
def _(amb):
    popup = preparar_app(amb)
    amb.mundo.instalar_fala()
    abrir_leitor(amb, popup)

    popup.click("#falar")
    aguardar(lambda: popup.inner_text("#falar").strip() == "Pausar leitura", 6, "fala iniciar dentro do leitor")
    aguardar(lambda: "trecho 1 de" in (popup.text_content("#status-fala") or ""), 5, "status da fala no leitor")

    estado = amb.mundo.estado_fala()
    verificar(estado["status"] == "lendo" and estado["indice"] == 0, f"lendo no leitor: {estado}")
    total = estado["total"]
    verificar(total >= 10, f"o leitor tem vários trechos: {total}")

    resumo = amb.mundo.resumo_falas()
    verificar(resumo["total"] == 1, "uma fala até agora")
    verificar(resumo["itens"][0]["text"] == "Cuidar de plantas em casa",
              f"primeiro trecho é o título do leitor: {resumo['itens'][0]['text']!r}")
    verificar(resumo["itens"][0]["voice"]["name"] == "Luciana", "voz pt-BR no leitor")

    dentro = amb.js(
        """() => {
            const el = document.querySelector('#integra-reader-root .integra-lendo');
            return el ? { id: el.id, texto: el.textContent.trim() } : null;
        }"""
    )
    verificar(dentro and dentro["id"] == "integra-reader-titulo", f"destaque no título do leitor: {dentro}")

    # Próximo trecho: assinatura (a linha de origem fica de fora).
    amb.mundo.concluir(1)
    aguardar(lambda: amb.mundo.estado_fala()["indice"] == 1, 4, "segundo trecho")
    destaque = amb.js(
        """() => {
            const el = document.querySelector('#integra-reader-root .integra-lendo');
            return el ? { classe: el.className, texto: el.textContent.trim() } : null;
        }"""
    )
    verificar(destaque and "Por Redação" in destaque["texto"], f"segundo trecho é a assinatura: {destaque}")
    verificar(destaque["classe"] != "integra-reader-fonte", "a linha de origem não deve ser lida")
    amb.screenshot(amb.page, "pagina-leitor-fala", full_page=False)

    # Terceiro trecho: primeiro parágrafo dentro do leitor.
    amb.mundo.concluir(1)
    aguardar(lambda: amb.mundo.estado_fala()["indice"] == 2, 4, "terceiro trecho")
    terceiro = amb.js(
        """() => {
            const el = document.querySelector('#integra-reader-root .integra-lendo');
            return el ? { texto: el.textContent.trim().slice(0, 40), dentroDoLeitor: document.getElementById('integra-reader-root').contains(el) } : null;
        }"""
    )
    verificar(terceiro and terceiro["dentroDoLeitor"] and terceiro["texto"].startswith("Ter plantas em casa"),
              f"terceiro trecho deveria ser o primeiro parágrafo do leitor: {terceiro}")

    # Concluir o restante.
    amb.mundo.concluir(total - 2)
    aguardar(lambda: amb.mundo.estado_fala()["status"] == "parado", 4, "leitura concluir")
    aguardar(lambda: popup.inner_text("#falar").strip() == "Iniciar leitura em voz alta", 5, "botão voltar a Iniciar")
    esperar_texto(popup, "#status-fala", "Leitura parada.")
    verificar(_destaque(amb) is None, "sem destaque ao terminar")
    verificar(amb.js("() => Boolean(document.getElementById('integra-reader-root'))"), "o leitor continua aberto")
    verificar(popup.inner_text("#btn-leitor").strip() == "Sair do modo de leitura", "popup segue indicando o leitor")
    aviso = _aviso(amb)
    verificar(aviso and aviso["texto"] == "Leitura concluída.", f"aviso de conclusão: {aviso}")

    itens = amb.mundo.resumo_falas()["itens"]
    junto = "\n".join(item["text"] for item in itens)
    for proibido in ("Conteúdo de 127.0.0.1", "Modo de leitura", "A−", "Sair da leitura", "PUBLICIDADE",
                     "Usamos cookies", "Leia também", "Comentários", "Jornal Teste", "Receba novidades"):
        verificar(proibido not in junto, f"o leitor não deveria ler {proibido!r}")
    for esperado in ("Ter plantas em casa traz bem-estar", "Regue apenas quando a terra estiver seca.",
                     "Quem planta com carinho colhe flores.", "jardinagem"):
        verificar(esperado in junto, f"o leitor deveria ler {esperado!r}")
    verificar(len(itens) == total, f"todas as falas registradas: {len(itens)} de {total}")


@caso("leitor_e_fala_exclusivos")
def _(amb):
    popup = preparar_app(amb)
    amb.mundo.instalar_fala()

    # Fala na página normal; abrir o leitor para a fala.
    _iniciar(popup)
    verificar(_destaque(amb) is not None, "fala ativa na página normal")
    canceladas_antes = amb.mundo.resumo_falas()["canceladas"]

    popup.click("#btn-leitor")
    aguardar(lambda: amb.js("() => Boolean(document.getElementById('integra-reader-root'))"), 6, "leitor abrir")
    aguardar(lambda: amb.mundo.estado_fala()["status"] == "parado", 5, "abrir o leitor deveria parar a fala")
    verificar(amb.mundo.estado_fala()["total"] == 0 and amb.mundo.estado_fala()["indice"] == -1, "fala zerada")
    verificar(amb.mundo.resumo_falas()["canceladas"] > canceladas_antes, "síntese cancelada")
    verificar(_destaque(amb) is None, "destaque removido")
    aguardar(lambda: popup.inner_text("#falar").strip() == "Iniciar leitura em voz alta", 5, "botão de fala voltar")
    esperar_texto(popup, "#status-fala", "Leitura parada.")
    verificar(not popup.is_visible("#parar-leitura"), "Parar leitura oculto")

    # Fala dentro do leitor; sair pelo botão do leitor para a fala.
    popup.click("#falar")
    aguardar(lambda: popup.inner_text("#falar").strip() == "Pausar leitura", 6, "fala iniciar no leitor")
    aguardar(lambda: "trecho 1 de" in (popup.text_content("#status-fala") or ""), 5, "status no leitor")
    verificar(amb.mundo.estado_fala()["status"] == "lendo", "lendo no leitor")
    canceladas_antes = amb.mundo.resumo_falas()["canceladas"]
    amb.page.click('#integra-reader-root [data-acao="sair"]')
    aguardar(lambda: amb.js("() => !document.getElementById('integra-reader-root')"), 5, "leitor fechar")
    aguardar(lambda: amb.mundo.estado_fala()["status"] == "parado", 5, "sair do leitor deveria parar a fala")
    verificar(amb.mundo.resumo_falas()["canceladas"] > canceladas_antes, "síntese cancelada ao sair do leitor")
    verificar(_destaque(amb) is None, "sem destaque")
    aguardar(lambda: popup.inner_text("#btn-leitor").strip() == "Modo de leitura", 5, "popup atualizar leitor")
    aguardar(lambda: popup.inner_text("#falar").strip() == "Iniciar leitura em voz alta", 5, "popup atualizar fala")
    esperar_texto(popup, "#status-fala", "Leitura parada.")
    verificar(amb.texto("#status-leitor") == "", f"status do leitor limpo: {amb.texto('#status-leitor')!r}")
    verificar(not popup.is_visible("#parar-leitura"), "Parar leitura oculto")
    time.sleep(0.2)

    # Fechar o leitor pelo popup também para a fala.
    popup.click("#btn-leitor")
    aguardar(lambda: amb.js("() => Boolean(document.getElementById('integra-reader-root'))"), 6, "leitor abrir de novo")
    aguardar(lambda: popup.inner_text("#btn-leitor").strip() == "Sair do modo de leitura", 5, "popup indicar aberto")
    popup.click("#falar")
    aguardar(lambda: amb.mundo.estado_fala()["status"] == "lendo", 5, "fala no leitor de novo")
    popup.click("#btn-leitor")
    aguardar(lambda: amb.js("() => !document.getElementById('integra-reader-root')"), 6, "popup fechar o leitor")
    aguardar(lambda: amb.mundo.estado_fala()["status"] == "parado", 5, "fala parar ao fechar pelo popup")
    aguardar(lambda: popup.inner_text("#falar").strip() == "Iniciar leitura em voz alta", 5, "popup atualizar fala")
    esperar_texto(popup, "#status-fala", "Leitura parada.")
    verificar(popup.inner_text("#btn-leitor").strip() == "Modo de leitura", "popup atualizar leitor")
