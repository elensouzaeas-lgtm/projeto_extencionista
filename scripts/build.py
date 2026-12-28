#!/usr/bin/env python3
"""Gera as extensões do Integra e os pacotes .zip por navegador.

Uso:
    python scripts/build.py                 # gera dist/ e dist/packages/*.zip
    python scripts/build.py --out dist-teste
    python scripts/build.py --apenas chrome,edge

Não precisa de Node nem de nenhuma biblioteca externa (somente a biblioteca
padrão do Python 3.9+).

O que o script faz:
1. Lê config/supabase.json (ou as variáveis de ambiente INTEGRA_SUPABASE_URL,
   INTEGRA_SUPABASE_ANON_KEY e INTEGRA_RECOVERY_REDIRECT_URL, que têm prioridade).
2. Gera shared/config.js para cada navegador.
3. Copia o código-fonte (src/) e o manifesto do navegador (manifests/).
4. Autoriza o host do Supabase em host_permissions (a chave anon é pública;
   a proteção real dos dados fica nas políticas RLS do Supabase).
5. Confere se todos os arquivos citados no manifesto existem.
6. Empacota um .zip instalável por navegador em <out>/packages/.

Navegadores gerados: chrome, edge, brave, opera, firefox e safari.
O pacote do Safari é um WebExtension comum; para virar um app assinado ele
precisa ser convertido no macOS com o Xcode (veja scripts/build-safari.sh).
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import sys
import zipfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
PASTA_FONTE = RAIZ / "src"
PASTA_MANIFESTOS = RAIZ / "manifests"
ARQUIVO_CONFIG = RAIZ / "config" / "supabase.json"
NOME_PACOTE = "integra"
VERSAO = "2.1.0"

# navegador -> (modelo de manifesto, rótulo exibido)
NAVEGADORES = {
    "chrome": ("chromium", "Google Chrome"),
    "edge": ("chromium", "Microsoft Edge"),
    "brave": ("chromium", "Brave"),
    "opera": ("chromium", "Opera"),
    "firefox": ("firefox", "Mozilla Firefox"),
    "safari": ("safari", "Safari"),
}

# Pastas/arquivos de src/ que vão para dentro do pacote final.
ITENS_COPIADOS = [
    "assets",
    "shared",
    "content",
    "background.js",
    "popup.html",
    "popup.css",
    "popup.js",
]

PLACEHOLDERS = ("SEU-PROJETO", "SUA_CHAVE", "SEU-SITE")
HOSTS_LOCAIS = {"localhost", "127.0.0.1", "::1", "[::1]"}


class ErroDeBuild(Exception):
    pass


def ler_config() -> tuple[dict, list[str]]:
    """Lê a configuração do Supabase e devolve (config_normalizada, avisos)."""
    avisos: list[str] = []
    bruto: dict = {}
    if ARQUIVO_CONFIG.exists():
        try:
            bruto = json.loads(ARQUIVO_CONFIG.read_text(encoding="utf-8"))
            if not isinstance(bruto, dict):
                raise ValueError("o JSON precisa ser um objeto")
        except Exception as exc:  # noqa: BLE001
            raise ErroDeBuild(f"config/supabase.json inválido: {exc}") from exc
    else:
        avisos.append("config/supabase.json não encontrado; o login ficará desativado.")

    for chave, variavel in (
        ("supabaseUrl", "INTEGRA_SUPABASE_URL"),
        ("supabaseAnonKey", "INTEGRA_SUPABASE_ANON_KEY"),
        ("recoveryRedirectUrl", "INTEGRA_RECOVERY_REDIRECT_URL"),
    ):
        if variavel in os.environ:
            bruto[chave] = os.environ[variavel]

    url = str(bruto.get("supabaseUrl") or "").strip().rstrip("/")
    chave = str(bruto.get("supabaseAnonKey") or "").strip()
    recuperacao = str(bruto.get("recoveryRedirectUrl") or "").strip()

    contem_placeholder = any(p in url or p in chave or p in recuperacao for p in PLACEHOLDERS)

    if not url and not chave:
        return {"supabaseUrl": "", "supabaseAnonKey": "", "recoveryRedirectUrl": ""}, avisos
    if contem_placeholder:
        avisos.append(
            "config/supabase.json ainda contém valores de exemplo. "
            "O login ficará desativado até você informar a URL e a chave anon do seu projeto."
        )
        return {"supabaseUrl": "", "supabaseAnonKey": "", "recoveryRedirectUrl": ""}, avisos

    if not url or not chave:
        raise ErroDeBuild(
            "config/supabase.json incompleto: informe supabaseUrl e supabaseAnonKey (ou deixe os dois vazios)."
        )

    padrao_url = re.compile(r"^(https?)://([^/?#\s]+)(/[^\s]*)?$", re.IGNORECASE)
    m = padrao_url.match(url)
    if not m:
        raise ErroDeBuild(f"supabaseUrl inválida: {url!r}. Use algo como https://seuprojeto.supabase.co")
    esquema = m.group(1).lower()
    hostporta = m.group(2)
    caminho = (m.group(3) or "").rstrip("/")
    host = hostporta.split("@")[-1]
    if host.startswith("["):
        nome_host = host.split("]")[0] + "]"
    else:
        nome_host = host.split(":")[0]
    nome_host = nome_host.lower()
    if esquema == "http" and nome_host not in HOSTS_LOCAIS:
        raise ErroDeBuild("supabaseUrl com http:// só é aceita para localhost/127.0.0.1 (testes locais).")
    if esquema == "https" and not hostporta:
        raise ErroDeBuild("supabaseUrl sem host.")
    url = f"{esquema}://{hostporta}{caminho}"
    if len(chave) < 10 or re.search(r"\s", chave):
        raise ErroDeBuild("supabaseAnonKey inválida.")
    if len(chave) < 30:
        avisos.append(
            "supabaseAnonKey tem menos de 30 caracteres. Confirme se copiou a chave anon completa "
            "(ou se é uma chave de teste local)."
        )

    if recuperacao:
        if not re.match(r"^https?://[^\s]+$", recuperacao, re.IGNORECASE):
            avisos.append("recoveryRedirectUrl não é uma URL http(s) válida; o campo será ignorado.")
            recuperacao = ""
    else:
        avisos.append(
            "recoveryRedirectUrl não definido. A recuperação de senha usará a URL configurada no painel do Supabase."
        )

    return {"supabaseUrl": url, "supabaseAnonKey": chave, "recoveryRedirectUrl": recuperacao}, avisos


def origem_permissao(url: str) -> str:
    """Converte a URL do Supabase em padrão de host do manifesto (sem porta)."""
    from urllib.parse import urlsplit

    partes = urlsplit(url)
    host = (partes.hostname or "").lower()
    if ":" in host and not host.startswith("["):
        host = f"[{host}]"
    if not partes.scheme or not host:
        return ""
    return f"{partes.scheme}://{host}/*"


def gerar_config_js(config: dict) -> str:
    def js(valor: str) -> str:
        return json.dumps(valor, ensure_ascii=True)

    linhas = [
        "/* Arquivo gerado por scripts/build.py durante a geração da extensão.",
        " * Não edite este arquivo em src/: altere config/supabase.json e gere de novo.",
        " * A chave anon é pública por definição; nunca coloque a chave service_role aqui.",
        " */",
        "globalThis.INTEGRA_CONFIG = Object.freeze({",
        f"  supabaseUrl: {js(config['supabaseUrl'])},",
        f"  supabaseAnonKey: {js(config['supabaseAnonKey'])},",
        f"  recoveryRedirectUrl: {js(config['recoveryRedirectUrl'])}",
        "});",
        "",
    ]
    return "\n".join(linhas)


def copiar_fonte(destino: Path) -> None:
    for item in ITENS_COPIADOS:
        origem = PASTA_FONTE / item
        alvo = destino / item
        if not origem.exists():
            raise ErroDeBuild(f"arquivo esperado não encontrado em src/: {item}")
        if origem.is_dir():
            shutil.copytree(origem, alvo)
        else:
            alvo.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(origem, alvo)


def montar_manifesto(modelo: str, config: dict) -> dict:
    caminho = PASTA_MANIFESTOS / f"{modelo}.json"
    try:
        manifesto = json.loads(caminho.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        raise ErroDeBuild(f"não foi possível ler {caminho}: {exc}") from exc

    manifesto["version"] = VERSAO
    permissoes = list(manifesto.get("host_permissions") or [])
    if config["supabaseUrl"]:
        origem = origem_permissao(config["supabaseUrl"])
        if origem and origem not in permissoes:
            permissoes.append(origem)
    manifesto["host_permissions"] = permissoes
    return manifesto


def arquivo_do_manifesto_existe(destino: Path, padrao: str) -> bool:
    if any(c in padrao for c in "*?["):
        return any(destino.glob(padrao))
    return (destino / padrao).is_file()


def validar_pacote(destino: Path, manifesto: dict, avisos: list[str], rotulo: str) -> list[str]:
    problemas: list[str] = []
    referencias: list[str] = []

    for icone in (manifesto.get("icons") or {}).values():
        referencias.append(icone)
    acao = manifesto.get("action") or {}
    if acao.get("default_popup"):
        referencias.append(acao["default_popup"])
    for icone in (acao.get("default_icon") or {}).values():
        referencias.append(icone)

    fundo = manifesto.get("background") or {}
    if fundo.get("service_worker"):
        referencias.append(fundo["service_worker"])
    for script in fundo.get("scripts") or []:
        referencias.append(script)

    for bloco in manifesto.get("content_scripts") or []:
        referencias.extend(bloco.get("css") or [])
        referencias.extend(bloco.get("js") or [])

    for recurso in manifesto.get("web_accessible_resources") or []:
        for padrao in recurso.get("resources") or []:
            referencias.append(padrao)

    for referencia in referencias:
        if not arquivo_do_manifesto_existe(destino, referencia):
            problemas.append(f"[{rotulo}] arquivo citado no manifesto não existe: {referencia}")

    popup = destino / str(acao.get("default_popup") or "popup.html")
    if popup.is_file():
        html = popup.read_text(encoding="utf-8")
        for atributo in re.findall(r'(?:src|href)="([^"]+)"', html):
            if re.match(r"^(https?:|#|data:)", atributo):
                continue
            if not (destino / atributo).is_file():
                # Scripts shared/config.js só existem no pacote gerado, não em src/.
                problemas.append(f"[{rotulo}] {popup.name} aponta para arquivo inexistente: {atributo}")
        if re.search(r"<script(?![^>]*\bsrc=)[^>]*>", html):
            problemas.append(f"[{rotulo}] {popup.name} contém script inline (proibido pela CSP da extensão).")
        for trecho in re.findall(r'\son[a-z]+\s*=', html):
            problemas.append(f"[{rotulo}] {popup.name} contém manipulador inline {trecho.strip()!r} (proibido pela CSP).")

    js = (destino / "popup.js").read_text(encoding="utf-8") if (destino / "popup.js").is_file() else ""
    if re.search(r"chrome\s*\.\s*(tabs|storage|runtime|action|scripting|permissions)\b", js):
        problemas.append(f"[{rotulo}] popup.js usa a API chrome.* diretamente; use INTEGRA.compat.")

    return problemas


def criar_zip(origem: Path, destino_zip: Path) -> None:
    destino_zip.parent.mkdir(parents=True, exist_ok=True)
    if destino_zip.exists():
        destino_zip.unlink()
    arquivos = sorted(p for p in origem.rglob("*") if p.is_file())
    with zipfile.ZipFile(destino_zip, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for arquivo in arquivos:
            zf.write(arquivo, arquivo.relative_to(origem).as_posix())


def construir(navegadores: list[str], saida: Path, gerar_zip: bool) -> int:
    config, avisos = ler_config()
    problemas: list[str] = []
    configurado = bool(config["supabaseUrl"] and config["supabaseAnonKey"])

    print("Integra — build", VERSAO)
    print(f"  saída: {saida}")
    if configurado:
        print(f"  Supabase: {config['supabaseUrl']} (permissão {origem_permissao(config['supabaseUrl'])})")
    else:
        print("  Supabase: NÃO CONFIGURADO — o popup mostrará o aviso de configuração.")

    if saida.exists():
        for nome in list(NAVEGADORES) + ["packages"]:
            alvo = saida / nome
            if alvo.is_dir():
                shutil.rmtree(alvo)
    saida.mkdir(parents=True, exist_ok=True)

    for navegador in navegadores:
        modelo, rotulo = NAVEGADORES[navegador]
        destino = saida / navegador
        copiar_fonte(destino)
        manifesto = montar_manifesto(modelo, config)
        (destino / "manifest.json").write_text(
            json.dumps(manifesto, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        (destino / "shared" / "config.js").write_text(gerar_config_js(config), encoding="utf-8")

        problemas.extend(validar_pacote(destino, manifesto, avisos, navegador))

        pacote = ""
        if gerar_zip:
            zip_path = saida / "packages" / f"{NOME_PACOTE}-{VERSAO}-{navegador}.zip"
            criar_zip(destino, zip_path)
            pacote = f"  zip: {zip_path.relative_to(saida.parent) if saida.parent in zip_path.parents else zip_path} ({zip_path.stat().st_size} bytes)"
        total = sum(1 for _ in destino.rglob("*") if _.is_file())
        print(f"  [ok] {navegador:<8} modelo={modelo:<8} arquivos={total}{pacote}")

    for aviso in avisos:
        print(f"  [aviso] {aviso}")

    if problemas:
        print("\nFalhas de validação:")
        for problema in problemas:
            print("  [erro] " + problema)
        return 1

    print("\nBuild concluído sem erros.")
    return 0


def principal(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Gera os pacotes do Integra por navegador.")
    parser.add_argument("--out", default="dist", help="pasta de saída (padrão: dist)")
    parser.add_argument(
        "--apenas",
        default="",
        help="lista separada por vírgulas: chrome,edge,brave,opera,firefox,safari (padrão: todos)",
    )
    parser.add_argument("--sem-zip", action="store_true", help="não gera os arquivos .zip")
    args = parser.parse_args(argv)

    if args.apenas.strip():
        navegadores = [n.strip().lower() for n in args.apenas.split(",") if n.strip()]
        desconhecidos = [n for n in navegadores if n not in NAVEGADORES]
        if desconhecidos:
            print("Navegador desconhecido: " + ", ".join(desconhecidos), file=sys.stderr)
            return 2
    else:
        navegadores = list(NAVEGADORES)

    saida = Path(args.out)
    if not saida.is_absolute():
        saida = RAIZ / saida
    try:
        return construir(navegadores, saida, not args.sem_zip)
    except ErroDeBuild as exc:
        print(f"Erro: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(principal())
