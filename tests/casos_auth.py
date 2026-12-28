"""Casos de teste: tela de login, cadastro, recuperação de senha e sessão."""
from __future__ import annotations

import time

from e2e_playwright import caso, esperar_texto, verificar
from harness import aguardar
from mock_supabase import USUARIO_TESTE_PADRAO

EMAIL, SENHA = USUARIO_TESTE_PADRAO


def _classe(popup, seletor):
    return popup.get_attribute(seletor, "class") or ""


def _abrir_login(amb):
    popup = amb.abrir_popup()
    popup.wait_for_selector("#tela-login:not([hidden])", timeout=8000)
    popup.wait_for_selector("#form-login:not([hidden])", timeout=5000)
    aguardar(lambda: not popup.is_disabled("#btn-login"), 4, "formulário de login habilitado")
    return popup


def _esperar_botao_livre(popup, rotulo):
    aguardar(
        lambda: not popup.is_disabled("#btn-login") and popup.inner_text("#btn-login").strip() == rotulo,
        5,
        f"botão de login voltar a {rotulo!r}",
    )


# ---------------------------------------------------------------------------
# Tela de login
# ---------------------------------------------------------------------------


@caso("login_tela_inicial")
def _(amb):
    popup = _abrir_login(amb)
    verificar(popup.title() == "Integra — Tecnologia que inclui.", f"título do popup: {popup.title()!r}")
    verificar(popup.inner_text("h1").strip() == "Integra", "nome curto Integra no topo do login")
    verificar(popup.inner_text(".marca-slogan").strip() == "Tecnologia que inclui.", "slogan abaixo do nome")
    verificar(popup.is_visible("#login-email"), "campo de e-mail deveria estar visível")
    verificar(popup.is_visible("#login-senha"), "campo de senha deveria estar visível")
    verificar(popup.is_visible("#btn-login"), "botão Entrar deveria estar visível")
    verificar(popup.inner_text("#aba-entrar").strip() == "Entrar")
    verificar(popup.get_attribute("#aba-entrar", "aria-pressed") == "true")
    verificar(popup.get_attribute("#aba-criar", "aria-pressed") == "false")
    verificar(not popup.is_visible("#tela-app"), "a tela do aplicativo deve ficar escondida sem login")
    verificar(not popup.is_visible("#login-nao-configurado"), "configuração de teste deveria estar ativa")
    verificar(not popup.is_visible("#login-mensagem"), "nenhuma mensagem deveria aparecer no início")
    verificar(popup.is_visible("#login-esqueci"), "link de recuperação deveria estar visível")
    verificar(not popup.is_visible("#login-voltar"))
    # Tamanho mínimo dos alvos de toque (UX para idosos): >= 44px de altura
    alturas = popup.evaluate(
        """() => ["#aba-entrar", "#aba-criar", "#login-email", "#login-senha", "#btn-login", "#mostrar-senha"]
              .map((s) => ({ s, h: Math.round(document.querySelector(s).getBoundingClientRect().height) }))"""
    )
    pequenos = [item for item in alturas if item["h"] < 44]
    verificar(not pequenos, f"controles menores que 44px na tela de login: {pequenos}")
    amb.screenshot(popup, "popup-login", full_page=False)


@caso("login_validacao_campos")
def _(amb):
    popup = _abrir_login(amb)
    popup.click("#btn-login")
    esperar_texto(popup, "#login-mensagem", "Digite seu e-mail.")
    verificar("erro" in _classe(popup, "#login-mensagem"), "mensagem deveria ser de erro")
    popup.fill("#login-email", "maria")
    popup.click("#btn-login")
    esperar_texto(popup, "#login-mensagem", "Digite um e-mail válido. Exemplo: maria@email.com")
    popup.fill("#login-email", "maria@exemplo.com")
    popup.click("#btn-login")
    esperar_texto(popup, "#login-mensagem", "Digite sua senha.")
    verificar(popup.evaluate("() => document.activeElement && document.activeElement.id") == "login-senha",
              "o foco deveria ir para o campo de senha")
    verificar(amb.mock["contador"]["login"] == 0, "nenhuma requisição deveria ter sido feita")
    verificar(amb.mock["contador"]["signup"] == 0, "nenhuma requisição deveria ter sido feita")
    verificar(popup.is_visible("#tela-login"), "deveria continuar na tela de login")


@caso("login_credenciais_invalidas")
def _(amb):
    popup = _abrir_login(amb)
    popup.fill("#login-email", EMAIL)
    popup.fill("#login-senha", "senha-errada")
    popup.click("#btn-login")
    esperar_texto(popup, "#login-mensagem", "E-mail ou senha incorretos. Confira e tente novamente.")
    verificar("erro" in _classe(popup, "#login-mensagem"), "mensagem deveria ser de erro")
    verificar(popup.is_visible("#tela-login") and not popup.is_visible("#tela-app"), "deveria continuar no login")
    _esperar_botao_livre(popup, "Entrar")
    verificar(amb.mock["contador"]["login"] == 1, "deveria ter chamado o login exatamente uma vez")
    verificar("integraAuthSession" not in amb.local(popup), "não deveria salvar sessão com senha errada")
    verificar(popup.input_value("#login-senha") == "senha-errada", "a senha digitada deveria permanecer")
    verificar(popup.is_disabled("#login-email") is False, "campos devem voltar a ficar disponíveis")


