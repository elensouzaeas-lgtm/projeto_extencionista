#!/usr/bin/env python3
"""Testes da página de recuperação de senha (supabase/recovery.html).

A página real do repositório é servida por um servidor estático local e as
chamadas para o Supabase são interceptadas pelo Playwright, com um Supabase
Auth simulado em memória (tests/confirmacao_apoio.py). São exercitados os dois
formatos de retorno aceitos pela página:

- link direto com token_hash: POST /auth/v1/verify com type=recovery;
- redirecionamento padrão do Supabase com tokens no #: GET /auth/v1/user.

Também cobre o encaminhamento de links de recuperação que chegam à página de
confirmação de e-mail (confirmacao.html) por engano.

Como rodar:
    python -u tests/e2e_recuperacao.py --navegadores chromium,msedge

Artefatos (screenshots e relatorio.json): %TEMP%/integra-recuperacao-artefatos.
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

from playwright.async_api import async_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent))
from confirmacao_apoio import (  # noqa: E402
    ACCESS_RECUPERACAO, CHAVE_PUBLICA, PAGINA_RECUPERACAO,
    RAIZ, SENHA_NOVA, SUPABASE_ORIGEM, TOKEN_RECUPERACAO,
    MockSupabase, aguardar_ate, iniciar_site, normalizar_quebras, tokens_na_url,
    url_limpa,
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
        return self.base_url + PAGINA_RECUPERACAO + sufixo

    def url_confirmacao(self, sufixo: str = "") -> str:
        return self.base_url + "/supabase/confirmacao.html" + sufixo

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


async def titulo_visivel(pagina) -> tuple[str, str]:
    visiveis = []
    for h1 in await pagina.query_selector_all("h1"):
        if await h1.is_visible():
            visiveis.append((await h1.get_attribute("id") or "", normalizar_quebras(await h1.text_content() or "")))
    verificar(len(visiveis) == 1, f"deve haver exatamente um h1 visível; há {visiveis!r}")
    return visiveis[0]


async def esperar_texto(pagina, seletor: str, trecho: str, timeout: float = 8.0) -> str:
    async def ok():
        return trecho in await texto(pagina, seletor)

    await aguardar_ate(ok, timeout, f"{seletor} conter {trecho!r}")
    return await texto(pagina, seletor)


def conferir_url_limpa(pagina, esperada: str) -> None:
    verificar(pagina.url == esperada, f"URL deveria estar limpa: {pagina.url!r} (esperada {esperada!r})")
    verificar(url_limpa(pagina.url), f"URL ainda contém parâmetros: {pagina.url!r}")
    verificar(not tokens_na_url(pagina.url), f"URL ainda contém tokens: {pagina.url!r}")


async def sem_detalhes_tecnicos(pagina, termos) -> None:
    corpo = (await corpo_texto(pagina)).lower()
    for termo in termos:
        verificar(termo.lower() not in corpo, f"detalhe técnico {termo!r} apareceu no texto visível")


async def conferir_armazenamento_vazio(contexto, pagina, rotulo: str) -> None:
    dados = await pagina.evaluate("""() => ({
        local: window.localStorage.length,
        sessao: window.sessionStorage.length,
        chavesLocal: Object.keys(window.localStorage),
        chavesSessao: Object.keys(window.sessionStorage),
    })""")
    verificar(dados["local"] == 0 and dados["sessao"] == 0,
              f"{rotulo}: nada deveria ficar guardado no navegador: {dados!r}")
    cookies = await contexto.cookies()
    verificar(not cookies, f"{rotulo}: nenhum cookie deveria ser gravado: {cookies!r}")


async def preencher_senhas(pagina, nova: str, confirma: str | None = None) -> None:
    await pagina.fill("#nova-senha", nova)
    await pagina.fill("#confirmar-senha", nova if confirma is None else confirma)


async def salvar_senha(pagina) -> None:
    await pagina.click("#btn-salvar")


async def esperar_botao_salvar_livre(pagina) -> None:
    await aguardar_ate(
        lambda: pagina.evaluate("""() => {
            const b = document.getElementById('btn-salvar');
            return !b.disabled && b.textContent.trim() === 'Salvar nova senha';
        }"""),
        5, "botão Salvar nova senha livre",
    )


async def enviar_reenvio(pagina, email: str, trecho_esperado: str) -> str:
    await pagina.fill("#email-reenvio", email)
    await pagina.click("#btn-reenvio")
    await esperar_texto(pagina, "#status-reenvio", trecho_esperado)
    await aguardar_ate(
        lambda: pagina.evaluate("""() => {
            const b = document.getElementById('btn-reenvio');
            return !b.disabled && b.textContent.trim() === 'Enviar novo link';
        }"""),
        5, "botão Enviar novo link livre",
    )
    return await texto(pagina, "#status-reenvio")


# JS: contraste dos textos visíveis (WCAG 2.1 AA).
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
    ".rodape", ".marca-nome", ".marca-frase", ".campo label", ".campo input",
    ".mostrar-senhas", ".dica", ".status-form.erro", ".status-form.sucesso",
    ".reenvio h2", ".reenvio label", ".texto-reenvio", ".reenvio input",
    ".status-reenvio.sucesso", ".status-reenvio.erro",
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
    for (const el of cartao.querySelectorAll("input, button, a, h1, p, label")) {
      const q = el.getBoundingClientRect();
      const st = getComputedStyle(el);
      if (q.width === 0 || q.height === 0 || st.visibility === "hidden") continue;
      if (q.left < r.left - 1 || q.right > r.right + 1) {
        problemas.push((el.id || el.tagName) + " vazou do cartão: " + Math.round(q.left) + ".." + Math.round(q.right));
      }
    }
  }
  return problemas;
}
"""


