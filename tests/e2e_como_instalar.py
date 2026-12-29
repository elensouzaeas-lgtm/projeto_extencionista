"""Testa a página pública Como instalar a Integra (gerenciador/como-instalar.html)."""
import sys
import tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright

RAIZ = Path(__file__).resolve().parent.parent
PAGINA = (RAIZ / "gerenciador" / "como-instalar.html").as_uri()
BOAS_VINDAS = (RAIZ / "gerenciador" / "boas-vindas.html").as_uri()
SAIDA = Path(tempfile.gettempdir()) / "integra-como-instalar-artefatos"
SAIDA.mkdir(parents=True, exist_ok=True)
NAVS = [("edge", "Microsoft Edge", "edge://extensions"),
        ("chrome", "Google Chrome", "chrome://extensions"),
        ("brave", "Brave", "brave://extensions"),
        ("opera", "Opera", "opera://extensions"),
        ("firefox", "Mozilla Firefox", "about:debugging#/runtime/this-firefox")]
resultados = []
falhas = []


def ok(cond, msg):
    cond = bool(cond)
    resultados.append((cond, msg))
    if not cond:
        falhas.append(msg)
    print(("PASS  " if cond else "FALHA ") + msg)


with sync_playwright() as p:
    navegador = p.chromium.launch()
    pagina = navegador.new_page(viewport={"width": 1100, "height": 900})
    erros = []
    pagina.on("pageerror", lambda e: erros.append(str(e)))
    pagina.on("console", lambda m: erros.append(m.text) if m.type == "error" else None)
    pagina.goto(PAGINA)
    ok("Como instalar a Integra no seu navegador" in pagina.locator("#titulo-inicio").inner_text(),
       "pagina abre na tela inicial")
    ok(pagina.locator(".opcao:visible").count() == 5, "tela inicial mostra os 5 navegadores")
    ok(pagina.locator(".tutorial:visible").count() == 0, "nenhum tutorial aparece na tela inicial")
    ok(pagina.locator("#inicio").is_visible(), "bloco inicial visivel")
    ok(pagina.locator("header img").evaluate("i => i.complete && i.naturalWidth > 0"), "icone do topo carregou")
    ok("Você não precisa baixar nenhum programa" in pagina.locator("#inicio").inner_text(),
       "tela inicial avisa que nao precisa baixar programa")
    pagina.screenshot(path=str(SAIDA / "home_desktop.png"), full_page=True)

    for ident, nome, url in NAVS:
        botao = pagina.locator('[data-nav="%s"]' % ident)
        ok(botao.is_visible(), "botao %s visivel" % nome)
        botao.click()
        alvo = pagina.locator("#tutorial-" + ident)
        ok(alvo.is_visible(), "clicar em %s abre o tutorial" % nome)
        ok(not pagina.locator("#inicio").is_visible(), "tela inicial fica escondida no tutorial %s" % nome)
        ok(pagina.locator(".tutorial:visible").count() == 1, "so um tutorial visivel em %s" % nome)
        txt = alvo.inner_text()
        ok(nome in txt, "tutorial %s cita o nome do navegador" % nome)
        ok(url in txt, "tutorial %s ensina o endereco %s" % (nome, url))
        ok("Voltar aos navegadores" in txt, "tutorial %s tem o botao de voltar" % nome)
        baixar = alvo.locator("a.baixar")
        ok(baixar.count() == 1, "tutorial %s tem link de download" % nome)
        if baixar.count():
            href = baixar.get_attribute("href") or ""
            ok(href.endswith("integra-2.1.0-%s.zip" % ident), "link de download de %s aponta para o pacote certo: %s" % (nome, href))
            ok(href.startswith("https://github.com/elensouzaeas-lgtm/projeto_extencionista/releases/download/v2.1.0/"),
               "link de download de %s usa a Release v2.1.0" % nome)
        ok(pagina.evaluate("document.activeElement && document.activeElement.id") == "tutorial-" + ident,
           "foco vai para o tutorial %s" % nome)
        ok(pagina.locator("header img").evaluate("i => i.complete && i.naturalWidth > 0"), "icone do topo continua carregado")
        if ident == "chrome":
            pagina.screenshot(path=str(SAIDA / "tutorial_chrome.png"), full_page=True)
        if ident == "firefox":
            ok("apaga complementos temporários quando é fechado" in txt, "tutorial Firefox avisa do complemento temporario")
            pagina.screenshot(path=str(SAIDA / "tutorial_firefox.png"), full_page=True)
        alvo.locator("[data-voltar]").click()
        ok(pagina.locator("#inicio").is_visible(), "Voltar aos navegadores retorna a tela inicial em %s" % nome)
        ok(pagina.locator(".tutorial:visible").count() == 0, "tutoriais escondidos depois de voltar de %s" % nome)
        ok(pagina.evaluate("document.activeElement && document.activeElement.getAttribute('data-nav')") == ident,
           "foco volta para o botao de %s" % nome)

    # Escape tambem volta
    pagina.locator('[data-nav="firefox"]').click()
    ok(pagina.locator("#tutorial-firefox").is_visible(), "atalho para testar Escape abriu o tutorial")
    pagina.keyboard.press("Escape")
    ok(pagina.locator("#inicio").is_visible(), "Escape retorna para a tela inicial")
    ok(pagina.locator(".tutorial:visible").count() == 0, "Escape esconde os tutoriais")
    ok(pagina.evaluate("document.activeElement && document.activeElement.getAttribute('data-nav')") == "firefox",
       "Escape devolve o foco ao botao")
    # Escape na tela inicial nao quebra nada
    pagina.keyboard.press("Escape")
    ok(pagina.locator("#inicio").is_visible(), "Escape na tela inicial nao muda nada")

    # links para outros botoes continuam funcionando depois de voltar
    pagina.locator('[data-nav="edge"]').click()
    pagina.locator("#tutorial-edge [data-voltar]").click()
    pagina.locator('[data-nav="opera"]').click()
    ok(pagina.locator("#tutorial-opera").is_visible(), "dá para abrir outro navegador depois de voltar")

    # foco visivel: :focus-visible deve funcionar via teclado
    pagina.locator("#tutorial-opera [data-voltar]").click()
    pagina.keyboard.press("Tab")
    ok(pagina.evaluate("getComputedStyle(document.activeElement).outlineStyle") != "none",
       "primeiro elemento focavel por teclado mostra contorno visivel")

    # mobile
    mob = navegador.new_page(viewport={"width": 390, "height": 844})
    mob.goto(PAGINA)
    largura_ok = mob.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1")
    ok(largura_ok, "sem rolagem lateral na largura de celular (tela inicial)")
    for i in range(mob.locator(".opcao").count()):
        h = mob.locator(".opcao").nth(i).bounding_box()["height"]
        if h < 44:
            ok(False, "opcao %d menor que 44px: %s" % (i, h))
            break
    else:
        ok(True, "botoes de navegador tem pelo menos 44px de altura no celular")
    mob.locator('[data-nav="chrome"]').click()
    ok(mob.locator("#tutorial-chrome").is_visible(), "tutorial abre no celular")
    ok(mob.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1"),
       "sem rolagem lateral no tutorial do celular")
    hvoltar = mob.locator("#tutorial-chrome [data-voltar]").bounding_box()["height"]
    ok(hvoltar >= 44, "botao Voltar aos navegadores tem pelo menos 44px: %s" % hvoltar)
    mob.screenshot(path=str(SAIDA / "tutorial_chrome_mobile.png"), full_page=True)
    mob.locator("#tutorial-chrome [data-voltar]").click()
    ok(mob.locator("#inicio").is_visible(), "Voltar aos navegadores funciona no celular")

    # pagina de boas-vindas aponta para a pagina nova
    pv = navegador.new_page(viewport={"width": 1100, "height": 900})
    pv.goto(BOAS_VINDAS)
    link = pv.locator('a[href="como-instalar.html"]')
    ok(link.count() >= 1, "boas-vindas tem link para como-instalar.html")
    texto_bv = pv.locator("body").inner_text()
    ok("A instalação é feita à mão" in texto_bv, "boas-vindas explica que a instalacao e manual")
    ok("Voltar aos navegadores" in texto_bv, "boas-vindas explica o botao Voltar aos navegadores")
    ok("Integra - instalar em outro navegador" not in texto_bv, "boas-vindas nao fala mais no atalho antigo")
    link.first.click()
    pv.wait_for_load_state()
    ok(pv.url.endswith("gerenciador/como-instalar.html"), "link de boas-vindas abre a pagina nova")

    ok(erros == [], "sem erros de JavaScript: %r" % erros)
    navegador.close()

print("\n==== RESUMO ====")
print("%d/%d verificacoes passaram" % (len(resultados) - len(falhas), len(resultados)))
print("Capturas em:", SAIDA)
for f in falhas:
    print("FALHA:", f)
sys.exit(1 if falhas else 0)