@caso("login_sucesso")
def _(amb):
    popup = _abrir_login(amb)
    popup.fill("#login-email", EMAIL)
    popup.fill("#login-senha", SENHA)
    popup.click("#btn-login")
    popup.wait_for_selector("#tela-app:not([hidden])", timeout=8000)
    verificar(not popup.is_visible("#tela-login"), "tela de login deveria sumir")
    verificar(amb.texto("#usuario-email") == EMAIL, f"e-mail exibido: {amb.texto('#usuario-email')!r}")
    verificar(popup.input_value("#login-senha") == "", "a senha deve ser limpa após entrar")

    local = amb.local(popup)
    sync = amb.sync(popup)
    sessao = local.get("integraAuthSession")
    verificar(isinstance(sessao, dict), "a sessão deveria estar em storage.local")
    verificar(str(sessao.get("access_token", "")).startswith("access-"), "access_token salvo")
    verificar(str(sessao.get("refresh_token", "")).startswith("refresh-"), "refresh_token salvo")
    verificar(sessao.get("expires_at", 0) > time.time(), "expires_at deveria estar no futuro")
    verificar((sessao.get("user") or {}).get("email") == EMAIL, "e-mail do usuário na sessão")
    verificar("integraAuthSession" not in sync, "a sessão NUNCA deve ser gravada em storage.sync")
    verificar("access_token" not in str(sync), "nenhum token deve aparecer em storage.sync")

    pedidos = [r for r in amb.mock["requisicoes"] if r["caminho"] == "/auth/v1/token"]
    verificar(len(pedidos) == 1, f"esperado 1 pedido de token, veio {len(pedidos)}")
    verificar(pedidos[0]["consulta"].get("grant_type") == ["password"], "grant_type=password")
    verificar(pedidos[0]["corpo"] == {"email": EMAIL, "password": SENHA}, "corpo do login")
    verificar(pedidos[0]["apikey"] == "test-anon-key-0123456789abcdefghijklmnop", "apikey anon enviada")

    esperar_texto(popup, "#status-fala", "Leitura parada.")
    verificar(not popup.is_disabled("#btn-leitor"), "botão do modo de leitura deveria estar habilitado")
    verificar(not popup.is_disabled("#falar"), "botão de leitura em voz alta deveria estar habilitado")
    amb.screenshot(popup, "popup-app", full_page=False)


@caso("login_mostrar_ocultar_senha")
def _(amb):
    popup = _abrir_login(amb)
    popup.fill("#login-senha", "segredo123")
    verificar(popup.get_attribute("#login-senha", "type") == "password")
    verificar(popup.get_attribute("#mostrar-senha", "aria-pressed") == "false")
    verificar(popup.inner_text("#mostrar-senha").strip() == "Mostrar")
    popup.click("#mostrar-senha")
    verificar(popup.get_attribute("#login-senha", "type") == "text", "senha deveria ficar visível")
    verificar(popup.get_attribute("#mostrar-senha", "aria-pressed") == "true")
    verificar(popup.get_attribute("#mostrar-senha", "aria-label") == "Ocultar senha")
    verificar(popup.inner_text("#mostrar-senha").strip() == "Ocultar")
    verificar(popup.input_value("#login-senha") == "segredo123", "o valor digitado é preservado")
    popup.click("#mostrar-senha")
    verificar(popup.get_attribute("#login-senha", "type") == "password", "senha deveria ficar oculta")
    verificar(popup.get_attribute("#mostrar-senha", "aria-pressed") == "false")
    verificar(popup.input_value("#login-senha") == "segredo123", "o valor digitado é preservado")


# ---------------------------------------------------------------------------
# Criar conta
# ---------------------------------------------------------------------------