async def conferir_sem_overflow(pagina, rotulo: str) -> None:
    problemas = await pagina.evaluate(JS_SEM_OVERFLOW)
    verificar(not problemas, f"overflow horizontal em {rotulo}: {problemas!r}")


JS_ALVOS = r"""
(seletores) => {
  const problemas = [];
  for (const sel of seletores) {
    for (const el of document.querySelectorAll(sel)) {
      const r = el.getBoundingClientRect();
      const st = getComputedStyle(el);
      if (r.width === 0 || r.height === 0 || st.visibility === "hidden") continue;
      if (el.offsetParent === null && st.position !== "fixed") continue;
      if (r.height < 44 || r.width < 44) {
        problemas.push({ sel, id: el.id, largura: Math.round(r.width), altura: Math.round(r.height) });
      }
    }
  }
  return problemas;
}
"""
SELETORES_ALVOS = [
    "button", "a.botao", "#form-senha input[type='password']", "#form-reenvio input[type='email']",
    "label.mostrar-senhas",
]


async def conferir_alvos_toque(pagina, rotulo: str) -> None:
    problemas = await pagina.evaluate(JS_ALVOS, SELETORES_ALVOS)
    verificar(not problemas, f"alvos de toque menores que 44 px em {rotulo}: {problemas!r}")


# ---------------------------------------------------------------------------
# Casos
# ---------------------------------------------------------------------------

@caso("hash_implicito_sucesso_e_logout")
async def caso_hash_sucesso(amb: Ambiente):
    mock = MockSupabase()
    email = "maria@exemplo.com"
    mock.adicionar_sessao(ACCESS_RECUPERACAO, email)
    mock.definir_senha(email, "SenhaAntiga123")
    contexto = await amb.novo_contexto(mock)
    pagina = await amb.nova_pagina(contexto)

    await pagina.goto(
        amb.url(f"#access_token={ACCESS_RECUPERACAO}&refresh_token=refresh-teste-123456&"
                "expires_in=3600&token_type=bearer&type=recovery"),
        wait_until="domcontentloaded",
    )
    await esperar_estado(pagina, "formulario")
    verificar(await titulo_visivel(pagina) == ("titulo-formulario", "Crie uma nova senha"),
              "título do formulário de nova senha")
    verificar(await texto(pagina, "#email-formulario") == email, "e-mail da conta deveria aparecer")
    conferir_url_limpa(pagina, amb.url())
    verificar(await foco(pagina) == "titulo-formulario", "foco deveria ir para o título do formulário")

    chamadas_user = mock.chamadas("/auth/v1/user")
    verificar(len(chamadas_user) == 1 and chamadas_user[0]["metodo"] == "GET",
              f"deveria conferir a sessão uma vez: {chamadas_user!r}")
    verificar(chamadas_user[0]["authorization"] == f"Bearer {ACCESS_RECUPERACAO}",
              "GET /user deveria usar o token do hash")
    verificar(chamadas_user[0]["apikey"] == CHAVE_PUBLICA, "deveria usar a chave publishable")
    verificar(not mock.chamadas("/auth/v1/verify"), "fluxo com # não deve chamar /verify")
    await conferir_armazenamento_vazio(contexto, pagina, "formulário aberto")

    # Mostrar/ocultar senhas.
    await preencher_senhas(pagina, SENHA_NOVA)
    await pagina.check("#mostrar-senhas")
    verificar(await pagina.get_attribute("#nova-senha", "type") == "text" and
              await pagina.get_attribute("#confirmar-senha", "type") == "text",
              "mostrar senhas deveria trocar os dois campos para texto")
    await pagina.uncheck("#mostrar-senhas")
    verificar(await pagina.get_attribute("#nova-senha", "type") == "password" and
              await pagina.get_attribute("#confirmar-senha", "type") == "password",
              "ocultar senhas deveria voltar os dois campos para senha")

    await salvar_senha(pagina)
    await esperar_estado(pagina, "sucesso")
    verificar(await titulo_visivel(pagina) == ("titulo-sucesso", "Senha alterada com sucesso!"),
              "título de sucesso")
    verificar(await texto(pagina, "#email-sucesso") == email, "e-mail deveria aparecer no sucesso")
    verificar(await foco(pagina) == "titulo-sucesso", "foco deveria ir para o título de sucesso")
    verificar(mock.senha_atual(email) == SENHA_NOVA, "a nova senha deveria ter sido salva no Supabase simulado")

    puts = [r for r in mock.chamadas("/auth/v1/user") if r["metodo"] == "PUT"]
    verificar(len(puts) == 1, f"deveria haver um PUT /user: {puts!r}")
    verificar(puts[0]["corpo"] == {"password": SENHA_NOVA}, f"corpo do PUT: {puts[0]['corpo']!r}")
    verificar(puts[0]["authorization"] == f"Bearer {ACCESS_RECUPERACAO}", "PUT deveria usar o token da sessão")
    await aguardar_ate(lambda: len(mock.chamadas("/auth/v1/logout")) == 1, 5, "logout da sessão temporária")
    logout = mock.chamadas("/auth/v1/logout")[0]
    verificar(logout["authorization"] == f"Bearer {ACCESS_RECUPERACAO}", "logout deveria usar o token temporário")
    verificar(ACCESS_RECUPERACAO not in mock.sessoes, "sessão temporária deveria ser revogada")

    conferir_url_limpa(pagina, amb.url())
    await conferir_armazenamento_vazio(contexto, pagina, "depois do sucesso")
    verificar(await visivel(pagina, "#voltar-integra"), "botão de voltar para a Integra deveria aparecer")
    await asyncio.sleep(0.45)
    await amb.screenshot(pagina, "recuperacao-01-sucesso-desktop")
    await conferir_contraste(pagina, "sucesso")
    await conferir_alvos_toque(pagina, "sucesso")


