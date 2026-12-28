#!/usr/bin/env python3
"""Apoio aos testes da página de confirmação de e-mail.

- Servidor estático local servindo apenas `supabase/` e `gerenciador/`.
- Supabase Auth simulado em memória, conectado ao Playwright por
  `context.route`: os pedidos para o domínio real do Supabase são
  interceptados e respondidos com as mesmas formas de resposta do GoTrue
  (inclusive CORS), sem depender de internet.
"""
from __future__ import annotations

import asyncio
import http.server
import inspect
import json
import re
import secrets
import tempfile
import threading
import time
import uuid
from collections import deque
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

RAIZ = Path(__file__).resolve().parent.parent
PAGINA = "/supabase/confirmacao.html"
BOAS_VINDAS = "/gerenciador/boas-vindas.html"
SUPABASE_ORIGEM = "https://nelyowcijjiiequezkdx.supabase.co"
CHAVE_PUBLICA = "sb_publishable_f9buShKaCzQQvnQesGjJ5g_RuzmJ0N0"
PAGINA_PROD = "https://elensouzaeas-lgtm.github.io/projeto_extencionista/supabase/confirmacao.html"
PAGINA_RECUPERACAO = "/supabase/recovery.html"
PAGINA_RECUPERACAO_PROD = "https://elensouzaeas-lgtm.github.io/projeto_extencionista/supabase/recovery.html"
TOKEN = "tok_Confirmacao_Teste_0123456789abcdef"
TOKEN_RECUPERACAO = "tok_Recuperacao_Teste_0123456789abcdef"
ACCESS_RECUPERACAO = "access-Recuperacao-Teste-0123456789abcdef"
SENHA_NOVA = "NovaSenha123"

AGORA = lambda: time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())  # noqa: E731


# ---------------------------------------------------------------------------
# Servidor estático
# ---------------------------------------------------------------------------

class _HandlerSite(http.server.SimpleHTTPRequestHandler):
    def log_message(self, formato, *args):  # noqa: A003
        return

    def guess_type(self, path):  # noqa: A003
        tipo = super().guess_type(path)
        if tipo.startswith("text/"):
            tipo += "; charset=utf-8"
        return tipo

    def _permitido(self) -> bool:
        caminho = unquote(urlsplit(self.path).path)
        if ".." in caminho or "\\" in caminho:
            return False
        return caminho.startswith("/supabase/") or caminho.startswith("/gerenciador/")

    def do_GET(self):  # noqa: N802
        if not self._permitido():
            self.send_error(404)
            return
        super().do_GET()

    def do_HEAD(self):  # noqa: N802
        if not self._permitido():
            self.send_error(404)
            return
        super().do_HEAD()