@caso("criar_conta_sucesso")
def _(amb):
    popup = _abrir_login(amb)
    popup.click("#aba-criar")
    verificar(popup.get_attribute("#aba-criar", "aria-pressed") == "true")
    verificar(popup.inner_text("#btn-login").strip() == "Criar conta")
    verificar(popup.is_visible("#dica-senha"), "dica de senha deveria aparecer ao criar conta")
    verificar(popup.inner_text("#rotulo-senha").strip() == "Crie uma senha")
    verificar(popup.get_attribute("#login-senha", "autocomplete") == "new-password")
    verificar(not popup.is_visible("#login-esqueci"), "esqueci a senha some ao criar conta")
    verificar(not popup.is_visible("#login-voltar"))
    amb.screenshot(popup, "popup-criar-conta", full_page=False)

    popup.fill("#login-email", "nova@exemplo.com")
    popup.fill("#login-senha", "senha123456")
    popup.click("#btn-login")
    popup.wait_for_selector("#tela-app:not([hidden])", timeout=8000)
    verificar(amb.texto("#usuario-email") == "nova@exemplo.com", "e-mail da conta criada")
    sessao = (amb.local(popup) or {}).get("integraAuthSession") or {}
    verificar((sessao.get("user") or {}).get("email") == "nova@exemplo.com", "sessão da conta criada")
    verificar(amb.mock["contador"]["signup"] == 1 and amb.mock["contador"]["login"] == 0,
              "cadastro deveria chamar /signup e não /token")
    pedidos = [r for r in amb.mock["requisicoes"] if r["caminho"] == "/auth/v1/signup"]
    verificar(pedidos and pedidos[0]["corpo"] == {"email": "nova@exemplo.com", "password": "senha123456"},
              "corpo do cadastro")
    verificar("nova@exemplo.com" in amb.mock["usuarios"], "usuário deveria existir no servidor simulado")


@caso("criar_conta_aguardando_confirmacao")
def _(amb):
    popup = _abrir_login(amb)
    popup.click("#aba-criar")
    popup.fill("#login-email", "confirmar@exemplo.com")
    popup.fill("#login-senha", "senha123456")
    popup.click("#btn-login")
    esperar_texto(popup, "#login-mensagem", "Conta criada! Enviamos um link de confirmação para confirmar@exemplo.com.")
    verificar("erro" not in _classe(popup, "#login-mensagem"), "mensagem não deveria ser de erro")
    _esperar_botao_livre(popup, "Entrar")
    verificar(popup.get_attribute("#aba-entrar", "aria-pressed") == "true", "deve voltar para a aba Entrar")
    verificar(popup.input_value("#login-email") == "confirmar@exemplo.com", "e-mail preenchido para entrar")
    verificar(popup.input_value("#login-senha") == "", "senha deve ser limpa")
    verificar("integraAuthSession" not in amb.local(popup), "não deve salvar sessão sem confirmação")
    verificar(popup.is_visible("#tela-login") and not popup.is_visible("#tela-app"))

    # Entrar antes de confirmar mostra a orientação específica.
    popup.fill("#login-senha", "senha123456")
    popup.click("#btn-login")
    esperar_texto(popup, "#login-mensagem", "Confirme seu e-mail antes de entrar. Procure a mensagem na sua caixa de entrada.")
    verificar("erro" in _classe(popup, "#login-mensagem"))
    verificar("integraAuthSession" not in amb.local(popup))
    _esperar_botao_livre(popup, "Entrar")


@caso("criar_conta_validacao_senha")
def _(amb):
    popup = _abrir_login(amb)
    popup.click("#aba-criar")
    popup.fill("#login-email", "curta@exemplo.com")
    popup.fill("#login-senha", "123")
    popup.click("#btn-login")
    esperar_texto(popup, "#login-mensagem", "A senha precisa ter pelo menos 6 caracteres.")
    verificar("erro" in _classe(popup, "#login-mensagem"))
    verificar(amb.mock["contador"]["signup"] == 0, "senha curta não deveria ser enviada ao servidor")
    verificar(popup.evaluate("() => document.activeElement && document.activeElement.id") == "login-senha",
              "foco deveria ir para a senha")
    verificar(popup.is_visible("#tela-login"))


@caso("criar_conta_email_existente")
def _(amb):
    popup = _abrir_login(amb)
    popup.click("#aba-criar")
    popup.fill("#login-email", EMAIL)
    popup.fill("#login-senha", SENHA)
    popup.click("#btn-login")
    esperar_texto(popup, "#login-mensagem", "Este e-mail já está cadastrado. Tente entrar.")
    verificar("erro" in _classe(popup, "#login-mensagem"))
    _esperar_botao_livre(popup, "Criar conta")
    verificar(amb.mock["contador"]["signup"] == 1)
    verificar("integraAuthSession" not in amb.local(popup), "não deveria entrar em conta existente")
    verificar(popup.is_visible("#tela-login") and not popup.is_visible("#tela-app"))


@caso("criar_conta_email_existente_confirmacao_ativa")
def _(amb):
    popup = _abrir_login(amb)
    popup.click("#aba-criar")
    amb.mock["signup_obfuscado"] = True
    popup.fill("#login-email", EMAIL)
    popup.fill("#login-senha", "outraSenha123")
    popup.click("#btn-login")
    esperar_texto(popup, "#login-mensagem", "Este e-mail já está cadastrado. Tente entrar.")
    verificar("erro" in _classe(popup, "#login-mensagem"))
    _esperar_botao_livre(popup, "Criar conta")
    verificar("Conta criada" not in popup.inner_text("#login-mensagem"), "não deveria dizer que a conta foi criada")
    verificar(amb.mock["contador"]["signup"] == 1)
    verificar("integraAuthSession" not in amb.local(popup), "não deveria entrar em conta existente")
    verificar(amb.mock["usuarios"][EMAIL]["password"] == SENHA, "a senha da conta existente não deveria mudar")
    verificar(popup.is_visible("#tela-login") and not popup.is_visible("#tela-app"))