@caso("token_hash_sucesso_tipos_com_e_sem_type")
async def caso_token_hash_sucesso(amb: Ambiente):
    mock = MockSupabase()
    email_a = "ana@exemplo.com"
    email_b = "bia@exemplo.com"
    token_b = TOKEN_RECUPERACAO + "_sem_tipo"
    mock.adicionar_token(TOKEN_RECUPERACAO, email_a, tipo="recovery")
    mock.adicionar_token(token_b, email_b, tipo="recovery")
    contexto = await amb.novo_contexto(mock)
    pagina = await amb.nova_pagina(contexto)

    await pagina.goto(amb.url(f"?token_hash={TOKEN_RECUPERACAO}&type=recovery"), wait_until="domcontentloaded")
    await esperar_estado(pagina, "formulario")
    verificar(await texto(pagina, "#email-formulario") == email_a, "e-mail vindo do /verify")
    conferir_url_limpa(pagina, amb.url())
    verifies = mock.chamadas("/auth/v1/verify")
    verificar(len(verifies) == 1, f"deveria chamar /verify uma vez: {verifies!r}")
    verificar(verifies[0]["corpo"] == {"type": "recovery", "token_hash": TOKEN_RECUPERACAO},
              f"corpo do /verify: {verifies[0]['corpo']!r}")
    verificar(verifies[0]["apikey"] == CHAVE_PUBLICA, "deveria usar a chave publishable")
    await conferir_armazenamento_vazio(contexto, pagina, "formulário vindo do token_hash")
    await asyncio.sleep(0.45)
    await amb.screenshot(pagina, "recuperacao-02-formulario-desktop")
    await conferir_contraste(pagina, "formulário")
    await conferir_alvos_toque(pagina, "formulário")

    await preencher_senhas(pagina, SENHA_NOVA)
    await salvar_senha(pagina)
    await esperar_estado(pagina, "sucesso")
    verificar(mock.senha_atual(email_a) == SENHA_NOVA, "senha da ana deveria ter sido alterada")
    verificar(mock.tokens[TOKEN_RECUPERACAO][1] is True, "token_hash deveria ficar marcado como usado")
    await aguardar_ate(lambda: len(mock.chamadas("/auth/v1/logout")) == 1, 5, "logout da ana")

    # Sem o parâmetro type, o token_hash é tratado como recuperação.
    pagina_b = await amb.nova_pagina(contexto)
    await pagina_b.goto(amb.url(f"?token_hash={token_b}"), wait_until="domcontentloaded")
    await esperar_estado(pagina_b, "formulario")
    verificar(await texto(pagina_b, "#email-formulario") == email_b, "type omitido deveria funcionar")
    verificar(mock.chamadas("/auth/v1/verify")[-1]["corpo"] == {"type": "recovery", "token_hash": token_b},
              "type omitido deveria virar recovery no /verify")
    conferir_url_limpa(pagina_b, amb.url())


@caso("confirmacao_encaminha_recuperacao")
async def caso_confirmacao_encaminha(amb: Ambiente):
    mock = MockSupabase()
    email_a = "carla@exemplo.com"
    email_b = "diego@exemplo.com"
    mock.adicionar_token(TOKEN_RECUPERACAO, email_a, tipo="recovery")
    mock.adicionar_sessao(ACCESS_RECUPERACAO, email_b)

    contexto = await amb.novo_contexto(mock)
    pagina = await amb.nova_pagina(contexto)
    await pagina.goto(amb.url_confirmacao(f"?token_hash={TOKEN_RECUPERACAO}&type=recovery"), wait_until="domcontentloaded")
    await esperar_estado(pagina, "formulario")
    verificar(pagina.url == amb.url(), f"deveria terminar em recovery.html limpo: {pagina.url!r}")
    verificar(await texto(pagina, "#email-formulario") == email_a, "encaminhamento com token_hash")
    verificar(mock.chamadas("/auth/v1/verify")[-1]["corpo"] ==
              {"type": "recovery", "token_hash": TOKEN_RECUPERACAO}, "verify após encaminhamento")
    await preencher_senhas(pagina, SENHA_NOVA)
    await salvar_senha(pagina)
    await esperar_estado(pagina, "sucesso")
    verificar(mock.senha_atual(email_a) == SENHA_NOVA, "senha deveria ser alterada após encaminhamento")

    # Redirecionamento padrão com tokens no #: confirmacao.html não confirma,
    # apenas encaminha para recovery.html.
    contexto_b = await amb.novo_contexto(mock)
    pagina_b = await amb.nova_pagina(contexto_b)
    await pagina_b.goto(amb.url_confirmacao(f"#access_token={ACCESS_RECUPERACAO}&type=recovery"),
                        wait_until="domcontentloaded")
    await esperar_estado(pagina_b, "formulario")
    verificar(pagina_b.url == amb.url(), f"deveria terminar em recovery.html limpo: {pagina_b.url!r}")
    verificar(await texto(pagina_b, "#email-formulario") == email_b, "encaminhamento com access_token")
    corpo = await corpo_texto(pagina_b)
    verificar("E-mail confirmado" not in corpo and "Confirmação de e-mail" not in corpo,
              "confirmacao.html não deveria confirmar um token de recuperação")
    verificar(await visivel(pagina_b, "#form-senha"), "formulário de nova senha deveria aparecer")

    # type=recovery sem token também vai para a página de recuperação.
    contexto_c = await amb.novo_contexto(mock)
    pagina_c = await amb.nova_pagina(contexto_c)
    await pagina_c.goto(amb.url_confirmacao("?type=recovery"), wait_until="domcontentloaded")
    await esperar_estado(pagina_c, "invalido")
    verificar(pagina_c.url == amb.url(), "deveria terminar em recovery.html limpo")
    verificar(await titulo_visivel(pagina_c) == ("titulo-invalido", "Link de recuperação não encontrado"),
              "título de link ausente na página de recuperação")


