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
RELEASE = "https://github.com/elensouzaeas-lgtm/projeto_extencionista/releases/download/"
SISTEMAS = [
    ("windows", "Windows", "Instalar no Windows", "Windows"),
    ("macos", "Mac", "Instalar no Mac (macOS)", "Mac"),
    ("linux", "Linux", "Instalar no Linux", "Linux"),
]
NAVS = [
    ("edge", "Microsoft Edge", "edge://extensions"),
    ("chrome", "Google Chrome", "chrome://extensions"),
    ("brave", "Brave", "brave://extensions"),
    ("opera", "Opera", "opera://extensions"),
    ("firefox", "Mozilla Firefox", "about:debugging#/runtime/this-firefox"),
]
resultados = []
falhas = []


def ok(cond, msg):
    cond = bool(cond)
    resultados.append((cond, msg))
    if not cond:
        falhas.append(msg)
    print(("PASS  " if cond else "FALHA ") + msg)


def extracao_esperada(sid, ident):
    if sid == "windows":
        return ["Extrair tudo", "Extrair", ".zip"]
    if sid == "macos":
        return ["dois cliques", "descompactar", ".zip"]
    return ["Extrair para", "integra-%s" % ident, "unzip integra-2.1.0-%s.zip -d integra-%s" % (ident, ident)]