@caso("criar_conta_email_desativado")
def _(amb):
    popup = _abrir_login(amb)
    popup.click("#aba-criar")
    email = "confirmar.desativado@exemplo.com"
    amb.mock["signup_erro"] = (400, "email_provider_disabled", "Email logins are disabled")
    popup.fill("#login-email", email)
    popup.fill("#login-senha", "senha123456")
    popup.click("#btn-login")
    esperar_texto(
        popup,
        "#login-mensagem",
        "A criação de contas por e-mail está desativada no momento.",
    )
    verificar("erro" in _classe(popup, "#login-mensagem"))
    _esperar_botao_livre(popup, "Criar conta")
    verificar(email not in amb.mock["usuarios"], "conta não deveria ter sido criada")
    verificar(popup.is_visible("#tela-login") and not popup.is_visible("#tela-app"))


@caso("criar_conta_limite_de_emails_e_tentar_de_novo")
def _(amb):
    popup = _abrir_login(amb)
    popup.click("#aba-criar")
    email = "confirmar.limite@exemplo.com"
    amb.mock["signup_erro"] = (429, "over_email_send_rate_limit", "email rate limit exceeded")
    popup.fill("#login-email", email)
    popup.fill("#login-senha", "senha123456")
    popup.click("#btn-login")
    esperar_texto(
        popup,
        "#login-mensagem",
        "Muitos e-mails foram enviados em pouco tempo. Aguarde um pouco (pode levar até uma hora) e tente novamente.",
    )
    verificar("erro" in _classe(popup, "#login-mensagem"), "mensagem deveria ser de erro")
    _esperar_botao_livre(popup, "Criar conta")
    texto = popup.inner_text("#login-mensagem").lower()
    for termo in ("429", "rate limit", "over_email", "supabase"):
        verificar(termo not in texto, f"mensagem não deveria mostrar detalhe técnico {termo!r}: {texto!r}")
    verificar("integraAuthSession" not in amb.local(popup), "não deveria salvar sessão quando o e-mail falha")
    verificar(popup.is_visible("#tela-login") and not popup.is_visible("#tela-app"))
    verificar(popup.input_value("#login-email") == email, "e-mail deveria continuar preenchido")
    verificar(amb.mock["contador"]["signup"] == 1)

    # Depois que o limite passa, tentar de novo com o mesmo e-mail funciona.
    amb.mock["signup_erro"] = None
    popup.click("#btn-login")
    esperar_texto(popup, "#login-mensagem", f"Conta criada! Enviamos um link de confirmação para {email}.")
    verificar("erro" not in _classe(popup, "#login-mensagem"), "a nova tentativa deveria dar certo")
    _esperar_botao_livre(popup, "Entrar")
    verificar(popup.input_value("#login-email") == email, "e-mail preenchido para entrar")
    verificar(amb.mock["contador"]["signup"] == 2)
    verificar(email in amb.mock["usuarios"], "conta deveria existir depois da nova tentativa")


@caso("criar_conta_email_nao_autorizado")
def _(amb):
    popup = _abrir_login(amb)
    popup.click("#aba-criar")
    email = "confirmar.naoautorizado@exemplo.com"
    amb.mock["signup_erro"] = (400, "email_address_not_authorized", "Email address not authorized")
    popup.fill("#login-email", email)
    popup.fill("#login-senha", "senha123456")
    popup.click("#btn-login")
    esperar_texto(
        popup,
        "#login-mensagem",
        "Não foi possível enviar o e-mail para este endereço. Fale com quem cuida da Integra.",
    )
    verificar("erro" in _classe(popup, "#login-mensagem"))
    _esperar_botao_livre(popup, "Criar conta")
    texto = popup.inner_text("#login-mensagem").lower()
    for termo in ("400", "not authorized", "email_address", "supabase"):
        verificar(termo not in texto, f"mensagem não deveria mostrar detalhe técnico {termo!r}: {texto!r}")
    verificar("integraAuthSession" not in amb.local(popup), "não deveria salvar sessão")
    verificar(email not in amb.mock["usuarios"], "conta não deveria ter sido criada")
    verificar(popup.is_visible("#tela-login") and not popup.is_visible("#tela-app"))