@caso("validacao_local_senha")
async def caso_validacao_local(amb: Ambiente):
    mock = MockSupabase()
    mock.adicionar_sessao(ACCESS_RECUPERACAO, "maria@exemplo.com")
    contexto = await amb.novo_contexto(mock)
    pagina = await amb.nova_pagina(contexto)
    await pagina.goto(amb.url(f"#access_token={ACCESS_RECUPERACAO}&type=recovery"), wait_until="domcontentloaded")
    await esperar_estado(pagina, "formulario")

    await salvar_senha(pagina)
    await esperar_texto(pagina, "#status-senha", "pelo menos 6 caracteres")
    verificar(await foco(pagina) == "nova-senha", "foco deveria ir para a nova senha")
    verificar(await visivel(pagina, "#status-senha"), "mensagem de erro deveria aparecer")
    await conferir_contraste(pagina, "erro de validação")

    await preencher_senhas(pagina, "12345")
    await salvar_senha(pagina)
    verificar("pelo menos 6 caracteres" in await texto(pagina, "#status-senha"), "senha curta deveria ser recusada")

    await preencher_senhas(pagina, "123456", "654321")
    await salvar_senha(pagina)
    await esperar_texto(pagina, "#status-senha", "As duas senhas estão diferentes")
    verificar(await foco(pagina) == "confirmar-senha", "foco deveria ir para a confirmação")

    puts = [r for r in mock.chamadas("/auth/v1/user") if r["metodo"] == "PUT"]
    verificar(not puts, f"não deveria chamar PUT /user com dados inválidos: {puts!r}")
    verificar(mock.senha_atual("maria@exemplo.com") is None, "senha não deveria ter sido alterada")
    await asyncio.sleep(0.45)
    await amb.screenshot(pagina, "recuperacao-03-validacao-desktop")


@caso("erros_salvar_e_nova_tentativa")
async def caso_erros_salvar(amb: Ambiente):
    mock = MockSupabase()
    email = "maria@exemplo.com"
    mock.adicionar_sessao(ACCESS_RECUPERACAO, email)
    mock.definir_senha(email, "SenhaAntiga123")
    mock.overrides["update_user"].extend([
        (500, {"code": 500, "error_code": "unexpected_failure", "msg": "Internal error"}),
        (429, {"code": 429, "error_code": "over_request_rate_limit", "msg": "Request rate limit reached"}),
        (422, {"code": 422, "error_code": "weak_password", "msg": "Password should be at least 6 characters."}),
        (422, {"code": 422, "error_code": "same_password", "msg": "New password should be different from the old password."}),
        "abort",
    ])
    contexto = await amb.novo_contexto(mock)
    pagina = await amb.nova_pagina(contexto)
    await pagina.goto(amb.url(f"#access_token={ACCESS_RECUPERACAO}&type=recovery"), wait_until="domcontentloaded")
    await esperar_estado(pagina, "formulario")
    await preencher_senhas(pagina, SENHA_NOVA)

    esperados = [
        ("Não foi possível salvar a nova senha agora", "erro de servidor"),
        ("Muitas tentativas seguidas", "excesso de tentativas"),
        ("A senha é muito fraca", "senha fraca"),
        ("diferente da senha antiga", "senha igual à antiga"),
        ("Não foi possível conectar ao servidor", "falha de rede"),
    ]
    for trecho, rotulo in esperados:
        await salvar_senha(pagina)
        await esperar_texto(pagina, "#status-senha", trecho)
        await esperar_botao_salvar_livre(pagina)
        verificar(await visivel(pagina, "#form-senha"), f"formulário deveria continuar em {rotulo}")
        verificar(await visivel(pagina, "#status-senha"), f"mensagem deveria aparecer em {rotulo}")
        verificar(mock.senha_atual(email) == "SenhaAntiga123", f"senha não deveria mudar em {rotulo}")
        await conferir_contraste(pagina, rotulo)
    await asyncio.sleep(0.45)
    await amb.screenshot(pagina, "recuperacao-04-erro-ao-salvar-desktop")

    # Sem override, a próxima tentativa conclui.
    await salvar_senha(pagina)
    await esperar_estado(pagina, "sucesso")
    verificar(mock.senha_atual(email) == SENHA_NOVA, "senha deveria mudar na tentativa final")
    puts = [r for r in mock.chamadas("/auth/v1/user") if r["metodo"] == "PUT"]
    verificar(len(puts) == 6, f"esperados 6 PUTs (5 erros + sucesso), vieram {len(puts)}")


