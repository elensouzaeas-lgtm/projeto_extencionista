#!/usr/bin/env python3
"""Testes ponta a ponta do Integra 2.1.0 (Chromium/Edge + Playwright).

Como rodar:
    1. Gere uma build de teste apontando para o Supabase simulado:
         PowerShell:
           $env:INTEGRA_SUPABASE_URL="http://127.0.0.1:8787"
           $env:INTEGRA_SUPABASE_ANON_KEY="test-anon-key-0123456789abcdefghijklmnop"
           $env:INTEGRA_RECOVERY_REDIRECT_URL="http://127.0.0.1:8787/recovery.html"
           python scripts/build.py --out "$env:TEMP\\integra-build-teste"
    2. Rode:
         python tests/e2e_playwright.py --ext-dir "$env:TEMP\\integra-build-teste"

O padrão de --ext-dir é %TEMP%/integra-build-teste. Os casos ficam em casos_auth.py,
casos_pagina.py, casos_fala.py, casos_leitor.py e casos_finais.py e são registrados
com @caso.

Limitações (detalhadas no relatório final):
    - A fala é simulada no mundo isolado do script de conteúdo: valida a lógica
      (fila, voz preferida, eventos, destaque, pausa/retomada, velocidade,
      erros), mas NÃO valida áudio nem as vozes reais do sistema operacional.
    - Firefox, Brave, Opera e Safari não são executados aqui.
"""
from __future__ import annotations

import argparse
import importlib
import json
import os
import re
import shutil
import sys
import tempfile
import time
import traceback
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
# Quando executado como script, __name__ == "__main__". Os módulos de casos
# fazem "from e2e_playwright import caso"; sem o alias eles carregariam uma
# segunda cópia deste módulo e registrariam os casos numa lista separada.
sys.modules.setdefault("e2e_playwright", sys.modules[__name__])

from playwright.sync_api import sync_playwright  # noqa: E402

from harness import MundoConteudo, aguardar, iniciar_site, script_popup  # noqa: E402
from mock_supabase import USUARIO_TESTE_PADRAO, criar_estado, iniciar_servidor  # noqa: E402

MOCK_PORTA = 8787
SITE_PORTA = 8765
PASTAS_BUILD = {"chromium": "chrome", "msedge": "edge"}
CASOS = []


def caso(nome, navegadores=None):
    """Registra um caso de teste. `navegadores` limita a quais navegadores roda."""

    def deco(fn):
        fn._caso_nome = nome
        fn._caso_navegadores = navegadores
        CASOS.append(fn)
        return fn

    return deco


def verificar(condicao, mensagem="condição não atendida"):
    if not condicao:
        raise AssertionError(mensagem)


def esperar_texto(pagina, seletor, texto, timeout=8.0):
    """Espera o textContent de `seletor` conter `texto`."""
    aguardar(
        lambda: texto in (pagina.text_content(seletor) or ""),
        timeout,
        f"{seletor} conter {texto!r} (atual: {(pagina.text_content(seletor) or '')[:80]!r})",
    )