@caso("criar_conta_erro_inesperado_do_servidor")
def _(amb):
    popup = _abrir_login(amb)
    popup.click("#aba-criar")
    email = "confirmar.servidor@exemplo.com"
    amb.mock["signup_erro"] = (500, "unexpected_failure", "Database error saving new user")
    popup.fill("#login-email", email)
    popup.fill("#login-senha", "senha123456")
    popup.click("#btn-login")
    esperar_texto(
        popup,
        "#login-mensagem",
        "O servidor de login teve um problema inesperado. Tente novamente em alguns minutos.",
    )
    verificar("erro" in _classe(popup, "#login-mensagem"))
    _esperar_botao_livre(popup, "Criar conta")
    texto = popup.inner_text("#login-mensagem").lower()
    for termo in ("500", "unexpected", "database error", "supabase"):
        verificar(termo not in texto, f"mensagem não deveria mostrar detalhe técnico {termo!r}: {texto!r}")
    verificar("integraAuthSession" not in amb.local(popup), "não deveria salvar sessão")
    verificar(email not in amb.mock["usuarios"], "conta não deveria ter sido criada")
    verificar(popup.is_visible("#tela-login") and not popup.is_visible("#tela-app"))


# ---------------------------------------------------------------------------
# Recuperar senha
# ---------------------------------------------------------------------------


@caso("recuperar_senha_fluxo")
def _(amb):
    popup = _abrir_login(amb)
    popup.fill("#login-email", EMAIL)
    popup.click("#login-esqueci")
    verificar(not popup.is_visible("#campo-senha"), "campo de senha deve sumir na recuperação")
    verificar(popup.inner_text("#btn-login").strip() == "Enviar link de recuperação")
    verificar(not popup.is_visible("#login-abas"), "abas de entrar/criar somem na recuperação")
    verificar(not popup.is_visible("#login-esqueci"))
    verificar(popup.is_visible("#login-voltar"))
    verificar(popup.input_value("#login-email") == EMAIL, "e-mail digitado é aproveitado")
    amb.screenshot(popup, "popup-recuperar", full_page=False)

    # Voltar preserva o e-mail digitado.
    popup.click("#login-voltar")
    verificar(popup.is_visible("#campo-senha") and popup.is_visible("#login-abas"))
    verificar(popup.inner_text("#btn-login").strip() == "Entrar")
    verificar(popup.input_value("#login-email") == EMAIL, "e-mail preservado ao voltar")

    # Esqueci de novo e envio.
    popup.click("#login-esqueci")
    popup.click("#btn-login")
    esperar_texto(
        popup,
        "#login-mensagem",
        "Se este e-mail estiver cadastrado, enviaremos um link para criar uma nova senha. Confira sua caixa de entrada e o spam.",
    )
    verificar("erro" not in _classe(popup, "#login-mensagem"))
    _esperar_botao_livre(popup, "Entrar")
    verificar(popup.is_visible("#campo-senha"), "deve voltar ao formulário de entrar")
    verificar(popup.get_attribute("#aba-entrar", "aria-pressed") == "true")
    verificar(popup.input_value("#login-email") == EMAIL)

    pedidos = [r for r in amb.mock["requisicoes"] if r["caminho"] == "/auth/v1/recover"]
    verificar(len(pedidos) == 1, f"esperado 1 pedido de recuperação, veio {len(pedidos)}")
    verificar(pedidos[0]["corpo"] == {"email": EMAIL, "redirect_to": "http://127.0.0.1:8787/recovery.html"},
              f"corpo da recuperação: {pedidos[0]['corpo']}")
    verificar(amb.mock["contador"]["recover"] == 1)
    verificar("integraAuthSession" not in amb.local(popup), "recuperação não cria sessão")


@caso("recuperar_senha_validacao")
def _(amb):
    popup = _abrir_login(amb)
    popup.click("#login-esqueci")
    popup.click("#btn-login")
    esperar_texto(popup, "#login-mensagem", "Digite seu e-mail.")
    popup.fill("#login-email", "invalido")
    popup.click("#btn-login")
    esperar_texto(popup, "#login-mensagem", "Digite um e-mail válido. Exemplo: maria@email.com")
    verificar(amb.mock["contador"]["recover"] == 0, "não deveria chamar o servidor com e-mail inválido")
    _esperar_botao_livre(popup, "Enviar link de recuperação")
    # E-mail inexistente recebe a mesma mensagem genérica (não revela cadastro).
    popup.fill("#login-email", "ninguem@exemplo.com")
    popup.click("#btn-login")
    esperar_texto(popup, "#login-mensagem", "Se este e-mail estiver cadastrado, enviaremos um link")
    verificar("erro" not in _classe(popup, "#login-mensagem"))
    _esperar_botao_livre(popup, "Entrar")
    pedidos = [r for r in amb.mock["requisicoes"] if r["caminho"] == "/auth/v1/recover"]
    verificar(len(pedidos) == 1 and pedidos[0]["corpo"].get("email") == "ninguem@exemplo.com")


# ---------------------------------------------------------------------------
# Sessão: renovação, expiração, falha de rede
# ---------------------------------------------------------------------------


def _gravar_sessao(popup, sessao):
    popup.evaluate(
        "(s) => new Promise((r) => chrome.storage.local.set({ integraAuthSession: s }, r))",
        sessao,
    )