@caso("sessao_expira_ao_salvar")
async def caso_sessao_expira(amb: Ambiente):
    mock = MockSupabase()
    email = "maria@exemplo.com"
    mock.adicionar_sessao(ACCESS_RECUPERACAO, email)
    mock.overrides["update_user"].append((401, {"code": 401, "error_code": "bad_jwt", "msg": "invalid JWT"}))
    contexto = await amb.novo_contexto(mock)
    pagina = await amb.nova_pagina(contexto)
    await pagina.goto(amb.url(f"#access_token={ACCESS_RECUPERACAO}&type=recovery"), wait_until="domcontentloaded")
    await esperar_estado(pagina, "formulario")
    await preencher_senhas(pagina, SENHA_NOVA)
    await salvar_senha(pagina)
    await esperar_estado(pagina, "invalido")
    verificar(await titulo_visivel(pagina) == ("titulo-invalido", "Link inválido ou expirado"),
              "sessão expirada deveria virar link inválido")
    verificar(await visivel(pagina, "#bloco-reenvio"), "formulário de novo link deveria aparecer")
    verificar(mock.senha_atual(email) is None, "senha não deveria ter sido alterada")
    conferir_url_limpa(pagina, amb.url())
    await sem_detalhes_tecnicos(pagina, ["bad_jwt", "401", "jwt", "supabase", "http"])


@caso("verificacao_erros_e_retry")
async def caso_verificacao_erros(amb: Ambiente):
    mock = MockSupabase()
    mock.adicionar_token(TOKEN_RECUPERACAO, "maria@exemplo.com", tipo="recovery")
    mock.overrides["verify"].extend([
        "abort",
        (500, {"code": 500, "error_code": "unexpected_failure", "msg": "Internal error"}),
        (429, {"code": 429, "error_code": "over_request_rate_limit", "msg": "Request rate limit reached"}),
        (418, {"code": 418, "error_code": "teapot", "msg": "I'm a teapot"}),
    ])
    contexto = await amb.novo_contexto(mock)
    pagina = await amb.nova_pagina(contexto)
    await pagina.goto(amb.url(f"?token_hash={TOKEN_RECUPERACAO}&type=recovery"), wait_until="domcontentloaded")

    esperados = [
        ("Não foi possível verificar agora", "internet oscilou", "rede"),
        ("Não foi possível verificar agora", "servidor de recuperação", "servidor"),
        ("Aguarde um pouco para tentar de novo", "Muitas tentativas seguidas", "taxa"),
        ("Não foi possível verificar agora", "Algo inesperado aconteceu", "genérico"),
    ]
    for titulo_esperado, trecho, rotulo in esperados:
        await esperar_estado(pagina, "erro")
        verificar(await titulo_visivel(pagina) == ("titulo-erro", titulo_esperado),
                  f"título de erro em {rotulo}")
        await esperar_texto(pagina, "#texto-erro", trecho)
        verificar(await visivel(pagina, "#btn-tentar") and await visivel(pagina, "#bloco-reenvio"),
                  f"retry e reenvio deveriam aparecer em {rotulo}")
        verificar(not await visivel(pagina, "#form-senha"), f"formulário não deveria aparecer em {rotulo}")
        conferir_url_limpa(pagina, amb.url())
        await conferir_contraste(pagina, f"erro {rotulo}")
        await conferir_alvos_toque(pagina, f"erro {rotulo}")
        await pagina.click("#btn-tentar")

    await esperar_estado(pagina, "formulario")
    verificar(await texto(pagina, "#email-formulario") == "maria@exemplo.com", "retry final deveria abrir o formulário")
    verificar(len(mock.chamadas("/auth/v1/verify")) == 5, "deveria ter tentado verificar 5 vezes")
    await sem_detalhes_tecnicos(pagina, ["500", "429", "418", "teapot", "internal error", "supabase"])


@caso("erro_no_hash_e_retry")
async def caso_erro_hash(amb: Ambiente):
    mock = MockSupabase()
    mock.adicionar_sessao(ACCESS_RECUPERACAO, "maria@exemplo.com")
    mock.overrides["user"].extend([
        (500, {"code": 500, "error_code": "unexpected_failure", "msg": "Internal error"}),
        (429, {"code": 429, "error_code": "over_request_rate_limit", "msg": "Request rate limit reached"}),
    ])
    contexto = await amb.novo_contexto(mock)
    pagina = await amb.nova_pagina(contexto)
    await pagina.goto(amb.url(f"#access_token={ACCESS_RECUPERACAO}&type=recovery"), wait_until="domcontentloaded")
    await esperar_estado(pagina, "erro")
    await esperar_texto(pagina, "#texto-erro", "servidor de recuperação")
    await pagina.click("#btn-tentar")
    await esperar_estado(pagina, "erro")
    await esperar_texto(pagina, "#texto-erro", "Muitas tentativas seguidas")
    await pagina.click("#btn-tentar")
    await esperar_estado(pagina, "formulario")
    verificar(len(mock.chamadas("/auth/v1/user")) == 3, "GET /user deveria ter sido repetido 3 vezes")
    conferir_url_limpa(pagina, amb.url())