with sync_playwright() as p:
    navegador = p.chromium.launch()
    pagina = navegador.new_page(viewport={"width": 1100, "height": 900})
    erros = []
    pagina.on("pageerror", lambda e: erros.append(str(e)))
    pagina.on("console", lambda m: erros.append(m.text) if m.type == "error" else None)
    pagina.goto(PAGINA)

    # Tela inicial: escolha do sistema e aviso bem visível do .exe
    ok("Como instalar a Integra" in pagina.locator("#titulo-inicio").inner_text(),
       "pagina abre na tela inicial")
    ok(pagina.locator(".opcao:visible").count() == 3, "tela inicial mostra os 3 sistemas")
    ok(pagina.locator(".tutorial:visible").count() == 0, "nenhum tutorial aparece na tela inicial")
    ok(pagina.locator(".sistema:visible").count() == 0, "nenhuma lista de navegador aparece na tela inicial")
    ok(pagina.locator("#inicio").is_visible(), "bloco inicial visivel")
    ok(pagina.locator("header img").evaluate("i => i.complete && i.naturalWidth > 0"), "icone do topo carregou")
    texto_inicio = pagina.locator("#inicio").inner_text()
    ok("O arquivo .exe só funciona no Windows." in texto_inicio,
       "tela inicial avisa em destaque que o .exe so funciona no Windows")
    ok("IntegraGerenciador.exe" in texto_inicio and "No Mac e no Linux" in texto_inicio,
       "tela inicial explica que Mac e Linux usam o .zip")
    rotulos_sistema = {"windows": "Windows", "macos": "macOS (Mac)", "linux": "Linux"}
    for sid, rotulo, _, _ in SISTEMAS:
        botao = pagina.locator('[data-escolher="%s"]' % sid)
        ok(botao.is_visible(), "botao do sistema %s visivel" % rotulo)
        ok(botao.locator(".nome").inner_text() == rotulos_sistema[sid],
           "botao do sistema %s tem o rotulo certo" % rotulo)
    ok(pagina.locator(".opcao:visible a, #inicio a.baixar").count() == 0,
       "tela inicial nao oferece download direto de .exe")
    pagina.screenshot(path=str(SAIDA / "home_desktop.png"), full_page=True)

    # Cada sistema: lista de navegadores, avisos e os cinco tutoriais manuais
    for sid, rotulo, titulo, nome_no_tutorial in SISTEMAS:
        botao_sistema = pagina.locator('[data-escolher="%s"]' % sid)
        botao_sistema.click()
        secao = pagina.locator("#sistema-" + sid)
        ok(secao.is_visible(), "clicar em %s abre a lista de navegadores" % rotulo)
        ok(not pagina.locator("#inicio").is_visible(), "tela inicial fica escondida em %s" % rotulo)
        ok(pagina.locator(".sistema:visible").count() == 1, "so um sistema visivel em %s" % rotulo)
        ok(pagina.locator(".tutorial:visible").count() == 0, "nenhum tutorial aberto ao escolher %s" % rotulo)
        ok(secao.locator("h2").inner_text() == titulo, "titulo do sistema %s correto" % rotulo)
        ok(pagina.title() == "Integra — Instalar no " + rotulo, "titulo da aba atualizado em %s" % rotulo)
        ok(pagina.evaluate("document.activeElement && document.activeElement.id") == "sistema-" + sid,
           "foco vai para a lista de %s" % rotulo)
        ok(secao.locator(".opcao:visible").count() == 5, "sistema %s mostra 5 navegadores" % rotulo)
        for ident, nome, _ in NAVS:
            botao_nav = secao.locator('[data-nav="%s"]' % ident)
            ok(botao_nav.is_visible(), "botao %s visivel em %s" % (nome, rotulo))
            ok(botao_nav.locator(".acao").inner_text() == "Ver passo a passo",
               "botao %s chama para ver o passo a passo em %s" % (nome, rotulo))

        textoSecao = secao.inner_text()
        if sid == "windows":
            caixa_mgr = secao.locator("#caixa-gerenciador")
            ok(caixa_mgr.is_visible(), "Windows mostra a caixa do gerenciador .exe")
            tmgr = caixa_mgr.inner_text()
            ok("opcional" in tmgr and "só funciona no Windows" in tmgr,
               "caixa do gerenciador avisa que e opcional e so para Windows")
            ok("No Mac e no Linux, este arquivo não abre" in tmgr,
               "caixa do gerenciador avisa que nao abre no Mac nem no Linux")
            link_mgr = caixa_mgr.locator('a[href$="/IntegraGerenciador.exe"]')
            ok(link_mgr.count() == 1, "Windows tem link de download do gerenciador .exe")
            if link_mgr.count():
                ok(link_mgr.first.get_attribute("href") == RELEASE + "gerenciador-v1.2.0/IntegraGerenciador.exe",
                   "link do gerenciador aponta para a Release 1.2.0")
                ok(link_mgr.first.is_visible(), "link do gerenciador visivel")
            ok(secao.locator("#caixa-safari").count() == 0, "Windows nao mostra a caixa do Safari")
        elif sid == "macos":
            ok("No Mac, não use arquivo .exe." in textoSecao, "Mac avisa para nao usar arquivo .exe")
            ok("só funciona no Windows" in textoSecao, "Mac repete que o .exe so funciona no Windows")
            ok(secao.locator('a[href$=".exe"]').count() == 0, "Mac nao oferece download de .exe")
            caixa_safari = secao.locator("#caixa-safari")
            ok(caixa_safari.is_visible(), "Mac mostra a caixa do Safari")
            tsafari = caixa_safari.inner_text()
            ok("Safari" in tsafari and "Xcode" in tsafari, "caixa do Safari explica que precisa do Xcode")
            link_safari = caixa_safari.locator('a[href$="docs/instalacao.md#safari-macos--xcode"]')
            ok(link_safari.count() == 1, "caixa do Safari aponta para a documentacao no titulo certo")
            ok(secao.locator("#caixa-gerenciador").count() == 0, "Mac nao mostra a caixa do gerenciador")
        else:
            ok("No Linux, não use arquivo .exe." in textoSecao, "Linux avisa para nao usar arquivo .exe")
            ok("só funciona no Windows" in textoSecao, "Linux repete que o .exe so funciona no Windows")
            ok(secao.locator('a[href$=".exe"]').count() == 0, "Linux nao oferece download de .exe")
            ok(secao.locator("#caixa-gerenciador").count() == 0, "Linux nao mostra a caixa do gerenciador")
            ok(secao.locator("#caixa-safari").count() == 0, "Linux nao mostra a caixa do Safari")

        pagina.screenshot(path=str(SAIDA / ("sistema_%s.png" % sid)), full_page=True)

        for ident, nome, url in NAVS:
            botao_nav = secao.locator('[data-nav="%s"]' % ident)
            botao_nav.click()
            alvo = pagina.locator("#tutorial-" + ident)
            ok(alvo.is_visible(), "clicar em %s (%s) abre o tutorial" % (nome, rotulo))
            ok(not pagina.locator("#inicio").is_visible(), "tela inicial escondida no tutorial %s (%s)" % (nome, rotulo))
            ok(pagina.locator(".sistema:visible").count() == 0, "lista de sistemas escondida no tutorial %s (%s)" % (nome, rotulo))
            ok(pagina.locator(".tutorial:visible").count() == 1, "so um tutorial visivel em %s (%s)" % (nome, rotulo))
            ok(nome in alvo.locator("h2").inner_text(), "tutorial %s (%s) cita o navegador" % (nome, rotulo))
            ok(alvo.locator("[data-nome-sistema]").inner_text() == nome_no_tutorial,
               "tutorial %s diz que o passo a passo e para %s" % (nome, rotulo))
            ok(url in alvo.inner_text(), "tutorial %s ensina o endereco %s" % (nome, url))
            ok("Voltar aos navegadores" in alvo.locator("[data-voltar]").inner_text(),
               "tutorial %s (%s) tem botao Voltar aos navegadores" % (nome, rotulo))
            baixar = alvo.locator("a.baixar")
            ok(baixar.count() == 1, "tutorial %s (%s) tem link de download" % (nome, rotulo))
            if baixar.count():
                href = baixar.get_attribute("href") or ""
                ok(href.endswith("integra-2.1.0-%s.zip" % ident),
                   "download de %s (%s) aponta para o zip certo: %s" % (nome, rotulo, href))
                ok(href.startswith(RELEASE + "v2.1.0/"),
                   "download de %s (%s) usa a Release v2.1.0" % (nome, rotulo))
            visiveis = alvo.locator("[data-so]:visible")
            ok(visiveis.count() == 1, "tutorial %s (%s) mostra so a extracao de %s" % (nome, rotulo, rotulo))
            if visiveis.count() == 1:
                ok(visiveis.first.get_attribute("data-so") == sid,
                   "texto de extracao visivel em %s (%s) e o de %s" % (nome, rotulo, rotulo))
                texto_extracao = visiveis.first.inner_text()
                for termo in extracao_esperada(sid, ident):
                    ok(termo in texto_extracao,
                       "extracao de %s em %s ensina %r" % (nome, rotulo, termo))
                if sid == "linux":
                    ok("unzip integra-2.1.0-%s.zip" % ident in texto_extracao,
                       "extracao de %s no Linux mostra o comando com o arquivo certo" % nome)
            if ident == "firefox":
                ok("apaga complementos temporários quando é fechado" in alvo.inner_text(),
                   "tutorial Firefox (%s) avisa do complemento temporario" % rotulo)
                ok("repita os passos 2 a 4" in alvo.inner_text(),
                   "tutorial Firefox (%s) diz para repetir os passos 2 a 4" % rotulo)
            ok(pagina.evaluate("document.activeElement && document.activeElement.id") == "tutorial-" + ident,
               "foco vai para o tutorial %s (%s)" % (nome, rotulo))
            ok(pagina.title() == "Integra — Instalar no %s (%s)" % (nome, rotulo),
               "titulo da aba no tutorial %s (%s)" % (nome, rotulo))
            ok(pagina.locator("header img").evaluate("i => i.complete && i.naturalWidth > 0"),
               "icone do topo continua carregado em %s (%s)" % (nome, rotulo))
            if sid == "windows" and ident == "chrome":
                pagina.screenshot(path=str(SAIDA / "tutorial_windows_chrome.png"), full_page=True)
            if sid == "macos" and ident == "firefox":
                pagina.screenshot(path=str(SAIDA / "tutorial_macos_firefox.png"), full_page=True)
            if sid == "linux" and ident == "chrome":
                pagina.screenshot(path=str(SAIDA / "tutorial_linux_chrome.png"), full_page=True)
            alvo.locator("[data-voltar]").click()
            ok(secao.is_visible(), "Voltar aos navegadores retorna a lista de %s depois de %s" % (rotulo, nome))
            ok(not pagina.locator("#inicio").is_visible(), "tela inicial continua escondida depois de voltar de %s (%s)" % (nome, rotulo))
            ok(pagina.locator(".tutorial:visible").count() == 0, "tutoriais escondidos depois de voltar de %s (%s)" % (nome, rotulo))
            ok(pagina.evaluate("document.activeElement && document.activeElement.getAttribute('data-nav')") == ident,
               "foco volta para o botao de %s (%s)" % (nome, rotulo))
            ok(pagina.evaluate("document.activeElement && document.activeElement.closest('.sistema') && document.activeElement.closest('.sistema').id") == "sistema-" + sid,
               "foco voltou para o botao de %s na lista certa (%s)" % (nome, rotulo))
            ok(pagina.title() == "Integra — Instalar no " + rotulo,
               "titulo da aba volta ao sistema %s depois de %s" % (rotulo, nome))

        secao.locator("[data-voltar-inicio]").click()
        ok(pagina.locator("#inicio").is_visible(), "Voltar ao inicio retorna a tela inicial depois de %s" % rotulo)
        ok(pagina.locator(".sistema:visible").count() == 0, "lista de %s fechada depois de voltar ao inicio" % rotulo)
        ok(pagina.evaluate("document.activeElement && document.activeElement.getAttribute('data-escolher')") == sid,
           "foco volta para o botao de %s na tela inicial" % rotulo)
        ok(pagina.title() == "Integra — Como instalar", "titulo da aba volta ao inicio depois de %s" % rotulo)

    # Escape volta um nivel por vez: tutorial -> navegadores do sistema -> tela inicial
    pagina.locator('[data-escolher="macos"]').click()
    secao_mac = pagina.locator("#sistema-macos")
    secao_mac.locator('[data-nav="firefox"]').click()
    ok(pagina.locator("#tutorial-firefox").is_visible(), "atalho para testar Escape abriu o tutorial no Mac")
    pagina.keyboard.press("Escape")
    ok(secao_mac.is_visible(), "Escape no tutorial retorna a lista do Mac")
    ok(pagina.locator(".tutorial:visible").count() == 0, "Escape esconde os tutoriais")
    ok(pagina.evaluate("document.activeElement && document.activeElement.getAttribute('data-nav')") == "firefox",
       "Escape no tutorial devolve o foco ao botao do navegador")
    pagina.keyboard.press("Escape")
    ok(pagina.locator("#inicio").is_visible(), "Escape na lista do Mac retorna a tela inicial")
    ok(pagina.locator(".sistema:visible").count() == 0, "Escape esconde as listas de navegadores")
    ok(pagina.evaluate("document.activeElement && document.activeElement.getAttribute('data-escolher')") == "macos",
       "Escape na lista devolve o foco ao botao do sistema")
    pagina.keyboard.press("Escape")
    ok(pagina.locator("#inicio").is_visible(), "Escape na tela inicial nao muda nada")

    # Depois de voltar, dá para escolher outro sistema e outro navegador
    pagina.locator('[data-escolher="linux"]').click()
    pagina.locator("#sistema-linux [data-nav='opera']").click()
    ok(pagina.locator("#tutorial-opera").is_visible(), "dá para abrir Opera no Linux depois de voltar")
    ok(pagina.locator("#tutorial-opera [data-so='linux']").is_visible(), "Opera no Linux mostra a extracao do Linux")
    pagina.locator("#tutorial-opera [data-voltar]").click()
    pagina.locator("#sistema-linux [data-voltar-inicio]").click()
    ok(pagina.locator("#inicio").is_visible(), "fluxo Linux -> Opera -> voltar -> inicio funciona")

    # Foco visível pelo teclado na tela inicial
    foco = navegador.new_page(viewport={"width": 1100, "height": 900})
    foco.goto(PAGINA)
    foco.keyboard.press("Tab")
    ok(foco.evaluate("document.activeElement && document.activeElement.getAttribute('data-escolher')") == "windows",
       "primeiro Tab da tela inicial foca o botao Windows")
    ok(foco.evaluate("getComputedStyle(document.activeElement).outlineStyle") != "none",
       "primeiro elemento focavel por teclado mostra contorno visivel")
    ok(foco.evaluate("parseFloat(getComputedStyle(document.activeElement).outlineWidth) >= 3"),
       "contorno de foco tem pelo menos 3px")
    foco.close()

    # Celular: sem rolagem lateral, alvos de 44px e todos os tutoriais nos tres sistemas
    mob = navegador.new_page(viewport={"width": 390, "height": 844})
    erros_mob = []
    mob.on("pageerror", lambda e: erros_mob.append(str(e)))
    mob.on("console", lambda m: erros_mob.append(m.text) if m.type == "error" else None)
    mob.goto(PAGINA)
    ok(mob.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1"),
       "sem rolagem lateral na largura de celular (tela inicial)")
    alturas = [mob.locator(".opcao").nth(i).bounding_box()["height"] for i in range(3)]
    ok(all(h >= 44 for h in alturas), "botoes de sistema tem pelo menos 44px no celular: %s" % alturas)
    mob.screenshot(path=str(SAIDA / "home_mobile.png"), full_page=True)
    for sid, rotulo, _, _ in SISTEMAS:
        mob.locator('[data-escolher="%s"]' % sid).click()
        secao_m = mob.locator("#sistema-" + sid)
        ok(secao_m.is_visible(), "sistema %s abre no celular" % rotulo)
        ok(mob.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1"),
           "sem rolagem lateral na lista de %s no celular" % rotulo)
        alturas = [secao_m.locator(".opcao").nth(i).bounding_box()["height"] for i in range(5)]
        ok(all(h >= 44 for h in alturas), "botoes de navegador de %s tem pelo menos 44px no celular" % rotulo)
        h_ini = secao_m.locator("[data-voltar-inicio]").bounding_box()["height"]
        ok(h_ini >= 44, "botao Voltar ao inicio de %s tem pelo menos 44px: %s" % (rotulo, h_ini))
        for ident, nome, _ in NAVS:
            secao_m.locator('[data-nav="%s"]' % ident).click()
            alvo_m = mob.locator("#tutorial-" + ident)
            ok(alvo_m.is_visible(), "tutorial %s (%s) abre no celular" % (nome, rotulo))
            ok(mob.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1"),
               "sem rolagem lateral no tutorial %s (%s) no celular" % (nome, rotulo))
            ok(alvo_m.locator("[data-so]:visible").count() == 1,
               "tutorial %s (%s) mostra so a extracao certa no celular" % (nome, rotulo))
            hvoltar = alvo_m.locator("[data-voltar]").bounding_box()["height"]
            ok(hvoltar >= 44, "botao Voltar aos navegadores de %s (%s) tem pelo menos 44px: %s" % (nome, rotulo, hvoltar))
            hbaixar = alvo_m.locator("a.baixar").bounding_box()["height"]
            ok(hbaixar >= 44, "link de download de %s (%s) tem pelo menos 44px: %s" % (nome, rotulo, hbaixar))
            if sid == "linux" and ident == "chrome":
                mob.screenshot(path=str(SAIDA / "tutorial_linux_chrome_mobile.png"), full_page=True)
            if sid == "macos" and ident == "firefox":
                mob.screenshot(path=str(SAIDA / "tutorial_macos_firefox_mobile.png"), full_page=True)
            alvo_m.locator("[data-voltar]").click()
            ok(secao_m.is_visible(), "Voltar aos navegadores funciona no celular em %s (%s)" % (nome, rotulo))
        secao_m.locator("[data-voltar-inicio]").click()
        ok(mob.locator("#inicio").is_visible(), "Voltar ao inicio funciona no celular depois de %s" % rotulo)
    ok(erros_mob == [], "sem erros de JavaScript no celular: %r" % erros_mob)
    mob.close()

    # Página de boas-vindas aponta para a página nova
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
    ok(pv.locator(".opcao:visible").count() == 3, "pagina aberta pelo link mostra os 3 sistemas")
    pv.close()

    ok(erros == [], "sem erros de JavaScript: %r" % erros)
    navegador.close()

print("\n==== RESUMO ====")
print("%d/%d verificacoes passaram" % (len(resultados) - len(falhas), len(resultados)))
print("Capturas em:", SAIDA)
for f in falhas:
    print("FALHA:", f)
sys.exit(1 if falhas else 0)