class Ambiente:
    """Um navegador isolado (perfil temporário) com a extensão carregada."""

    def __init__(self, playwright, navegador, build_dir, site_url, mock_url, mock_estado, artefatos):
        self.playwright = playwright
        self.navegador = navegador
        self.build_dir = Path(build_dir)
        self.site_url = site_url
        self.mock_url = mock_url
        self.mock = mock_estado
        self.artefatos = Path(artefatos)
        self.popups = []
        self.popup = None
        self.page = None
        self.mundo = None
        self.sw = None
        self.erros_js = []
        self.user_data = None
        self.ctx = None
        self.tab_id = None

    # ------------------------------------------------------------------
    # Ciclo de vida
    # ------------------------------------------------------------------
    def iniciar(self):
        self.user_data = tempfile.mkdtemp(prefix=f"integra-e2e-{self.navegador}-")
        args = [
            f"--disable-extensions-except={self.build_dir}",
            f"--load-extension={self.build_dir}",
            "--no-first-run",
            "--disable-sync",
            "--disable-component-update",
        ]
        self.ctx = self.playwright.chromium.launch_persistent_context(
            self.user_data,
            channel=self.navegador,
            headless=True,
            args=args,
            viewport={"width": 1100, "height": 860},
            locale="pt-BR",
        )
        limite = time.time() + 12
        while time.time() < limite and self.sw is None:
            if self.ctx.service_workers:
                self.sw = self.ctx.service_workers[0]
                break
            time.sleep(0.05)
        if self.sw is None:
            self.sw = self.ctx.wait_for_event("serviceworker", timeout=8000)
        self.ext_id = self.sw.url.split("/")[2]
        self.ext_base = f"chrome-extension://{self.ext_id}"
        self.page = self.ctx.pages[0] if self.ctx.pages else self.ctx.new_page()
        self.page.set_default_timeout(9000)
        self._instrumentar(self.page)
        self.page.goto(self.site_url + "/artigo.html", wait_until="load")
        self.mundo = self._abrir_mundo(self.page)
        self.tab_id = self.tab_id_por_url(self.site_url + "/artigo.html")
        return self

    def encerrar(self):
        try:
            if self.ctx is not None:
                self.ctx.close()
        except Exception:  # noqa: BLE001
            pass
        for _ in range(5):
            if not self.user_data or not os.path.exists(self.user_data):
                break
            shutil.rmtree(self.user_data, ignore_errors=True)
            if not os.path.exists(self.user_data):
                break
            time.sleep(0.2)

    def _instrumentar(self, pagina):
        rotulo = "pagina"

        def ao_errar(erro):
            self.erros_js.append(f"[{rotulo}] {erro}")

        def ao_console(msg):
            try:
                if msg.type == "error":
                    texto = msg.text or ""
                    if "favicon" in texto.lower():
                        return
                    # Respostas HTTP de erro do Supabase simulado (senha errada,
                    # e-mail já cadastrado, refresh revogado, falha de servidor
                    # simulada...) são esperadas nos testes e não são erros de
                    # JavaScript.
                    if texto.startswith("Failed to load resource") and re.search(
                        r"status of (400|401|403|404|409|422|429|500)\b", texto
                    ):
                        return
                    self.erros_js.append(f"[{rotulo}] console.error: {texto}")
            except Exception:  # noqa: BLE001
                pass

        pagina.on("pageerror", ao_errar)
        pagina.on("console", ao_console)

    def _abrir_mundo(self, pagina):
        mundo = MundoConteudo(self.ctx, pagina)
        mundo.aguardar_integra(10)
        return mundo

    # ------------------------------------------------------------------
    # Navegação e abas
    # ------------------------------------------------------------------
    def sw_eval(self, expressao, arg=None):
        if arg is None:
            return self.sw.evaluate(expressao)
        return self.sw.evaluate(expressao, arg)

    def tab_id_por_url(self, prefixo):
        def busca():
            abas = self.sw_eval("async () => await chrome.tabs.query({})")
            for aba in abas or []:
                if (aba.get("url") or "").startswith(prefixo):
                    return aba.get("id")
            return None

        return aguardar(busca, 6, f"aba cuja URL começa com {prefixo}")

    def navegar(self, caminho, exigir_conteudo=True):
        """Navega a aba de conteúdo para outro caminho do site de teste."""
        try:
            self.mundo.cdp.detach()
        except Exception:  # noqa: BLE001
            pass
        self.page.goto(self.site_url + caminho, wait_until="load")
        self.mundo = None
        if exigir_conteudo:
            self.mundo = self._abrir_mundo(self.page)
        return self.mundo

    def reabrir_mundo(self):
        """Recria a sessão CDP do mundo isolado depois de uma navegação feita pela página."""
        try:
            self.mundo.cdp.detach()
        except Exception:  # noqa: BLE001
            pass
        self.mundo = self._abrir_mundo(self.page)
        return self.mundo

    def abrir_popup(self, tab_id=None, patch=True, viewport=(360, 640)):
        alvo = tab_id if tab_id is not None else self.tab_id
        popup = self.ctx.new_page()
        popup.set_default_timeout(9000)
        self._instrumentar(popup)
        if patch:
            popup.add_init_script(script_popup(alvo))
        if viewport:
            try:
                popup.set_viewport_size({"width": viewport[0], "height": viewport[1]})
            except Exception:  # noqa: BLE001
                pass
        popup.goto(self.ext_base + "/popup.html", wait_until="load")
        self.popups.append(popup)
        self.popup = popup
        return popup

    def fechar_popup(self, popup=None):
        alvo = popup or self.popup
        if alvo is None:
            return
        try:
            alvo.close()
        except Exception:  # noqa: BLE001
            pass
        if alvo in self.popups:
            self.popups.remove(alvo)
        if self.popup is alvo:
            self.popup = self.popups[-1] if self.popups else None

    # ------------------------------------------------------------------
    # Login
    # ------------------------------------------------------------------
    def login(self, popup=None, email=USUARIO_TESTE_PADRAO[0], senha=USUARIO_TESTE_PADRAO[1], esperar_app=True):
        p = popup or self.popup or self.abrir_popup()
        p.wait_for_selector("#tela-login:not([hidden])", timeout=8000)
        p.fill("#login-email", email)
        p.fill("#login-senha", senha)
        p.click("#btn-login")
        if esperar_app:
            p.wait_for_selector("#tela-app:not([hidden])", timeout=8000)
            aguardar(lambda: not p.is_disabled("#btn-leitor"), 8, "popup receber o estado da página")
        return p

    # ------------------------------------------------------------------
    # Armazenamento e utilitários
    # ------------------------------------------------------------------
    def sync(self, popup=None):
        p = popup or self.popup
        return p.evaluate("() => new Promise((r) => chrome.storage.sync.get(null, r))")

    def local(self, popup=None):
        p = popup or self.popup
        return p.evaluate("() => new Promise((r) => chrome.storage.local.get(null, r))")

    def definir_sync(self, valores):
        self.sw_eval("async (v) => { await chrome.storage.sync.set(v); }", valores)

    def definir_local(self, valores):
        self.sw_eval("async (v) => { await chrome.storage.local.set(v); }", valores)

    def js(self, expressao, arg=None):
        if arg is None:
            return self.page.evaluate(expressao)
        return self.page.evaluate(expressao, arg)

    def texto(self, seletor, popup=None):
        p = popup or self.popup
        return (p.text_content(seletor) or "").strip()

    def screenshot(self, alvo, nome, full_page=True):
        self.artefatos.mkdir(parents=True, exist_ok=True)
        caminho = self.artefatos / f"{self.navegador}-{nome}.png"
        try:
            alvo.screenshot(path=str(caminho), full_page=full_page)
        except Exception as exc:  # noqa: BLE001
            print(f"    (não foi possível salvar screenshot {caminho.name}: {exc})")
        return caminho

    def screenshot_emergencia(self):
        for pagina in [self.popup, self.page]:
            if pagina is not None:
                try:
                    nome = "falha-popup" if pagina is self.popup else "falha-pagina"
                    self.screenshot(pagina, nome, full_page=False)
                except Exception:  # noqa: BLE001
                    pass
                break