@caso("links_invalidos_sem_chamadas")
async def caso_links_invalidos(amb: Ambiente):
    mock = MockSupabase()
    email = "maria@exemplo.com"
    mock.adicionar_token(TOKEN_RECUPERACAO, email, tipo="recovery", usado=True)
    contexto = await amb.novo_contexto(mock)
    pagina = await amb.nova_pagina(contexto)

    # Página aberta sem link.
    await pagina.goto(amb.url(), wait_until="domcontentloaded")
    await esperar_estado(pagina, "invalido")
    verificar(await titulo_visivel(pagina) == ("titulo-invalido", "Link de recuperação não encontrado"),
              "título ao abrir sem link")
    verificar("precisa do link que chegou no seu e-mail" in await corpo_texto(pagina), "orientação sem link")
    verificar(await visivel(pagina, "#bloco-reenvio"), "reenvio deveria aparecer sem link")
    verificar(await foco(pagina) == "titulo-invalido", "foco deveria ir para o título")
    verificar(pagina.url == amb.url(), "URL sem parâmetros não deveria mudar")
    await asyncio.sleep(0.45)
    await amb.screenshot(pagina, "recuperacao-05-sem-link-desktop")
    await conferir_contraste(pagina, "sem link")

    # Token_hash curto ou malformado.
    await pagina.goto(amb.url("?token_hash=curto&type=recovery"), wait_until="domcontentloaded")
    await esperar_estado(pagina, "invalido")
    verificar(await titulo_visivel(pagina) == ("titulo-invalido", "Link inválido ou expirado"), "token curto")
    verificar("Não foi possível ler este link de recuperação" in await corpo_texto(pagina), "texto de formato")
    conferir_url_limpa(pagina, amb.url())

    # Tipo errado no token_hash.
    for tipo in ("email", "signup", "invite", "magiclink"):
        await pagina.goto(amb.url(f"?token_hash={TOKEN_RECUPERACAO}&type={tipo}"), wait_until="domcontentloaded")
        await esperar_estado(pagina, "invalido")
        verificar(await titulo_visivel(pagina) == ("titulo-invalido", "Este link não é de recuperação"),
                  f"tipo {tipo!r} deveria ser recusado")
        conferir_url_limpa(pagina, amb.url())

    # Código PKCE sem verificador: pede novo link.
    await pagina.goto(amb.url("?code=abc123def456"), wait_until="domcontentloaded")
    await esperar_estado(pagina, "invalido")
    verificar(await titulo_visivel(pagina) == ("titulo-invalido", "Link inválido ou expirado"), "code")
    verificar("no mesmo navegador" in await corpo_texto(pagina), "orientação para code")
    verificar(await visivel(pagina, "#bloco-reenvio"), "reenvio deveria aparecer para code")
    conferir_url_limpa(pagina, amb.url())

    # Erro devolvido pelo Supabase no #.
    await pagina.goto("about:blank")
    await pagina.goto(
        amb.url("#error=access_denied&error_code=otp_expired&"
                "error_description=Email+link+is+invalid+or+has+expired"),
        wait_until="domcontentloaded",
    )
    await esperar_estado(pagina, "invalido")
    verificar(await titulo_visivel(pagina) == ("titulo-invalido", "Link inválido ou expirado"), "erro do Supabase")
    corpo = await corpo_texto(pagina)
    verificar("expirou ou já foi usado" in corpo, "mensagem amigável de link expirado")
    await sem_detalhes_tecnicos(pagina, ["otp_expired", "access_denied", "email link is invalid", "error_description"])
    conferir_url_limpa(pagina, amb.url())

    # Token de sessão de outro tipo no #.
    await pagina.goto("about:blank")
    await pagina.goto(amb.url(f"#access_token={ACCESS_RECUPERACAO}&type=signup"), wait_until="domcontentloaded")
    await esperar_estado(pagina, "invalido")
    verificar(await titulo_visivel(pagina) == ("titulo-invalido", "Este link não é de recuperação"),
              "access_token de cadastro não deveria abrir a recuperação")
    conferir_url_limpa(pagina, amb.url())

    verificar(mock.chamadas() == [], f"nenhuma chamada ao Supabase deveria ter sido feita: {mock.chamadas()!r}")

    # Token_hash já usado: o Supabase recusa e a página mostra link expirado.
    await pagina.goto(amb.url(f"?token_hash={TOKEN_RECUPERACAO}&type=recovery"), wait_until="domcontentloaded")
    await esperar_estado(pagina, "invalido")
    verificar(await titulo_visivel(pagina) == ("titulo-invalido", "Link inválido ou expirado"), "token usado")
    verificar(len(mock.chamadas("/auth/v1/verify")) == 1, "token usado deveria ter tentado verificar uma vez")
    verificar(await visivel(pagina, "#bloco-reenvio"), "reenvio deveria aparecer para token usado")
    conferir_url_limpa(pagina, amb.url())
    await asyncio.sleep(0.45)
    await amb.screenshot(pagina, "recuperacao-06-link-expirado-desktop")


