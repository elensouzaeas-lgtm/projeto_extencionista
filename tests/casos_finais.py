"""Casos de teste: restaurar configurações, várias abas, página restrita,
build sem Supabase configurado e parada da fala ao navegar."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from casos_fala import _destaque, _iniciar
from casos_leitor import abrir_leitor
from casos_pagina import classe_html, preparar_app, zoom_html
from e2e_playwright import RAIZ, caso, esperar_texto, verificar
from harness import aguardar
from mock_supabase import USUARIO_TESTE_PADRAO

EMAIL = USUARIO_TESTE_PADRAO[0]
TEXTO_RESTAURADO = "Configurações restauradas. Todos os recursos foram desligados."
TEXTO_PAGINA_RESTRITA = (
    "Esta página não permite a extensão. Abra um site comum (que comece com http ou https) "
    "para usar leitura em voz alta, modo de leitura, cursor e tamanho da página."
)


def _sessao(amb, popup):
    return (amb.local(popup) or {}).get("integraAuthSession")


def _preparar_tudo_ligado(amb, popup):
    """Deixa zoom 1.5, contraste, cursor preto, voz 1.4, leitor 30 e fala ativa."""
    for _ in range(3):
        popup.click("#mais")
    aguardar(lambda: zoom_html(amb) == "1.5", 6, "zoom 1.5 na página")
    popup.click("#contraste")
    popup.click("#cursor-preto")
    popup.locator('.btn-velocidade[data-velocidade="1.4"]').click()
    popup.locator("#cursor-preto").scroll_into_view_if_needed()
    amb.definir_sync({"leitorTamanho": 30})
    aguardar(
        lambda: "integra-contraste" in classe_html(amb) and "integra-cursor-preto" in classe_html(amb),
        6,
        "contraste e cursor aplicados",
    )
    aguardar(
        lambda: (amb.sync(popup) or {}).get("vozVelocidade") == 1.4
        and (amb.sync(popup) or {}).get("leitorTamanho") == 30,
        5,
        "velocidade e tamanho do leitor salvos",
    )
    amb.mundo.instalar_fala()
    popup.click("#falar")
    aguardar(lambda: popup.inner_text("#falar").strip() == "Pausar leitura", 6, "fala ativa")
    aguardar(lambda: "trecho 1 de" in (popup.text_content("#status-fala") or ""), 5, "status da fala")
    estado = amb.sync(popup)
    verificar(estado.get("escala") == 1.5 and estado.get("contraste") is True and estado.get("cursorEstilo") == "preto",
              f"preferências antes de restaurar: {estado}")


def _conferir_padroes(amb, popup):
    sync = amb.sync(popup)
    verificar(sync.get("escala") == 1, f"escala padrão 1: {sync.get('escala')!r}")
    verificar(sync.get("contraste") is False, f"contraste padrão false: {sync.get('contraste')!r}")
    verificar(sync.get("cursorEstilo") == "desligado", f"cursor padrão desligado: {sync.get('cursorEstilo')!r}")
    verificar(sync.get("vozVelocidade") == 1, f"velocidade padrão 1: {sync.get('vozVelocidade')!r}")
    verificar(sync.get("leitorTamanho") == 22, f"tamanho do leitor padrão 22: {sync.get('leitorTamanho')!r}")

    verificar(amb.texto("#nivel") == "Tamanho: normal", f"nível: {amb.texto('#nivel')!r}")
    verificar(popup.get_attribute("#padrao", "aria-pressed") == "true", "A (padrão) selecionado")
    verificar(popup.is_disabled("#menos") and not popup.is_disabled("#mais"), "botões de tamanho no padrão")
    verificar(popup.get_attribute("#contraste", "aria-pressed") == "false", "contraste desligado no popup")
    verificar(popup.inner_text("#contraste").strip() == "Ativar alto contraste", "texto do contraste")
    verificar(popup.get_attribute("#cursor-toggle", "aria-pressed") == "false", "cursor desligado no popup")
    verificar(popup.inner_text("#cursor-toggle").strip() == "Cursor personalizado: desligado", "texto do cursor")
    verificar(amb.texto("#status-cursor") == "Cursor personalizado desligado.", f"status do cursor: {amb.texto('#status-cursor')!r}")
    for botao in ("#cursor-amarelo", "#cursor-preto", "#cursor-branco"):
        verificar(popup.get_attribute(botao, "aria-pressed") == "false", f"{botao} não selecionado")
    verificar(popup.locator('.btn-velocidade[data-velocidade="1"]').get_attribute("aria-pressed") == "true",
              "velocidade Normal selecionada")
    verificar(popup.inner_text("#falar").strip() == "Iniciar leitura em voz alta", "botão de fala em repouso")
    verificar(not popup.is_visible("#parar-leitura"), "Parar leitura oculto")
    verificar(amb.texto("#status-fala") == "Leitura parada.", f"status da fala: {amb.texto('#status-fala')!r}")
    verificar(popup.inner_text("#btn-leitor").strip() == "Modo de leitura", "botão do leitor em repouso")
    verificar(amb.texto("#status-leitor") == "", f"status do leitor: {amb.texto('#status-leitor')!r}")


@caso("restaurar_cancelar")
def _(amb):
    popup = preparar_app(amb)
    popup.click("#mais")
    aguardar(lambda: zoom_html(amb) == "1.15", 5, "zoom 1.15")
    popup.click("#contraste")
    popup.click("#cursor-amarelo")
    popup.locator('.btn-velocidade[data-velocidade="1.4"]').click()
    amb.definir_sync({"leitorTamanho": 30})
    aguardar(
        lambda: "integra-contraste" in classe_html(amb) and "integra-cursor-amarelo" in classe_html(amb),
        6,
        "recursos aplicados",
    )
    aguardar(lambda: amb.sync(popup).get("vozVelocidade") == 1.4, 5, "velocidade salva")

    popup.locator("#restaurar").scroll_into_view_if_needed()
    popup.click("#restaurar")
    aguardar(lambda: popup.is_visible("#confirmar-restauracao"), 4, "confirmação aparecer")
    texto = popup.inner_text("#texto-confirmar-restauracao")
    verificar("Tem certeza?" in texto and "desliga todos os recursos" in texto, f"texto de confirmação: {texto!r}")
    verificar(popup.locator("#confirmar-restauracao").get_attribute("role") == "group", "confirmação como grupo")
    verificar(
        popup.evaluate("() => document.activeElement && document.activeElement.id") == "cancelar-restaurar",
        "o foco inicial deveria ir para Cancelar (ação segura)",
    )
    verificar(amb.texto("#status-restauracao") == "", "sem status antes de confirmar")
    amb.screenshot(popup, "popup-confirmar-restauracao", full_page=False)

    # Escape cancela.
    popup.keyboard.press("Escape")
    aguardar(lambda: not popup.is_visible("#confirmar-restauracao"), 4, "Escape fechar a confirmação")
    verificar(popup.evaluate("() => document.activeElement && document.activeElement.id") == "restaurar",
              "o foco deveria voltar para Restaurar")
    verificar(amb.texto("#status-restauracao") == "", "cancelar não mostra mensagem de restauração")

    # Botão Cancelar cancela.
    popup.click("#restaurar")
    aguardar(lambda: popup.is_visible("#confirmar-restauracao"), 4, "confirmação aparecer de novo")
    popup.click("#cancelar-restaurar")
    aguardar(lambda: not popup.is_visible("#confirmar-restauracao"), 4, "Cancelar fechar a confirmação")
    verificar(popup.evaluate("() => document.activeElement && document.activeElement.id") == "restaurar",
              "o foco deveria voltar para Restaurar após Cancelar")

    # Nada mudou: preferências, página e popup continuam como estavam.
    sync = amb.sync(popup)
    verificar(sync.get("escala") == 1.15 and sync.get("contraste") is True and sync.get("cursorEstilo") == "amarelo",
              f"preferências preservadas: {sync}")
    verificar(sync.get("vozVelocidade") == 1.4 and sync.get("leitorTamanho") == 30, f"demais preferências: {sync}")
    verificar(zoom_html(amb) == "1.15", f"zoom preservado: {zoom_html(amb)!r}")
    classes = classe_html(amb)
    verificar("integra-contraste" in classes and "integra-cursor-amarelo" in classes, f"classes preservadas: {classes}")
    verificar(popup.inner_text("#cursor-toggle").strip() == "Cursor personalizado: ligado", "cursor segue ligado no popup")
    verificar(amb.mock["contador"]["logout"] == 0, "cancelar não deveria fazer logout")


@caso("restaurar_tudo_desligado")
def _(amb):
    popup = preparar_app(amb)
    _preparar_tudo_ligado(amb, popup)
    sessao_antes = _sessao(amb, popup)
    verificar(sessao_antes and sessao_antes.get("access_token"), "sessão ativa antes de restaurar")
    canceladas_antes = amb.mundo.resumo_falas()["canceladas"]

    popup.locator("#restaurar").scroll_into_view_if_needed()
    popup.click("#restaurar")
    aguardar(lambda: popup.is_visible("#confirmar-restauracao"), 4, "confirmação aparecer")
    popup.click("#confirmar-restaurar")

    aguardar(lambda: amb.texto("#status-restauracao") == TEXTO_RESTAURADO, 8, "mensagem de restauração")
    verificar("ok" in (popup.get_attribute("#status-restauracao", "class") or ""), "status de sucesso")
    verificar(not popup.is_visible("#confirmar-restauracao"), "confirmação deveria fechar")
    verificar(popup.evaluate("() => document.activeElement && document.activeElement.id") == "restaurar",
              "foco volta para Restaurar")
    verificar(not popup.is_disabled("#confirmar-restaurar") and not popup.is_disabled("#cancelar-restaurar"),
              "botões da confirmação voltam a ficar disponíveis")

    # Preferências e interface do popup.
    _conferir_padroes(amb, popup)

    # Página limpa.
    aguardar(lambda: zoom_html(amb) == "", 6, "zoom removido da página")
    classes = classe_html(amb)
    verificar("integra-contraste" not in classes and "integra-cursor-preto" not in classes, f"classes removidas: {classes}")
    aguardar(lambda: "integra-lendo" not in (amb.js("() => document.documentElement.innerHTML") or ""), 6,
             "destaque de fala removido")
    estado_fala = amb.mundo.estado_fala()
    verificar(estado_fala["status"] == "parado" and estado_fala["total"] == 0, f"fala parada: {estado_fala}")
    verificar(amb.mundo.resumo_falas()["canceladas"] > canceladas_antes, "síntese cancelada")
    verificar(amb.js("() => Boolean(document.querySelector('#integra-reader-root, .integra-lendo'))") is False,
              "sem leitor nem destaque na página")
    amb.screenshot(popup, "popup-restaurado", full_page=False)

    # Sessão preservada (restaurar não desloga).
    sessao_depois = _sessao(amb, popup)
    verificar(sessao_depois and sessao_depois.get("access_token") == sessao_antes.get("access_token"),
              "a sessão deve ser preservada ao restaurar")
    verificar(amb.mock["contador"]["logout"] == 0, "restaurar não deveria avisar logout ao servidor")
    verificar(popup.is_visible("#tela-app") and not popup.is_visible("#tela-login"), "continua no aplicativo")
    verificar(amb.texto("#usuario-email") == EMAIL, "e-mail do usuário continua visível")
    verificar(popup.get_attribute("#falar", "aria-pressed") is None and not popup.is_disabled("#falar"),
              "recursos continuam disponíveis após restaurar")

    # A página original continua funcional.
    amb.page.click("#aceitar-cookies")
    verificar(amb.js("() => document.getElementById('cookie-banner').getAttribute('data-clicado')") == "sim",
              "página funcional depois de restaurar")


@caso("restaurar_com_leitor_aberto")
def _(amb):
    popup = preparar_app(amb)
    abrir_leitor(amb, popup)
    amb.page.click('#integra-reader-root [data-acao="aumentar"]')
    aguardar(lambda: amb.sync(popup).get("leitorTamanho") == 24, 5, "tamanho 24 salvo")
    popup.click("#contraste")
    aguardar(lambda: "integra-contraste" in classe_html(amb), 5, "contraste aplicado")

    popup.locator("#restaurar").scroll_into_view_if_needed()
    popup.click("#restaurar")
    aguardar(lambda: popup.is_visible("#confirmar-restauracao"), 4, "confirmação aparecer")
    popup.click("#confirmar-restaurar")
    aguardar(lambda: amb.texto("#status-restauracao") == TEXTO_RESTAURADO, 8, "mensagem de restauração")

    aguardar(lambda: amb.js("() => !document.getElementById('integra-reader-root')"), 6, "leitor deveria fechar ao restaurar")
    aguardar(lambda: popup.inner_text("#btn-leitor").strip() == "Modo de leitura", 6, "popup atualizar o leitor")
    estado = amb.js(
        "() => ({ classe: document.documentElement.className, inerte: document.body.hasAttribute('inert'), oculto: document.body.getAttribute('aria-hidden') })"
    )
    verificar("integra-leitor-ativo" not in estado["classe"].split() and "integra-contraste" not in estado["classe"].split(),
              f"classes removidas: {estado}")
    verificar(estado["inerte"] is False and estado["oculto"] is None, f"body restaurado: {estado}")
    _conferir_padroes(amb, popup)
    sync = amb.sync(popup)
    verificar(sync.get("leitorTamanho") == 22, f"tamanho do leitor voltou para 22: {sync.get('leitorTamanho')!r}")
    # O aviso de cookies fica fixo no rodapé e cobre o formulário; aceitar primeiro.
    amb.page.click("#aceitar-cookies")
    amb.page.fill("#email-news", "maria@exemplo.com")
    amb.page.click("#assinar")
    verificar(amb.js("() => document.getElementById('newsletter').getAttribute('data-enviado')") == "sim",
              "formulário original funciona depois de restaurar")


@caso("restaurar_varias_abas")
def _(amb):
    popup = preparar_app(amb)
    popup.click("#mais")
    popup.click("#mais")
    popup.click("#mais")
    aguardar(lambda: zoom_html(amb) == "1.5", 6, "zoom 1.5 na aba 1")

    aba2 = amb.ctx.new_page()
    aba2.set_default_timeout(9000)
    amb._instrumentar(aba2)
    # A segunda aba abre o artigo (tem conteúdo principal para o modo de leitura).
    aba2.goto(amb.site_url + "/artigo.html", wait_until="load")
    mundo2 = amb._abrir_mundo(aba2)

    def id_da_segunda_aba():
        abas = amb.sw_eval("async () => await chrome.tabs.query({})") or []
        for aba in abas:
            if aba.get("id") != amb.tab_id and (aba.get("url") or "").startswith(amb.site_url + "/artigo.html"):
                return aba.get("id")
        return None

    aba2_id = aguardar(id_da_segunda_aba, 6, "id da segunda aba")
    verificar(aba2_id is not None and aba2_id != amb.tab_id, "a segunda aba deveria ter outro id")
    aguardar(lambda: aba2.evaluate("() => document.documentElement.style.zoom || ''") == "1.5", 6,
             "zoom 1.5 aplicado também na aba 2")

    # Abre o leitor na aba 2: o popup (que aponta para a aba 1) não deve mudar.
    resposta = mundo2.avaliar("INTEGRA.reader.abrir(INTEGRA.settings.PADRAO)")
    verificar(isinstance(resposta, dict) and resposta.get("ok") is True and resposta.get("ativo") is True,
              f"leitor deveria abrir na aba 2: {resposta}")
    aguardar(lambda: aba2.evaluate("() => Boolean(document.getElementById('integra-reader-root'))"), 5, "leitor na aba 2")
    time.sleep(0.4)
    verificar(popup.inner_text("#btn-leitor").strip() == "Modo de leitura", "popup da aba 1 não deve mudar")
    verificar(amb.texto("#status-leitor") == "", f"status do leitor da aba 1: {amb.texto('#status-leitor')!r}")
    verificar(amb.js("() => Boolean(document.getElementById('integra-reader-root'))") is False,
              "o leitor não deveria abrir na aba 1")

    popup.locator("#restaurar").scroll_into_view_if_needed()
    popup.click("#restaurar")
    aguardar(lambda: popup.is_visible("#confirmar-restauracao"), 4, "confirmação aparecer")
    popup.click("#confirmar-restaurar")
    aguardar(lambda: amb.texto("#status-restauracao") == TEXTO_RESTAURADO, 8, "mensagem de restauração")

    # As duas abas ficam limpas.
    aguardar(lambda: zoom_html(amb) == "", 6, "zoom removido da aba 1")
    aguardar(lambda: aba2.evaluate("() => document.documentElement.style.zoom || ''") == "", 6,
             "zoom removido da aba 2")
    aguardar(lambda: aba2.evaluate("() => !document.getElementById('integra-reader-root')"), 6,
             "leitor fechado na aba 2")
    verificar("integra-leitor-ativo" not in (aba2.evaluate("() => document.documentElement.className") or "").split(),
              "classe do leitor removida na aba 2")
    verificar(aba2.evaluate("() => document.body.hasAttribute('inert')") is False, "body da aba 2 restaurado")
    _conferir_padroes(amb, popup)
    verificar(not popup.is_disabled("#btn-leitor") and popup.inner_text("#btn-leitor").strip() == "Modo de leitura",
              "aba 1 continua utilizável")
    aba2.close()


@caso("pagina_restrita")
def _(amb):
    popup = preparar_app(amb)
    verificar(not popup.is_visible("#aviso-pagina"), "aviso não aparece em página comum")

    try:
        amb.mundo.cdp.detach()
    except Exception:  # noqa: BLE001
        pass
    amb.page.goto("about:blank", wait_until="load")
    popup.reload(wait_until="load")
    popup.wait_for_selector("#tela-app:not([hidden])", timeout=8000)
    aguardar(lambda: popup.is_visible("#aviso-pagina"), 8, "aviso de página não permitida")
    verificar(amb.texto("#aviso-pagina") == TEXTO_PAGINA_RESTRITA, f"texto do aviso: {amb.texto('#aviso-pagina')!r}")
    verificar(popup.get_attribute("#aviso-pagina", "role") == "status", "aviso como status")
    aguardar(lambda: popup.is_disabled("#falar") and popup.is_disabled("#btn-leitor"), 5,
             "fala e leitor desabilitados na página restrita")
    verificar(popup.inner_text("#falar").strip() == "Iniciar leitura em voz alta", "texto padrão no botão de fala")
    verificar(not popup.is_visible("#parar-leitura"), "Parar leitura oculto")
    verificar(amb.texto("#status-fala") == "", f"status da fala vazio: {amb.texto('#status-fala')!r}")
    verificar(amb.texto("#status-leitor") == "", f"status do leitor vazio: {amb.texto('#status-leitor')!r}")
    verificar(popup.get_attribute("#btn-leitor", "aria-pressed") == "false", "leitor não está aberto")
    # Os demais controles continuam disponíveis (A− fica desabilitado só porque
    # o tamanho já está no nível normal, como em qualquer página).
    verificar(popup.is_disabled("#menos"), "A− desabilitado no tamanho normal")
    for seletor in ("#padrao", "#mais", "#contraste", "#cursor-toggle", "#restaurar", "#sair"):
        verificar(not popup.is_disabled(seletor), f"{seletor} deveria continuar habilitado")
    amb.screenshot(popup, "popup-pagina-restrita", full_page=False)

    # Voltar para uma página comum: o popup volta a funcionar (reabrindo o popup).
    amb.page.goto(amb.site_url + "/artigo.html", wait_until="load")
    popup.reload(wait_until="load")
    popup.wait_for_selector("#tela-app:not([hidden])", timeout=8000)
    aguardar(lambda: not popup.is_disabled("#btn-leitor") and not popup.is_disabled("#falar"), 8,
             "página comum voltar a responder")
    verificar(not popup.is_visible("#aviso-pagina"), "aviso deveria sumir em página comum")
    esperar_texto(popup, "#status-fala", "Leitura parada.")
    verificar(popup.inner_text("#btn-leitor").strip() == "Modo de leitura", "botão do leitor disponível")
    verificar((amb.local(popup) or {}).get("integraAuthSession"), "sessão preservada")


@caso("build_nao_configurada")
def _(amb):
    temp = Path(tempfile.mkdtemp(prefix="integra-sem-config-"))
    saida = temp / "build"
    dados = temp / "perfil"
    dados.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ)
    for chave in ("INTEGRA_SUPABASE_URL", "INTEGRA_SUPABASE_ANON_KEY", "INTEGRA_RECOVERY_REDIRECT_URL"):
        env.pop(chave, None)
    # Roda o build numa cópia sem config/supabase.json. O repositório de trabalho
    # tem o config real do projeto, e o teste precisa da build sem configuração.
    fonte = temp / "fonte"
    for pasta in ("scripts", "src", "manifests"):
        shutil.copytree(RAIZ / pasta, fonte / pasta)
    processo = subprocess.run(
        [sys.executable, str(fonte / "scripts" / "build.py"), "--out", str(saida), "--apenas", "chrome", "--sem-zip"],
        cwd=str(fonte),
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=120,
    )
    verificar(processo.returncode == 0, f"build sem configuração deveria funcionar: {processo.stdout}\n{processo.stderr}")
    verificar("NÃO CONFIGURADO" in processo.stdout, f"build deveria avisar que não está configurado: {processo.stdout}")
    verificar("config/supabase.json ainda contém valores de exemplo" in processo.stdout or "não configurado" in processo.stdout.lower(),
              "aviso de configuração ausente")
    pasta = saida / "chrome"
    manifesto = json.loads((pasta / "manifest.json").read_text(encoding="utf-8"))
    verificar(manifesto["host_permissions"] == [], f"sem Supabase, nenhuma permissão de host extra: {manifesto['host_permissions']}")
    verificar(manifesto["permissions"] == ["storage"], f"permissões mínimas: {manifesto['permissions']}")
    config_js = (pasta / "shared" / "config.js").read_text(encoding="utf-8")
    verificar('supabaseUrl: ""' in config_js and 'supabaseAnonKey: ""' in config_js, f"config.js vazio: {config_js}")

    ctx = None
    try:
        ctx = amb.playwright.chromium.launch_persistent_context(
            str(dados),
            channel=amb.navegador,
            headless=True,
            args=[f"--disable-extensions-except={pasta}", f"--load-extension={pasta}", "--no-first-run"],
            viewport={"width": 360, "height": 640},
            locale="pt-BR",
        )
        limite = time.time() + 12
        sw = None
        while time.time() < limite and sw is None:
            if ctx.service_workers:
                sw = ctx.service_workers[0]
                break
            try:
                sw = ctx.wait_for_event("serviceworker", timeout=1500)
            except Exception:  # noqa: BLE001
                sw = None
        verificar(sw is not None, "service worker da build sem configuração deveria iniciar")
        ext_id = sw.url.split("/")[2]
        pagina = ctx.pages[0] if ctx.pages else ctx.new_page()
        pagina.goto(f"chrome-extension://{ext_id}/popup.html", wait_until="load")
        pagina.wait_for_selector("#tela-login:not([hidden])", timeout=8000)
        pagina.wait_for_selector("#login-nao-configurado:not([hidden])", timeout=6000)
        verificar(not pagina.is_visible("#tela-carregando"), "tela de carregamento deveria sumir")
        verificar(not pagina.is_visible("#form-login"), "formulário deveria ficar escondido sem configuração")
        verificar(not pagina.is_visible("#login-abas"), "abas entrar/criar deveriam ficar escondidas")
        verificar(not pagina.is_visible("#btn-login"), "botão de login escondido")
        verificar(not pagina.is_visible("#login-esqueci"), "link de recuperação escondido")
        verificar(not pagina.is_visible("#tela-app"), "aplicativo escondido")
        texto = pagina.inner_text("#login-nao-configurado")
        verificar("Login ainda não configurado." in texto, f"título do aviso: {texto!r}")
        verificar("config/supabase.json" in texto, f"aviso deveria orientar o arquivo de configuração: {texto!r}")
        verificar("README.md" in texto, f"aviso deveria apontar a documentação: {texto!r}")
        verificar(pagina.is_visible("#tela-login"), "tela de login (com aviso) deveria aparecer")
        estado = pagina.evaluate(
            "() => ({ config: Object.assign({}, globalThis.INTEGRA_CONFIG), configurado: INTEGRA.auth.configurado(), origem: INTEGRA.auth.origemPermissao() })"
        )
        verificar(estado["config"] == {"supabaseUrl": "", "supabaseAnonKey": "", "recoveryRedirectUrl": ""},
                  f"INTEGRA_CONFIG deveria estar vazio: {estado}")
        verificar(estado["configurado"] is False, f"auth.configurado() deveria ser false: {estado}")
        verificar(estado["origem"] == "", f"sem origem de permissão: {estado}")
        amb.artefatos.mkdir(parents=True, exist_ok=True)
        pagina.screenshot(path=str(amb.artefatos / f"{amb.navegador}-popup-nao-configurado.png"), full_page=False)
    finally:
        if ctx is not None:
            try:
                ctx.close()
            except Exception:  # noqa: BLE001
                pass
        for _ in range(4):
            shutil.rmtree(temp, ignore_errors=True)
            if not temp.exists():
                break
            time.sleep(0.25)


@caso("navegacao_para_fala")
def _(amb):
    popup = preparar_app(amb)
    amb.mundo.instalar_fala()
    _iniciar(popup)
    verificar(_destaque(amb) is not None, "fala ativa antes de navegar")

    # Registra, no mundo do script de conteúdo, o estado da fala no pagehide.
    # Precisa ser uma IIFE: Runtime.evaluate devolve uma função sem executá-la.
    registrado = amb.mundo.avaliar(
        """(() => {
            globalThis.addEventListener('pagehide', () => {
                try {
                    sessionStorage.setItem('integraTestePagehide', JSON.stringify({
                        status: INTEGRA.speech.resumo().status,
                        total: INTEGRA.speech.resumo().total,
                        canceladas: globalThis.__integraFakeSpeech ? globalThis.__integraFakeSpeech.canceladas : -1
                    }));
                } catch (e) { /* ignore */ }
            }, true);
            return true;
        })()"""
    )
    verificar(registrado is True, f"listener de pagehide deveria ser registrado: {registrado!r}")
    try:
        amb.mundo.cdp.detach()
    except Exception:  # noqa: BLE001
        pass
    amb.page.goto(amb.site_url + "/destino.html", wait_until="load")
    bruto = amb.js("() => sessionStorage.getItem('integraTestePagehide')")
    verificar(bruto, "o listener de pagehide deveria ter gravado o estado")
    dados = json.loads(bruto)
    verificar(dados["status"] == "parado", f"a fala deveria parar ao sair da página: {dados}")
    verificar(dados["total"] == 0, f"a fila deveria ser limpa: {dados}")
    verificar(dados["canceladas"] >= 1, f"a síntese deveria ser cancelada na navegação: {dados}")

    # A nova página não herda destaque/leitor e o popup mostra leitura parada.
    verificar(amb.js("() => Boolean(document.querySelector('.integra-lendo, #integra-reader-root'))") is False,
              "a página nova não deveria ter destaque nem leitor")
    popup.reload(wait_until="load")
    popup.wait_for_selector("#tela-app:not([hidden])", timeout=8000)
    aguardar(lambda: not popup.is_disabled("#falar"), 6, "nova página responder ao popup")
    aguardar(lambda: popup.inner_text("#falar").strip() == "Iniciar leitura em voz alta", 5, "fala em repouso")
    esperar_texto(popup, "#status-fala", "Leitura parada.")
    verificar(not popup.is_visible("#parar-leitura"), "Parar leitura oculto")
    verificar(popup.inner_text("#btn-leitor").strip() == "Modo de leitura", "leitor em repouso")