# ---------------------------------------------------------------------------
# Execução
# ---------------------------------------------------------------------------


def carregar_casos():
    for modulo in ("casos_auth", "casos_pagina", "casos_fala", "casos_leitor", "casos_finais"):
        importlib.import_module(modulo)


def preparar_pasta_build(ext_root, navegador):
    padrao = PASTAS_BUILD.get(navegador, navegador)
    candidato = ext_root / padrao
    if not (candidato / "manifest.json").is_file():
        candidato = ext_root / navegador
    if not (candidato / "manifest.json").is_file():
        raise FileNotFoundError(
            f"Build não encontrada para {navegador}: esperado {ext_root / padrao / 'manifest.json'}"
        )
    return candidato


def executar(argv=None):
    parser = argparse.ArgumentParser(description="Testes ponta a ponta do Integra 2.1.0.")
    parser.add_argument(
        "--ext-dir",
        default=str(Path(tempfile.gettempdir()) / "integra-build-teste"),
        help="pasta com as builds por navegador (padrão: %%TEMP%%/integra-build-teste)",
    )
    parser.add_argument("--navegadores", default="chromium,msedge", help="lista separada por vírgulas")
    parser.add_argument("--caso", default="", help="roda só casos cujo nome contém um destes textos (separados por vírgula)")
    parser.add_argument("--artefatos", default="", help="pasta para screenshots e relatório")
    args = parser.parse_args(argv)

    ext_root = Path(args.ext_dir)
    if not ext_root.is_absolute():
        ext_root = RAIZ / ext_root
    artefatos = Path(args.artefatos) if args.artefatos else Path(tempfile.gettempdir()) / "integra-e2e-artefatos"
    artefatos.mkdir(parents=True, exist_ok=True)

    carregar_casos()
    navegadores = [n.strip() for n in args.navegadores.split(",") if n.strip()]
    filtros = [f.strip() for f in args.caso.split(",") if f.strip()]
    casos = [c for c in CASOS if not filtros or any(f in c._caso_nome for f in filtros)]
    if not casos:
        print("Nenhum caso encontrado.")
        return 2

    estado = criar_estado()
    servidor_mock, mock_url = iniciar_servidor(MOCK_PORTA, estado)
    servidor_site, site_url = iniciar_site(SITE_PORTA)
    print(f"Supabase simulado: {mock_url}")
    print(f"Site de teste:     {site_url}")
    print(f"Artefatos:         {artefatos}")
    print(f"Builds:            {ext_root}")

    resultados = []
    falhas = 0
    with sync_playwright() as playwright:
        for navegador in navegadores:
            build_dir = preparar_pasta_build(ext_root, navegador)
            for fn in casos:
                restrito = fn._caso_navegadores
                if restrito and navegador not in restrito:
                    continue
                estado_novo = criar_estado()
                servidor_mock.estado = estado_novo
                nome = fn._caso_nome
                inicio = time.time()
                ambiente = Ambiente(playwright, navegador, build_dir, site_url, mock_url, estado_novo, artefatos)
                erro = None
                try:
                    ambiente.iniciar()
                    fn(ambiente)
                    if ambiente.erros_js:
                        raise AssertionError("Erros de JavaScript detectados: " + " | ".join(ambiente.erros_js[:5]))
                except Exception as exc:  # noqa: BLE001
                    erro = f"{type(exc).__name__}: {exc}"
                    if not isinstance(exc, AssertionError):
                        traceback.print_exc()
                    try:
                        ambiente.screenshot_emergencia()
                    except Exception:  # noqa: BLE001
                        pass
                finally:
                    ambiente.encerrar()
                duracao = time.time() - inicio
                resultados.append(
                    {
                        "navegador": navegador,
                        "caso": nome,
                        "ok": erro is None,
                        "duracao": round(duracao, 2),
                        "erro": erro,
                    }
                )
                if erro is None:
                    print(f"  [ok]   {navegador:<8} {nome} ({duracao:.1f}s)")
                else:
                    falhas += 1
                    print(f"  [FALHA] {navegador:<8} {nome} ({duracao:.1f}s)\n         {erro[:600]}")

    servidor_mock.shutdown()
    servidor_mock.server_close()
    servidor_site.shutdown()
    servidor_site.server_close()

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
    sys.exit(executar())