@caso("reenvio_validacao_e_respostas")
async def caso_reenvio(amb: Ambiente):
    mock = MockSupabase()
    contexto = await amb.novo_contexto(mock)
    pagina = await amb.nova_pagina(contexto)
    await pagina.goto(amb.url(), wait_until="domcontentloaded")
    await esperar_estado(pagina, "invalido")

    await pagina.click("#btn-reenvio")
    await esperar_texto(pagina, "#status-reenvio", "Digite um e-mail válido")
    verificar(await foco(pagina) == "email-reenvio", "foco deveria ir para o e-mail")
    await pagina.fill("#email-reenvio", "sem-arroba")
    await pagina.click("#btn-reenvio")
    verificar("Digite um e-mail válido" in await texto(pagina, "#status-reenvio"), "e-mail inválido local")
    verificar(not mock.chamadas("/auth/v1/recover"), "não deveria chamar /recover com e-mail inválido")

    status = await enviar_reenvio(pagina, "maria@exemplo.com", "Se este e-mail estiver cadastrado")
    verificar("novo link de recuperação" in status, "mensagem neutra de envio")
    recover = mock.chamadas("/auth/v1/recover")
    verificar(len(recover) == 1, f"deveria chamar /recover uma vez: {recover!r}")
    verificar(recover[0]["corpo"] == {"email": "maria@exemplo.com", "redirect_to": amb.url()},
              f"corpo do /recover: {recover[0]['corpo']!r}")
    verificar(recover[0]["apikey"] == CHAVE_PUBLICA, "deveria usar a chave publishable")
    verificar(await pagina.input_value("#email-reenvio") == "", "campo de e-mail deveria ser limpo após o envio")
    await conferir_contraste(pagina, "reenvio com sucesso")

    mock.overrides["recover"].extend([
        (429, {"code": 429, "error_code": "over_email_send_rate_limit", "msg": "Email rate limit exceeded"}),
        (429, {"code": 429, "error_code": "over_request_rate_limit", "msg": "Request rate limit reached"}),
        (400, {"code": 400, "error_code": "email_address_not_authorized", "msg": "Email address not authorized"}),
        (400, {"code": 400, "error_code": "validation_failed", "msg": "Invalid email address"}),
        (400, {"code": 400, "error_code": "email_address_invalid", "msg": "Email address is invalid"}),
        (500, {"code": 500, "error_code": "unexpected_failure", "msg": "Internal error"}),
        "abort",
    ])
    casos = [
        ("Muitos e-mails foram enviados em pouco tempo", "limite de e-mails"),
        ("Muitos pedidos seguidos", "limite de requisições"),
        ("Não foi possível enviar o e-mail para este endereço", "e-mail não autorizado"),
        ("Digite um e-mail válido", "e-mail inválido do servidor"),
        ("Digite um e-mail válido", "email_address_invalid"),
        ("Não foi possível pedir um novo link agora", "erro de servidor"),
        ("Não foi possível conectar ao servidor", "falha de rede"),
    ]
    for trecho, rotulo in casos:
        await enviar_reenvio(pagina, "maria@exemplo.com", trecho)
        verificar(await visivel(pagina, "#status-reenvio"), f"mensagem deveria aparecer em {rotulo}")
        await conferir_contraste(pagina, f"reenvio {rotulo}")

    verificar(len(mock.chamadas("/auth/v1/recover")) == 8, "deveria haver 8 chamadas a /recover")
    await sem_detalhes_tecnicos(pagina, [
        "500", "429", "unexpected_failure", "validation_failed", "supabase",
        "over_email_send_rate_limit", "over_request_rate_limit", "email rate limit",
        "email_address_not_authorized", "email address not authorized",
    ])
    await asyncio.sleep(0.45)
    await amb.screenshot(pagina, "recuperacao-07-reenvio-desktop")


@caso("acessibilidade_movimento_reduzido_foco_e_contraste")
async def caso_acessibilidade(amb: Ambiente):
    mock = MockSupabase()
    mock.adicionar_sessao(ACCESS_RECUPERACAO, "maria@exemplo.com")
    contexto = await amb.novo_contexto(mock, reduced_motion="reduce")
    pagina = await amb.nova_pagina(contexto)
    await pagina.goto(amb.url(f"#access_token={ACCESS_RECUPERACAO}&type=recovery"), wait_until="domcontentloaded")
    await esperar_estado(pagina, "formulario")

    verificar(await pagina.evaluate("window.matchMedia('(prefers-reduced-motion: reduce)').matches"),
              "contexto deveria estar com movimento reduzido")
    duracao = await pagina.evaluate("""() => {
        const el = document.querySelector('#estado-formulario .icone-estado');
        return parseFloat(getComputedStyle(el).animationDuration) || 0;
    }""")
    verificar(duracao <= 0.01, f"animação deveria ser desligada com movimento reduzido: {duracao}")

    verificar(await pagina.get_by_label("Nova senha", exact=True).count() == 1, "label Nova senha")
    verificar(await pagina.get_by_label("Repita a nova senha", exact=True).count() == 1, "label Repita")
    verificar(await pagina.get_by_label("Mostrar senhas", exact=True).count() == 1, "label Mostrar senhas")
    verificar(await foco(pagina) == "titulo-formulario", "foco inicial no título")
    await pagina.keyboard.press("Tab")
    verificar(await foco(pagina) == "nova-senha", "primeiro Tab deveria ir para Nova senha")
    await conferir_contraste(pagina, "formulário com movimento reduzido")
    await conferir_alvos_toque(pagina, "formulário com movimento reduzido")
    await amb.screenshot(pagina, "recuperacao-08-movimento-reduzido-desktop")

    # Estados de link inválido e erro também mantêm foco, contraste e alvos.
    contexto_b = await amb.novo_contexto(mock, reduced_motion="reduce")
    pagina_b = await amb.nova_pagina(contexto_b)
    await pagina_b.goto(amb.url("?token_hash=curto"), wait_until="domcontentloaded")
    await esperar_estado(pagina_b, "invalido")
    verificar(await foco(pagina_b) == "titulo-invalido", "foco no título de inválido")
    await conferir_contraste(pagina_b, "inválido com movimento reduzido")
    await conferir_alvos_toque(pagina_b, "inválido com movimento reduzido")