def _sessao_de(amb, popup):
    dados = amb.local(popup) or {}
    return dados.get("integraAuthSession")


@caso("sessao_renovada_ao_abrir")
def _(amb):
    popup = _abrir_login(amb)
    amb.login(popup)
    sessao = _sessao_de(amb, popup)
    access_antigo = sessao["access_token"]
    refresh_antigo = sessao["refresh_token"]

    sessao["expires_at"] = int(time.time()) - 60
    _gravar_sessao(popup, sessao)
    popup.reload(wait_until="load")
    popup.wait_for_selector("#tela-app:not([hidden])", timeout=8000)
    verificar(amb.texto("#usuario-email") == EMAIL)

    nova = _sessao_de(amb, popup)
    verificar(nova is not None, "sessão renovada deveria estar salva")
    verificar(nova["access_token"] != access_antigo, "access_token deveria ter sido renovado")
    verificar(nova["refresh_token"] != refresh_antigo, "refresh_token deveria ter rodado (rotação)")
    verificar(nova["expires_at"] > time.time(), "a nova sessão deveria estar válida")
    verificar((nova.get("user") or {}).get("email") == EMAIL)
    verificar(amb.mock["contador"]["refresh"] == 1, "deveria ter chamado grant_type=refresh_token uma vez")

    pedidos = [
        r for r in amb.mock["requisicoes"]
        if r["caminho"] == "/auth/v1/token" and r["consulta"].get("grant_type") == ["refresh_token"]
    ]
    verificar(len(pedidos) == 1 and pedidos[0]["corpo"] == {"refresh_token": refresh_antigo},
              "corpo da renovação deveria levar o refresh_token antigo")
    verificar(popup.is_visible("#tela-app"))


@caso("sessao_expirada_sem_refresh")
def _(amb):
    popup = _abrir_login(amb)
    amb.login(popup)
    sessao = _sessao_de(amb, popup)
    sessao["expires_at"] = int(time.time()) - 60
    sessao["refresh_token"] = ""
    _gravar_sessao(popup, sessao)

    popup.reload(wait_until="load")
    popup.wait_for_selector("#tela-login:not([hidden])", timeout=8000)
    esperar_texto(popup, "#login-mensagem", "Sua sessão expirou. Entre novamente.")
    verificar("erro" in _classe(popup, "#login-mensagem"))
    verificar(popup.is_visible("#form-login"), "formulário de login deveria aparecer")
    verificar(_sessao_de(amb, popup) is None, "sessão expirada sem refresh deve ser apagada")
    verificar(amb.mock["contador"]["refresh"] == 0, "não dá para renovar sem refresh_token")
    _esperar_botao_livre(popup, "Entrar")


@caso("refresh_invalido_encerra_sessao")
def _(amb):
    popup = _abrir_login(amb)
    amb.login(popup)
    sessao = _sessao_de(amb, popup)
    sessao["expires_at"] = int(time.time()) - 60
    sessao["refresh_token"] = "refresh-invalido-que-nao-existe"
    _gravar_sessao(popup, sessao)

    popup.reload(wait_until="load")
    popup.wait_for_selector("#tela-login:not([hidden])", timeout=8000)
    esperar_texto(popup, "#login-mensagem", "Sua sessão expirou. Entre novamente.")
    verificar(amb.mock["contador"]["refresh"] == 1, "deveria ter tentado renovar uma vez")
    verificar(_sessao_de(amb, popup) is None, "refresh recusado deve limpar a sessão local")
    verificar(popup.is_visible("#form-login"))
    _esperar_botao_livre(popup, "Entrar")


@caso("refresh_sem_rede_mantem_sessao")
def _(amb):
    popup = _abrir_login(amb)
    amb.login(popup)
    sessao = _sessao_de(amb, popup)
    sessao["expires_at"] = int(time.time()) - 60
    _gravar_sessao(popup, sessao)

    # Simula falta de internet apenas para o servidor de login no próximo carregamento.
    popup.add_init_script(
        """
        (() => {
          const original = globalThis.fetch ? globalThis.fetch.bind(globalThis) : null;
          globalThis.fetch = function (entrada, opcoes) {
            const url = typeof entrada === "string" ? entrada : (entrada && entrada.url) || "";
            if (url.indexOf("127.0.0.1:8787") !== -1) return Promise.reject(new TypeError("Failed to fetch"));
            return original ? original(entrada, opcoes) : Promise.reject(new TypeError("sem fetch"));
          };
        })();
        """
    )
    popup.reload(wait_until="load")
    popup.wait_for_selector("#tela-app:not([hidden])", timeout=8000)
    depois = _sessao_de(amb, popup)
    verificar(depois is not None and depois["access_token"] == sessao["access_token"],
              "sem internet, a sessão local deve ser mantida")
    verificar(amb.mock["contador"]["refresh"] == 0, "o pedido de renovação nem deveria ter saído")
    verificar(amb.texto("#usuario-email") == EMAIL)
    aguardar(lambda: not popup.is_disabled("#btn-leitor"), 6, "página responder mesmo offline")
    verificar(popup.is_visible("#tela-app"))


