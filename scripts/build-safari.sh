#!/usr/bin/env bash
# ============================================================================
# Integra 2.0.0 — conversão da build do Safari para o Xcode
# ============================================================================
# O pacote "dist/safari" é uma WebExtension comum. O Safari só aceita extensões
# empacotadas e assinadas como um app. Este script usa a ferramenta oficial da
# Apple (safari-web-extension-packager, que vem com o Xcode no macOS) para gerar
# o projeto Xcode a partir dessa build.
#
# Pré-requisitos (somente macOS):
#   - macOS com Xcode instalado (xcode-select --install ou App Store)
#   - Conta de desenvolvedor Apple para assinar e distribuir (opcional para uso
#     local: o Xcode assina com "Sign to Run Locally")
#
# Uso:
#   chmod +x scripts/build-safari.sh
#   ./scripts/build-safari.sh                       # usa dist/safari
#   ./scripts/build-safari.sh dist/safari saida-xcode
#   INTEGRA_BUNDLE_ID=com.minhaempresa.integra ./scripts/build-safari.sh
#   INTEGRA_FORCAR=1 ./scripts/build-safari.sh          # sobrescreve a pasta de saída
#
# Depois:
#   1. Abra o projeto .xcodeproj gerado em DESTINO.
#   2. Selecione o esquema do app e o time de assinatura (Signing & Capabilities).
#   3. Rode (⌘R) para abrir o app no Safari e ativar a extensão em
#      Safari > Ajustes > Extensões (marque "Integra").
# ============================================================================
set -euo pipefail

RAIZ="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ORIGEM="${1:-$RAIZ/dist/safari}"
DESTINO="${2:-$RAIZ/dist/safari-xcode}"
NOME_APP="${INTEGRA_APP_NAME:-Integra}"
BUNDLE_ID="${INTEGRA_BUNDLE_ID:-org.integra.extensao}"

if [ "$(uname -s)" != "Darwin" ]; then
  echo "Erro: a conversão para Safari só funciona no macOS com o Xcode." >&2
  echo "Gere o pacote com 'python3 scripts/build.py --apenas safari' e converta em um Mac." >&2
  exit 1
fi

if ! command -v xcrun >/dev/null 2>&1 || ! xcrun --find safari-web-extension-packager >/dev/null 2>&1; then
  echo "Erro: 'safari-web-extension-packager' não encontrado. Instale o Xcode e rode:" >&2
  echo "  xcode-select --install" >&2
  exit 1
fi

if [ ! -f "$ORIGEM/manifest.json" ]; then
  echo "Erro: build do Safari não encontrada em: $ORIGEM" >&2
  echo "Rode antes: python3 scripts/build.py --apenas safari --sem-zip" >&2
  exit 1
fi

if [ -d "$DESTINO" ] && [ -n "$(ls -A "$DESTINO" 2>/dev/null || true)" ]; then
  if [ "${INTEGRA_FORCAR:-0}" = "1" ]; then
    rm -rf "$DESTINO"
  else
    echo "Erro: a pasta de saída já existe e não está vazia: $DESTINO" >&2
    echo "Apague-a ou rode com INTEGRA_FORCAR=1 para sobrescrever." >&2
    exit 1
  fi
fi

mkdir -p "$DESTINO"

echo "Convertendo $ORIGEM"
echo "  app:     $NOME_APP"
echo "  bundle:  $BUNDLE_ID"
echo "  saída:   $DESTINO"

OPCOES=(
  --project-location "$DESTINO"
  --app-name "$NOME_APP"
  --bundle-identifier "$BUNDLE_ID"
  --swift
  --macos-only
  --copy-resources
  --no-open
)
if [ "${INTEGRA_FORCAR:-0}" = "1" ]; then
  OPCOES+=(--force)
fi

xcrun safari-web-extension-packager "${OPCOES[@]}" "$ORIGEM"

echo
echo "Projeto Xcode gerado em: $DESTINO"
echo "Abra o .xcodeproj, ajuste a assinatura (Signing & Capabilities) e rode (⌘R)."
echo "Depois ative a extensão em Safari > Ajustes > Extensões."