class ServidorSite(http.server.ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True


def iniciar_site() -> tuple[ServidorSite, str]:
    servidor = ServidorSite(("127.0.0.1", 0), _HandlerSite)
    thread = threading.Thread(target=servidor.serve_forever, name="site-confirmacao", daemon=True)
    thread.start()
    return servidor, f"http://127.0.0.1:{servidor.server_address[1]}"


# ---------------------------------------------------------------------------
# Supabase Auth simulado
# ---------------------------------------------------------------------------

class MockSupabase:
    """Respostas do Supabase Auth para a página de confirmação."""

    def __init__(self):
        self.usuarios: dict[str, dict] = {}
        self.sessoes: dict[str, str] = {}  # access_token -> email
        self.tokens: dict[str, list] = {}  # token_hash -> [email, usado, tipo]
        self.senhas: dict[str, str] = {}  # email -> senha atual
        self.requisicoes: list[dict] = []
        self.overrides = {
            "verify": deque(), "user": deque(), "resend": deque(), "logout": deque(),
            "update_user": deque(), "recover": deque(),
        }
        self.segurar_verify = False
        self.verify_iniciado = asyncio.Event()
        self.liberar_verify = asyncio.Event()

    # -- dados ---------------------------------------------------------------
    def usuario(self, email: str, confirmado: bool = False) -> dict:
        email = email.strip().lower()
        atual = self.usuarios.get(email)
        if atual is None:
            atual = {"id": str(uuid.uuid5(uuid.NAMESPACE_URL, "integra-confirmacao:" + email)),
                     "email": email, "confirmado": bool(confirmado)}
            self.usuarios[email] = atual
        elif confirmado:
            atual["confirmado"] = True
        return atual

    def confirmar(self, email: str) -> None:
        self.usuario(email, confirmado=True)

    def adicionar_token(self, token: str, email: str, usado: bool = False, tipo: str = "email") -> None:
        if tipo != "recovery":
            self.usuario(email, confirmado=usado)
        else:
            self.usuario(email, confirmado=True)
        self.tokens[token] = [email.strip().lower(), bool(usado), tipo]

    def adicionar_sessao(self, access: str, email: str, confirmado: bool = True) -> None:
        self.usuario(email, confirmado=confirmado)
        self.sessoes[access] = email.strip().lower()

    def definir_senha(self, email: str, senha: str) -> None:
        self.usuario(email)
        self.senhas[email.strip().lower()] = senha

    def senha_atual(self, email: str) -> str | None:
        return self.senhas.get(email.strip().lower())

    def publico(self, email: str, confirmado: bool | None = None) -> dict:
        u = self.usuarios[email]
        esta = u["confirmado"] if confirmado is None else confirmado
        agora = AGORA()
        return {
            "id": u["id"], "aud": "authenticated", "role": "authenticated", "email": u["email"],
            "email_confirmed_at": agora if esta else None,
            "confirmed_at": agora if esta else None,
            "last_sign_in_at": agora,
            "app_metadata": {"provider": "email", "providers": ["email"]},
            "user_metadata": {}, "created_at": agora, "updated_at": agora,
        }

    def chamadas(self, caminho: str | None = None) -> list[dict]:
        """Requisições da API (sem contar os OPTIONS de CORS)."""
        return [r for r in self.requisicoes
                if r["metodo"] != "OPTIONS" and (caminho is None or r["caminho"] == caminho)]

    # -- infraestrutura ------------------------------------------------------
    @staticmethod
    def _cors(request) -> dict:
        origem = request.headers.get("origin")
        cab = {"access-control-allow-origin": origem or "*"}
        if origem:
            cab["vary"] = "Origin"
        return cab

    async def _responder(self, route, request, status: int, corpo=None) -> None:
        cab = self._cors(request)
        if status == 204 or corpo is None:
            await route.fulfill(status=status, headers=cab)
            return
        cab["content-type"] = "application/json; charset=utf-8"
        cab["cache-control"] = "no-store"
        await route.fulfill(status=status, headers=cab, body=json.dumps(corpo, ensure_ascii=False))

    async def _override(self, route, request, nome: str, corpo) -> bool:
        fila = self.overrides[nome]
        if not fila:
            return False
        item = fila.popleft()
        if callable(item):
            item = item(request, corpo)
            if asyncio.iscoroutine(item):
                item = await item
        if item == "abort":
            await route.abort("failed")
            return True
        status, resposta = item
        await self._responder(route, request, status, resposta)
        return True

    async def _exigir_chave(self, route, request) -> bool:
        if (request.headers.get("apikey") or "") != CHAVE_PUBLICA:
            await self._responder(route, request, 401, {
                "code": 401, "error_code": "invalid_api_key", "msg": "Invalid API key"})
            return False
        return True

    @staticmethod
    def _bearer(request) -> str:
        autorizacao = request.headers.get("authorization") or ""
        if autorizacao.lower().startswith("bearer "):
            return autorizacao[7:].strip()
        return ""

    async def tratar(self, route) -> None:
        request = route.request
        partes = urlsplit(request.url)
        caminho = partes.path.rstrip("/") or "/"
        if request.method == "OPTIONS":
            cab = self._cors(request)
            cab.update({
                "access-control-allow-methods": "GET, POST, PUT, PATCH, DELETE, OPTIONS",
                "access-control-allow-headers": "apikey, authorization, content-type, accept, x-client-info, x-supabase-api-version",
                "access-control-max-age": "600",
            })
            await route.fulfill(status=204, headers=cab)
            return

        corpo = None
        if request.post_data:
            try:
                corpo = json.loads(request.post_data)
            except ValueError:
                corpo = None
        self.requisicoes.append({
            "metodo": request.method, "caminho": caminho, "url": request.url,
            "consulta": parse_qs(partes.query), "corpo": corpo,
            "apikey": request.headers.get("apikey"),
            "authorization": request.headers.get("authorization") or "",
            "origem": request.headers.get("origin") or "",
            "quando": time.time(),
        })

        if caminho == "/auth/v1/verify" and request.method == "POST":
            await self._verify(route, request, corpo)
        elif caminho == "/auth/v1/user" and request.method == "GET":
            await self._user(route, request)
        elif caminho == "/auth/v1/user" and request.method == "PUT":
            await self._atualizar_usuario(route, request, corpo)
        elif caminho == "/auth/v1/logout" and request.method == "POST":
            await self._logout(route, request)
        elif caminho == "/auth/v1/resend" and request.method == "POST":
            await self._resend(route, request, corpo)
        elif caminho == "/auth/v1/recover" and request.method == "POST":
            await self._recover(route, request, corpo)
        else:
            await self._responder(route, request, 404, {"error": "not_found", "msg": "rota simulada inexistente"})

    # -- endpoints -----------------------------------------------------------
    async def _verify(self, route, request, corpo) -> None:
        if self.segurar_verify:
            self.verify_iniciado.set()
            await asyncio.wait_for(self.liberar_verify.wait(), timeout=30)
        if not await self._exigir_chave(route, request):
            return
        if await self._override(route, request, "verify", corpo):
            return
        corpo = corpo if isinstance(corpo, dict) else {}
        token = str(corpo.get("token_hash") or "")
        tipo = str(corpo.get("type") or "")
        item = self.tokens.get(token)
        tipo_do_token = item[2] if item and len(item) > 2 else "email"
        tipos_aceitos = ("recovery",) if tipo_do_token == "recovery" else ("email", "signup")
        if item is None or item[1] or tipo not in tipos_aceitos:
            await self._responder(route, request, 403, {
                "code": 403, "error_code": "otp_expired", "msg": "Email link is invalid or has expired"})
            return
        email = item[0]
        item[1] = True
        if tipo_do_token != "recovery":
            self.confirmar(email)
        access = "access-" + secrets.token_hex(8)
        self.sessoes[access] = email
        await self._responder(route, request, 200, {
            "access_token": access, "token_type": "bearer", "expires_in": 3600,
            "refresh_token": "refresh-" + secrets.token_hex(8),
            "user": self.publico(email),
        })

    async def _user(self, route, request) -> None:
        if not await self._exigir_chave(route, request):
            return
        if await self._override(route, request, "user", None):
            return
        email = self.sessoes.get(self._bearer(request))
        if not email or email not in self.usuarios:
            await self._responder(route, request, 403, {
                "code": 403, "error_code": "bad_jwt",
                "msg": "invalid JWT: unable to parse or verify signature, token is malformed"})
            return
        await self._responder(route, request, 200, self.publico(email))

    async def _atualizar_usuario(self, route, request, corpo) -> None:
        if not await self._exigir_chave(route, request):
            return
        if await self._override(route, request, "update_user", corpo):
            return
        token = self._bearer(request)
        email = self.sessoes.get(token)
        if not email or email not in self.usuarios:
            await self._responder(route, request, 401, {
                "code": 401, "error_code": "bad_jwt",
                "msg": "invalid JWT: unable to parse or verify signature, token is malformed"})
            return
        corpo = corpo if isinstance(corpo, dict) else {}
        nova = corpo.get("password")
        if not isinstance(nova, str) or len(nova) < 6:
            await self._responder(route, request, 422, {
                "code": 422, "error_code": "weak_password",
                "msg": "Password should be at least 6 characters."})
            return
        if self.senhas.get(email) == nova:
            await self._responder(route, request, 422, {
                "code": 422, "error_code": "same_password",
                "msg": "New password should be different from the old password."})
            return
        self.senhas[email] = nova
        await self._responder(route, request, 200, self.publico(email))

    async def _logout(self, route, request) -> None:
        if not await self._exigir_chave(route, request):
            return
        if await self._override(route, request, "logout", None):
            return
        self.sessoes.pop(self._bearer(request), None)
        await self._responder(route, request, 204, None)

    async def _recover(self, route, request, corpo) -> None:
        if not await self._exigir_chave(route, request):
            return
        if await self._override(route, request, "recover", corpo):
            return
        corpo = corpo if isinstance(corpo, dict) else {}
        email = str(corpo.get("email") or "").strip().lower()
        if "@" not in email or "." not in email.split("@")[-1]:
            await self._responder(route, request, 400, {
                "code": 400, "error_code": "validation_failed", "msg": "Invalid email address"})
            return
        await self._responder(route, request, 200, {})

    async def _resend(self, route, request, corpo) -> None:
        if not await self._exigir_chave(route, request):
            return
        if await self._override(route, request, "resend", corpo):
            return
        corpo = corpo if isinstance(corpo, dict) else {}
        email = str(corpo.get("email") or "").strip().lower()
        if corpo.get("type") != "signup" or "@" not in email or "." not in email.split("@")[-1]:
            await self._responder(route, request, 422, {
                "code": 422, "error_code": "validation_failed", "msg": "Invalid email address"})
            return
        await self._responder(route, request, 200, {})


# ---------------------------------------------------------------------------
# Utilidades assíncronas de teste
# ---------------------------------------------------------------------------

async def aguardar_ate(fn, timeout: float = 8.0, descricao: str = "condição", intervalo: float = 0.05):
    limite = time.monotonic() + timeout
    ultimo_erro = None
    while time.monotonic() < limite:
        try:
            valor = fn()
            if inspect.isawaitable(valor):
                valor = await valor
            if valor:
                return valor
        except Exception as exc:  # noqa: BLE001
            ultimo_erro = exc
        await asyncio.sleep(intervalo)
    extra = f" (último erro: {ultimo_erro})" if ultimo_erro else ""
    raise AssertionError(f"Tempo esgotado aguardando: {descricao}{extra}")


def url_limpa(url: str) -> bool:
    return "?" not in url and "#" not in url


def tokens_na_url(url: str, termos=("token_hash", "access_token", "refresh_token", "error")) -> bool:
    return any(t in url for t in termos)


def pasta_padrao_artefatos() -> Path:
    return Path(tempfile.gettempdir()) / "integra-confirmacao-artefatos"


def normalizar_quebras(texto: str) -> str:
    return re.sub(r"\s+", " ", texto or "").strip()