# ---------------------------------------------------------------------------
# Sair e sessão alterada em outro lugar
# ---------------------------------------------------------------------------


@caso("logout_limpa_sessao_e_pagina")
def _(amb):
    popup = _abrir_login(amb)
    amb.login(popup)

    popup.click("#contraste")
    aguardar(lambda: amb.js("() => document.documentElement.classList.contains('integra-contraste')"), 6,
             "contraste aplicado na página")
    popup.click("#cursor-amarelo")
    aguardar(lambda: amb.js("() => document.documentElement.classList.contains('integra-cursor-amarelo')"), 6,
             "cursor aplicado na página")
    verificar(amb.mock["contador"]["logout"] == 0)

    popup.click("#sair")
    popup.wait_for_selector("#tela-login:not([hidden])", timeout=8000)
    esperar_texto(popup, "#login-mensagem", "Você saiu da sua conta.")
    verificar("erro" not in _classe(popup, "#login-mensagem"))
    verificar(_sessao_de(amb, popup) is None, "a sessão local deve ser apagada no logout")
    verificar(popup.input_value("#login-email") == "" and popup.input_value("#login-senha") == "",
              "campos de login limpos")
    verificar(not popup.is_visible("#tela-app"))

    # Recursos desligados na página imediatamente.
    aguardar(lambda: not amb.js("() => document.documentElement.classList.contains('integra-contraste')"), 6,
             "contraste removido da página")
    verificar(not amb.js("() => document.documentElement.classList.contains('integra-cursor-amarelo')"),
              "cursor removido da página")
    verificar(amb.js("() => (document.documentElement.style.zoom || '') === ''"), "zoom removido da página")

    # O aviso ao servidor sai em segundo plano, sem travar a saída.
    aguardar(lambda: amb.mock["contador"]["logout"] >= 1, 6, "aviso de logout chegar ao servidor")
    verificar(not amb.mock["sessoes"], "sessões do usuário deveriam ser revogadas no servidor simulado")

    # Preferências não são apagadas pelo logout.
    sync = amb.sync(popup)
    verificar(sync.get("contraste") is True, "preferência de contraste preservada no logout")
    verificar(sync.get("cursorEstilo") == "amarelo", "preferência de cursor preservada no logout")

    # Reabrir continua pedindo login.
    popup.reload(wait_until="load")
    popup.wait_for_selector("#tela-login:not([hidden])", timeout=8000)
    verificar(not popup.is_visible("#tela-app"), "sem sessão, o aplicativo não aparece")


@caso("sessao_removida_em_outra_janela")
def _(amb):
    popup = _abrir_login(amb)
    amb.login(popup)
    popup.click("#contraste")
    popup.click("#cursor-branco")
    aguardar(
        lambda: amb.js(
            "() => document.documentElement.classList.contains('integra-contraste') && "
            "document.documentElement.classList.contains('integra-cursor-branco')"
        ),
        6,
        "contraste e cursor aplicados",
    )

    # Remove a sessão como se o usuário tivesse saído em outra janela.
    amb.sw_eval("async () => { await chrome.storage.local.remove('integraAuthSession'); }")
    popup.wait_for_selector("#tela-login:not([hidden])", timeout=6000)
    esperar_texto(popup, "#login-mensagem", "Sua sessão terminou. Entre novamente.")
    aguardar(
        lambda: amb.js(
            "() => !document.documentElement.classList.contains('integra-contraste') && "
            "!document.documentElement.classList.contains('integra-cursor-branco')"
        ),
        6,
        "página bloquear recursos quando a sessão some",
    )
    verificar(not popup.is_visible("#tela-app"))


# ---------------------------------------------------------------------------
# Excluir conta
# ---------------------------------------------------------------------------


@caso("excluir_conta_confirmacao_e_cancelar")
def _(amb):
    popup = _abrir_login(amb)
    amb.login(popup)

    verificar(popup.is_visible("#excluir-conta"), "botão Excluir conta deveria estar visível")
    verificar(not popup.is_visible("#confirmar-exclusao"), "confirmação deve começar oculta")

    popup.click("#excluir-conta")
    popup.wait_for_selector("#confirmar-exclusao:not([hidden])", timeout=4000)
    verificar(popup.is_disabled("#confirmar-exclusao-btn"), "confirmar exclusão deve começar desabilitado")

    popup.fill("#exclusao-palavra", "apagar")
    verificar(popup.is_disabled("#confirmar-exclusao-btn"), "palavra errada não deve habilitar exclusão")

    popup.fill("#exclusao-palavra", "excluir")
    verificar(not popup.is_disabled("#confirmar-exclusao-btn"), "digitar excluir (minúsculo/maiúsculo) habilita botão")

    popup.click("#cancelar-exclusao")
    verificar(not popup.is_visible("#confirmar-exclusao"), "cancelar deve fechar a confirmação")
    verificar(amb.mock["contador"]["delete"] == 0, "nenhuma exclusão deve ser enviada ao cancelar")
    verificar(EMAIL in amb.mock["usuarios"], "usuário deve continuar existindo")
    verificar(popup.is_visible("#tela-app"), "deve permanecer no aplicativo")


