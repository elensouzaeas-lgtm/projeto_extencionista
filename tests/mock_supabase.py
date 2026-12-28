#!/usr/bin/env python3
"""Servidor Supabase Auth simulado, para testes locais do Integra.

Não é usado em produção: existe apenas para testar o login, cadastro,
recuperação de senha, renovação de sessão e saída sem depender de internet.

Uso manual:
    python tests/mock_supabase.py --port 8787
    # depois gere a extensão de teste com:
    #   INTEGRA_SUPABASE_URL=http://127.0.0.1:8787
    #   INTEGRA_SUPABASE_ANON_KEY=test-anon-key-0123456789abcdefghijklmnop
    #   python scripts/build.py --out dist-teste

Uso nos testes automatizados (mesmo processo):
    from mock_supabase import iniciar_servidor, criar_estado
    estado = criar_estado()
    servidor, url = iniciar_servidor(8787, estado)

Implementa apenas o subconjunto da API REST do Supabase Auth (GoTrue) usado
pela extensão, com as mesmas formas de resposta e códigos de erro principais.
"""
from __future__ import annotations

import argparse
import json
import secrets
import sys
import threading
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

USUARIO_TESTE_PADRAO = ("maria@exemplo.com", "senha123")

CABECALHOS_CORS = {
    "Access-Control-Allow-Origin": "*",
    "Access-Control-Allow-Methods": "GET, POST, PUT, PATCH, DELETE, OPTIONS",
    "Access-Control-Allow-Headers": "apikey, authorization, content-type, accept, x-client-info, x-supabase-api-version, prefer",
    "Access-Control-Max-Age": "600",
}


def criar_estado(semear: bool = True) -> dict:
    estado = {
        "usuarios": {},  # email (minúsculo) -> {id, email, password, confirmado}
        "sessoes": {},  # access_token -> {email, refresh_token}
        "refresh_tokens": {},  # refresh_token -> email
        "requisicoes": [],
        "expires_in": 3600,
        "taxa_limite": False,
        "signup_erro": None,
        "signup_obfuscado": False,
        "rpc_delete_ausente": False,
        "contador": {"signup": 0, "login": 0, "refresh": 0, "logout": 0, "recover": 0, "user": 0, "delete": 0},
    }
    if semear:
        semear_usuario(estado, *USUARIO_TESTE_PADRAO)
    return estado


def semear_usuario(estado: dict, email: str, senha: str, confirmado: bool = True, nome: str | None = None) -> dict:
    chave = email.strip().lower()
    usuario = {
        "id": str(uuid.uuid5(uuid.NAMESPACE_URL, "integra-mock:" + chave)),
        "email": chave,
        "password": senha,
        "confirmado": bool(confirmado),
        "nome": nome,
    }
    estado["usuarios"][chave] = usuario
    return usuario


def usuario_publico(usuario: dict) -> dict:
    agora = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    return {
        "id": usuario["id"],
        "aud": "authenticated",
        "role": "authenticated",
        "email": usuario["email"],
        "email_confirmed_at": agora if usuario["confirmado"] else None,
        "confirmed_at": agora if usuario["confirmado"] else None,
        "last_sign_in_at": agora,
        "app_metadata": {"provider": "email", "providers": ["email"]},
        "user_metadata": ({"nome": usuario["nome"]} if usuario.get("nome") else {}),
        "created_at": agora,
        "updated_at": agora,
    }


def _emitir_sessao(estado: dict, usuario: dict) -> dict:
    access = "access-" + secrets.token_hex(12)
    refresh = "refresh-" + secrets.token_hex(12)
    estado["sessoes"][access] = {"email": usuario["email"], "refresh_token": refresh}
    estado["refresh_tokens"][refresh] = usuario["email"]
    agora = int(time.time())
    return {
        "access_token": access,
        "token_type": "bearer",
        "expires_in": estado["expires_in"],
        "expires_at": agora + estado["expires_in"],
        "refresh_token": refresh,
        "user": usuario_publico(usuario),
    }


def _erro(status: int, codigo: str, mensagem: str) -> tuple[int, dict]:
    return status, {"code": status, "error_code": codigo, "msg": mensagem}


class MockSupabaseHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version = "MockSupabaseAuth/1.0"

    # ------------------------------------------------------------------
    def log_message(self, formato, *args):  # noqa: A003
        if getattr(self.server, "verboso", False):
            sys.stderr.write("[mock-supabase] " + (formato % args) + "\n")

    @property
    def estado(self) -> dict:
        return self.server.estado

    # ------------------------------------------------------------------
    def _enviar(self, status: int, corpo: dict | list | None = None) -> None:
        dados = b"" if corpo is None else json.dumps(corpo).encode("utf-8")
        self.send_response(status)
        for nome, valor in CABECALHOS_CORS.items():
            self.send_header(nome, valor)
        if status != 204:
            self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(dados)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        if dados and self.command != "HEAD":
            self.wfile.write(dados)

    def _ler_corpo(self):
        try:
            tamanho = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            tamanho = 0
        if tamanho <= 0:
            return None
        bruto = self.rfile.read(tamanho)
        try:
            return json.loads(bruto.decode("utf-8"))
        except Exception:  # noqa: BLE001
            return None

    def _registrar(self, caminho: str, consulta: dict, corpo) -> None:
        auth = self.headers.get("Authorization") or ""
        self.estado["requisicoes"].append(
            {
                "metodo": self.command,
                "caminho": caminho,
                "consulta": consulta,
                "corpo": corpo,
                "apikey": self.headers.get("apikey"),
                "autorizacao": auth,
                "quando": time.time(),
            }
        )

    def _token_bearer(self) -> str:
        auth = self.headers.get("Authorization") or ""
        if auth.lower().startswith("bearer "):
            return auth[7:].strip()
        return ""

    def _exigir_apikey(self) -> bool:
        if not (self.headers.get("apikey") or "").strip():
            self._enviar(*_erro(401, "no_api_key", "No API key found in request"))
            return False
        return True

    # ------------------------------------------------------------------
    def do_OPTIONS(self):  # noqa: N802
        self._enviar(204)

    def do_GET(self):  # noqa: N802
        partes = urlsplit(self.path)
        caminho = partes.path.rstrip("/") or "/"
        consulta = parse_qs(partes.query)

        if caminho == "/health":
            self._enviar(200, {"ok": True, "servico": "mock-supabase"})
            return
        if caminho == "/__requests":
            self._enviar(200, self.estado["requisicoes"])
            return
        if caminho in ("/auth/v1/user", "/user"):
            self._registrar(caminho, consulta, None)
            self._usuario_atual()
            return
        if caminho == "/recovery.html":
            # Página mínima de recuperação para testes manuais do fluxo de e-mail.
            html = (
                "<!DOCTYPE html><html lang='pt-BR'><meta charset='utf-8'>"
                "<title>Recuperação (mock)</title><body><h1>Página de recuperação fictícia</h1>"
                "<p>Em produção, publique supabase/recovery.html e use a URL dele em recoveryRedirectUrl.</p>"
            ).encode("utf-8")
            self.send_response(200)
            for nome, valor in CABECALHOS_CORS.items():
                self.send_header(nome, valor)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(html)))
            self.end_headers()
            self.wfile.write(html)
            return
        self._enviar(404, {"error": "not_found", "msg": "Rota simulada inexistente: " + caminho})

    def do_POST(self):  # noqa: N802
        partes = urlsplit(self.path)
        caminho = partes.path.rstrip("/") or "/"
        consulta = parse_qs(partes.query)
        corpo = self._ler_corpo()
        self._registrar(caminho, consulta, corpo)

        if self.estado.get("taxa_limite") and caminho.startswith("/auth/v1/"):
            self._enviar(*_erro(429, "over_request_rate_limit", "Request rate limit reached"))
            return

        if caminho == "/auth/v1/signup":
            self._signup(corpo)
        elif caminho == "/auth/v1/token":
            self._token(corpo, consulta)
        elif caminho == "/auth/v1/logout":
            self._logout()
        elif caminho == "/auth/v1/recover":
            self._recover(corpo)
        elif caminho == "/rest/v1/rpc/delete_own_account":
            self._delete_own_account()
        else:
            self._enviar(404, {"error": "not_found", "msg": "Rota simulada inexistente: " + caminho})

    def do_PUT(self):  # noqa: N802
        partes = urlsplit(self.path)
        caminho = partes.path.rstrip("/") or "/"
        consulta = parse_qs(partes.query)
        corpo = self._ler_corpo()
        self._registrar(caminho, consulta, corpo)
        if caminho in ("/auth/v1/user", "/user"):
            self._atualizar_usuario(corpo)
        else:
            self._enviar(404, {"error": "not_found", "msg": "Rota simulada inexistente: " + caminho})

    # ------------------------------------------------------------------
    def _signup(self, corpo) -> None:
        self.estado["contador"]["signup"] += 1
        erro = self.estado.get("signup_erro")
        if erro:
            self._enviar(*_erro(*erro))
            return
        corpo = corpo if isinstance(corpo, dict) else {}
        email = str(corpo.get("email") or "").strip().lower()
        senha = str(corpo.get("password") or "")
        if "@" not in email or "." not in email.split("@")[-1]:
            self._enviar(*_erro(400, "email_address_invalid", "Email address is invalid"))
            return
        if len(senha) < 6:
            self._enviar(*_erro(422, "weak_password", "Password should be at least 6 characters."))
            return
        if email in self.estado["usuarios"]:
            if self.estado.get("signup_obfuscado"):
                # Com "Confirm email" ligado, o GoTrue responde 200 com um
                # usuário fictício sem identidades para não revelar se o
                # endereço já está cadastrado.
                self._enviar(
                    200,
                    {
                        "id": str(uuid.uuid4()),
                        "aud": "authenticated",
                        "role": "authenticated",
                        "email": email,
                        "email_confirmed_at": None,
                        "confirmed_at": None,
                        "last_sign_in_at": None,
                        "app_metadata": {"provider": "email", "providers": ["email"]},
                        "user_metadata": {},
                        "identities": [],
                    },
                )
                return
            self._enviar(*_erro(422, "user_already_exists", "User already registered"))
            return
        # Contas com "confirmar" no começo do e-mail ficam pendentes de confirmação.
        confirmado = not email.startswith("confirmar")
        usuario = semear_usuario(self.estado, email, senha, confirmado=confirmado)
        if not confirmado:
            self._enviar(200, usuario_publico(usuario))
            return
        self._enviar(200, _emitir_sessao(self.estado, usuario))

    def _token(self, corpo, consulta) -> None:
        corpo = corpo if isinstance(corpo, dict) else {}
        tipo = (consulta.get("grant_type") or [""])[0]

        if tipo == "password":
            self.estado["contador"]["login"] += 1
            email = str(corpo.get("email") or "").strip().lower()
            senha = str(corpo.get("password") or "")
            usuario = self.estado["usuarios"].get(email)
            if not usuario or usuario["password"] != senha:
                self._enviar(*_erro(400, "invalid_credentials", "Invalid login credentials"))
                return
            if not usuario["confirmado"]:
                self._enviar(*_erro(400, "email_not_confirmed", "Email not confirmed"))
                return
            self._enviar(200, _emitir_sessao(self.estado, usuario))
            return

        if tipo == "refresh_token":
            self.estado["contador"]["refresh"] += 1
            refresh = str(corpo.get("refresh_token") or "")
            email = self.estado["refresh_tokens"].get(refresh)
            if not email or email not in self.estado["usuarios"]:
                self._enviar(*_erro(400, "invalid_grant", "Invalid Refresh Token: Refresh Token Not Found"))
                return
            # Rotação: o refresh token antigo deixa de valer.
            del self.estado["refresh_tokens"][refresh]
            for sessao in self.estado["sessoes"].values():
                if sessao.get("refresh_token") == refresh:
                    sessao["refresh_token"] = ""
            self._enviar(200, _emitir_sessao(self.estado, self.estado["usuarios"][email]))
            return

        self._enviar(400, {"error": "unsupported_grant_type", "error_description": "Unsupported grant_type"})

    def _logout(self) -> None:
        self.estado["contador"]["logout"] += 1
        token = self._token_bearer()
        sessao = self.estado["sessoes"].pop(token, None)
        if sessao:
            self.estado["refresh_tokens"].pop(sessao.get("refresh_token") or "", None)
        self._enviar(204)

    def _recover(self, corpo) -> None:
        self.estado["contador"]["recover"] += 1
        corpo = corpo if isinstance(corpo, dict) else {}
        email = str(corpo.get("email") or "").strip().lower()
        if "@" not in email:
            self._enviar(*_erro(400, "email_address_invalid", "Email address is invalid"))
            return
        # Por segurança, não revela se o e-mail existe.
        self._enviar(200, {})

    def _usuario_atual(self) -> None:
        if not self._exigir_apikey():
            return
        self.estado["contador"]["user"] += 1
        token = self._token_bearer()
        sessao = self.estado["sessoes"].get(token)
        if not sessao:
            self._enviar(*_erro(401, "bad_jwt", "invalid claim: missing sub claim"))
            return
        usuario = self.estado["usuarios"].get(sessao["email"])
        if not usuario:
            self._enviar(*_erro(404, "user_not_found", "User not found"))
            return
        self._enviar(200, usuario_publico(usuario))

    def _atualizar_usuario(self, corpo) -> None:
        if not self._exigir_apikey():
            return
        token = self._token_bearer()
        sessao = self.estado["sessoes"].get(token)
        if not sessao:
            self._enviar(*_erro(401, "bad_jwt", "invalid claim: missing sub claim"))
            return
        usuario = self.estado["usuarios"].get(sessao["email"])
        corpo = corpo if isinstance(corpo, dict) else {}
        if "password" in corpo:
            nova = str(corpo["password"] or "")
            if len(nova) < 6:
                self._enviar(*_erro(422, "weak_password", "Password should be at least 6 characters."))
                return
            if nova == usuario["password"]:
                self._enviar(*_erro(422, "same_password", "New password should be different from the old password."))
                return
            usuario["password"] = nova
        if "data" in corpo and isinstance(corpo["data"], dict) and "nome" in corpo["data"]:
            usuario["nome"] = str(corpo["data"]["nome"])[:120]
        self._enviar(200, usuario_publico(usuario))

    def _delete_own_account(self) -> None:
        if not self._exigir_apikey():
            return
        if self.estado.get("rpc_delete_ausente"):
            self._enviar(
                404,
                {
                    "code": "PGRST202",
                    "details": None,
                    "hint": None,
                    "message": "Could not find the function public.delete_own_account without parameters in the schema cache",
                },
            )
            return
        token = self._token_bearer()
        sessao = self.estado["sessoes"].get(token)
        if not sessao:
            self._enviar(401, {"code": "PGRST301", "message": "JWT expired"})
            return
        email = sessao["email"]
        self.estado["contador"]["delete"] += 1
        self.estado["usuarios"].pop(email, None)
        for tok in [t for t, s in self.estado["sessoes"].items() if s.get("email") == email]:
            self.estado["sessoes"].pop(tok, None)
        for ref in [r for r, em in self.estado["refresh_tokens"].items() if em == email]:
            self.estado["refresh_tokens"].pop(ref, None)
        self._enviar(204)


class MockSupabaseServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True

    def __init__(self, endereco, estado: dict, verboso: bool = False):
        super().__init__(endereco, MockSupabaseHandler)
        self.estado = estado
        self.verboso = verboso


def iniciar_servidor(porta: int = 8787, estado: dict | None = None, verboso: bool = False):
    """Sobe o servidor em segundo plano e devolve (servidor, url)."""
    estado = estado if estado is not None else criar_estado()
    servidor = MockSupabaseServer(("127.0.0.1", porta), estado, verboso=verboso)
    thread = threading.Thread(target=servidor.serve_forever, name="mock-supabase", daemon=True)
    thread.start()
    url = f"http://127.0.0.1:{servidor.server_address[1]}"
    return servidor, url


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Supabase Auth simulado para testes locais.")
    parser.add_argument("--port", type=int, default=8787, help="porta (padrão: 8787)")
    parser.add_argument("--verbose", action="store_true", help="mostra cada requisição no terminal")
    args = parser.parse_args(argv)
    estado = criar_estado()
    servidor = MockSupabaseServer(("127.0.0.1", args.port), estado, verboso=args.verbose)
    print(f"Supabase simulado em http://127.0.0.1:{args.port}")
    print("Usuário de teste:", USUARIO_TESTE_PADRAO[0], "/", USUARIO_TESTE_PADRAO[1])
    print("Pressione Ctrl+C para encerrar.")
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        print("\nEncerrado.")
    finally:
        servidor.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