@caso("layout_mobile_320_estados_e_alvos_de_toque")
async def caso_mobile(amb: Ambiente):
    mock = MockSupabase()
    email_longo = "maria.aparecida.dos.santos.almeida@exemplo-muito-comprido.com.br"
    mock.adicionar_token(TOKEN_RECUPERACAO, email_longo, tipo="recovery")
    mock.overrides["verify"].append((500, {"code": 500, "error_code": "unexpected_failure", "msg": "Internal error"}))
    opcoes_mobile = {"viewport": {"width": 390, "height": 844}, "device_scale_factor": 2, "is_mobile": True, "has_touch": True}
    contexto = await amb.novo_contexto(mock, **opcoes_mobile)
    pagina = await amb.nova_pagina(contexto)
    await pagina.goto(amb.url(f"?token_hash={TOKEN_RECUPERACAO}&type=recovery"), wait_until="domcontentloaded")
    await esperar_estado(pagina, "erro")
    await conferir_sem_overflow(pagina, "erro (390 px)")
    await conferir_contraste(pagina, "erro (mobile)")
    await conferir_alvos_toque(pagina, "erro (390 px)")
    await asyncio.sleep(0.45)
    await amb.screenshot(pagina, "recuperacao-09-erro-mobile")

    await pagina.click("#btn-tentar")
    await esperar_estado(pagina, "formulario")
    verificar(await texto(pagina, "#email-formulario") == email_longo, "e-mail longo deveria aparecer inteiro")
    await conferir_sem_overflow(pagina, "formulário (390 px)")
    await conferir_contraste(pagina, "formulário (mobile)")
    await conferir_alvos_toque(pagina, "formulário (390 px)")
    await asyncio.sleep(0.45)
    await amb.screenshot(pagina, "recuperacao-10-formulario-mobile")

    await pagina.set_viewport_size({"width": 320, "height": 640})
    await asyncio.sleep(0.25)
    await conferir_sem_overflow(pagina, "formulário (320 px)")
    await conferir_alvos_toque(pagina, "formulário (320 px)")
    await amb.screenshot(pagina, "recuperacao-11-formulario-320")

    await preencher_senhas(pagina, SENHA_NOVA)
    await salvar_senha(pagina)
    await esperar_estado(pagina, "sucesso")
    await conferir_sem_overflow(pagina, "sucesso (320 px)")
    await conferir_contraste(pagina, "sucesso (mobile)")
    await conferir_alvos_toque(pagina, "sucesso (320 px)")
    await asyncio.sleep(0.45)
    await amb.screenshot(pagina, "recuperacao-12-sucesso-320")

    contexto_b = await amb.novo_contexto(mock, **opcoes_mobile)
    pagina_b = await amb.nova_pagina(contexto_b)
    await pagina_b.goto(amb.url(), wait_until="domcontentloaded")
    await esperar_estado(pagina_b, "invalido")
    verificar(await visivel(pagina_b, "#bloco-reenvio"), "reenvio deveria aparecer no celular")
    await conferir_sem_overflow(pagina_b, "link inválido (390 px)")
    await conferir_contraste(pagina_b, "link inválido (mobile)")
    await conferir_alvos_toque(pagina_b, "link inválido (390 px)")
    await asyncio.sleep(0.45)
    await amb.screenshot(pagina_b, "recuperacao-13-invalido-mobile")


# ---------------------------------------------------------------------------
# Verificação estática
# ---------------------------------------------------------------------------

def verificar_estatico() -> None:
    caminho = RAIZ / "supabase" / "recovery.html"
    texto_pagina = caminho.read_text(encoding="utf-8")
    config = json.loads((RAIZ / "config" / "supabase.json").read_text(encoding="utf-8"))
    origem = config["supabaseUrl"].rstrip("/")

    for trecho in [
        "<title>Recuperação de senha — Integra</title>",
        '<meta name="referrer" content="no-referrer">',
        '<meta name="robots" content="noindex, nofollow">',
        f"connect-src {origem}", "default-src 'none'", 'form-action \'self\'', "base-uri 'none'",
        config["supabaseAnonKey"], "token_hash", "recovery",
    ]:
        verificar(trecho in texto_pagina, f"trecho ausente em recovery.html: {trecho!r}")

    for proibido in [
        "service_role", "sb_secret_", "innerHTML", "outerHTML", "insertAdjacentHTML",
        "eval(", "document.write", "new Function", "localStorage", "sessionStorage",
        "document.cookie", "window.name", "javascript:",
    ]:
        verificar(proibido not in texto_pagina, f"trecho proibido em recovery.html: {proibido!r}")

    verificar(not re.search(r"eyJ[A-Za-z0-9_-]{30,}", texto_pagina), "não deveria haver JWT embutido")
    verificar(not re.search(r"<script[^>]+\bsrc\s*=", texto_pagina, re.I), "não deveria carregar script externo")
    verificar(not re.search(r"<link[^>]+\bhref\s*=\s*[\"']https?://", texto_pagina, re.I),
              "não deveria carregar recurso externo")
    verificar("@import" not in texto_pagina and "url(http" not in texto_pagina, "CSS não deveria buscar recurso externo")
    verificar(not re.search(r"http://(?!www\.w3\.org/)", texto_pagina),
              "não deveria haver endereço http:// na página (fora o namespace SVG)")

    confirmacao = (RAIZ / "supabase" / "confirmacao.html").read_text(encoding="utf-8")
    verificar('tipoBruto === "recovery"' in confirmacao and '"recovery.html"' in confirmacao,
              "confirmacao.html deveria encaminhar links de recuperação")


# ---------------------------------------------------------------------------
# Execução
# ---------------------------------------------------------------------------

async def executar(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Testes da página de recuperação de senha da Integra.")
    parser.add_argument("--navegadores", default="chromium,msedge", help="lista separada por vírgulas (chromium, msedge, chrome)")
    parser.add_argument("--caso", default="", help="roda só casos cujo nome contém um destes textos (separados por vírgula)")
    parser.add_argument("--artefatos", default="", help="pasta para screenshots e relatório")
    args = parser.parse_args(argv)

    artefatos = Path(args.artefatos) if args.artefatos else Path(__import__("tempfile").gettempdir()) / "integra-recuperacao-artefatos"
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