@caso("excluir_conta_sucesso")
def _(amb):
    popup = _abrir_login(amb)
    amb.login(popup)
    popup.click("#contraste")
    aguardar(lambda: amb.js("() => document.documentElement.classList.contains('integra-contraste')"), 6,
             "contraste aplicado antes da exclusão")

    popup.click("#excluir-conta")
    popup.wait_for_selector("#confirmar-exclusao:not([hidden])", timeout=4000)
    popup.fill("#exclusao-palavra", "EXCLUIR")
    amb.screenshot(popup, "popup-excluir-conta", full_page=False)
    popup.click("#confirmar-exclusao-btn")

    popup.wait_for_selector("#tela-login:not([hidden])", timeout=8000)
    esperar_texto(popup, "#login-mensagem", "Sua conta foi excluída. Você pode criar outra conta quando quiser.")
    verificar("erro" not in _classe(popup, "#login-mensagem"))
    verificar(_sessao_de(amb, popup) is None, "sessão local deve ser apagada após excluir conta")
    verificar(amb.mock["contador"]["delete"] == 1, "deveria ter chamado delete_own_account uma vez")
    verificar(EMAIL not in amb.mock["usuarios"], "usuário deve ter sido removido do servidor simulado")

    aguardar(lambda: not amb.js("() => document.documentElement.classList.contains('integra-contraste')"), 6,
             "recursos desligados na página após excluir conta")

    # Tentar entrar de novo com a conta excluída falha.
    popup.fill("#login-email", EMAIL)
    popup.fill("#login-senha", SENHA)
    popup.click("#btn-login")
    esperar_texto(popup, "#login-mensagem", "E-mail ou senha incorretos. Confira e tente novamente.")
    verificar("erro" in _classe(popup, "#login-mensagem"))
    verificar(not popup.is_visible("#tela-app"))


@caso("excluir_e_criar_conta_com_o_mesmo_email")
def _(amb):
    popup = _abrir_login(amb)
    amb.login(popup)
    popup.click("#excluir-conta")
    popup.wait_for_selector("#confirmar-exclusao:not([hidden])", timeout=4000)
    popup.fill("#exclusao-palavra", "excluir")
    popup.click("#confirmar-exclusao-btn")
    popup.wait_for_selector("#tela-login:not([hidden])", timeout=8000)
    esperar_texto(popup, "#login-mensagem", "Sua conta foi excluída. Você pode criar outra conta quando quiser.")
    verificar("erro" not in _classe(popup, "#login-mensagem"))
    verificar(EMAIL not in amb.mock["usuarios"], "a conta antiga deveria ter sido apagada")
    verificar(_sessao_de(amb, popup) is None, "a sessão antiga deveria ter sido limpa")
    _esperar_botao_livre(popup, "Entrar")

    # O mesmo e-mail pode ser usado de novo para criar outra conta.
    popup.click("#aba-criar")
    popup.fill("#login-email", EMAIL)
    popup.fill("#login-senha", "outraSenha123")
    popup.click("#btn-login")
    popup.wait_for_selector("#tela-app:not([hidden])", timeout=8000)
    verificar(amb.mock["contador"]["delete"] == 1 and amb.mock["contador"]["signup"] == 1,
              "deveria excluir a conta antiga e cadastrar a nova uma vez")
    verificar(EMAIL in amb.mock["usuarios"], "a conta recriada deveria existir no servidor")
    verificar(amb.mock["usuarios"][EMAIL]["password"] == "outraSenha123", "a conta recriada deveria usar a nova senha")
    verificar(amb.texto("#usuario-email") == EMAIL, "o e-mail da conta recriada deveria aparecer no popup")
    verificar(popup.is_visible("#tela-app"), "deveria entrar na conta recriada")


@caso("excluir_conta_indisponivel_no_servidor")
def _(amb):
    amb.mock["rpc_delete_ausente"] = True
    popup = _abrir_login(amb)
    amb.login(popup)

    popup.click("#excluir-conta")
    popup.wait_for_selector("#confirmar-exclusao:not([hidden])", timeout=4000)
    popup.fill("#exclusao-palavra", "EXCLUIR")
    popup.click("#confirmar-exclusao-btn")

    esperar_texto(
        popup,
        "#status-exclusao",
        "A exclusão de conta ainda não foi ativada neste servidor. Fale com quem cuida da Integra.",
    )
    verificar("erro" in _classe(popup, "#status-exclusao"))
    verificar(popup.is_visible("#tela-app"), "sessão deve permanecer aberta quando a função não existe")
    verificar(_sessao_de(amb, popup) is not None, "sessão local preservada")
