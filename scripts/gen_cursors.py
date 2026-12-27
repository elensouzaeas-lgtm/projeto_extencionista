#!/usr/bin/env python3
"""Gera os cursores PNG do Integra (48x48, fundo transparente).

Dependência de desenvolvimento: Pillow (`pip install pillow`).
Os PNGs gerados ficam em src/assets/cursors e são versionados; o build da
extensão NÃO precisa deste script nem do Pillow.

Estilos:
  amarelo  -> seta amarela ampliada com contorno preto
  preto    -> seta preta com contorno branco
  branco   -> seta branca com contorno preto

Formas: seta (ponteiro normal), mao (links/botões) e texto (campo de texto).
Hotspots usados no content.css:
  seta 4 4 · mao 21 2 · texto 24 24
"""
from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

S = 8  # superamostragem
TAMANHO = 48
LADO = TAMANHO * S
CONTORNO = 3.0  # px (em escala final)

ESTILOS = {
    "amarelo": ((255, 212, 0, 255), (0, 0, 0, 255)),
    "preto": ((0, 0, 0, 255), (255, 255, 255, 255)),
    "branco": ((255, 255, 255, 255), (0, 0, 0, 255)),
}

# Polígono da seta em unidades de projeto (x para direita, y para baixo).
# Ponta em (0, 0); base larga; cauda inclinada.
SETA = [(0, 0), (0, 21.0), (5.0, 16.0), (9.0, 24.5), (12.8, 22.8), (8.9, 14.5), (15.8, 14.5)]


def novo_mask() -> tuple[Image.Image, ImageDraw.ImageDraw]:
    img = Image.new("L", (LADO, LADO), 0)
    return img, ImageDraw.Draw(img)


def desenhar_seta(escala: float, deslocamento: float = 5.0) -> Image.Image:
    img, d = novo_mask()
    pontos = [((deslocamento + x * escala) * S, (deslocamento + y * escala) * S) for x, y in SETA]
    d.polygon(pontos, fill=255)
    return img


def desenhar_mao() -> Image.Image:
    img, d = novo_mask()

    def rr(x0, y0, x1, y1, raio):
        d.rounded_rectangle([x0 * S, y0 * S, x1 * S, y1 * S], radius=raio * S, fill=255)

    # Dedo indicador levantado
    rr(17.5, 3.0, 24.5, 26.0, 3.5)
    # Dedos dobrados (da esquerda para a direita, alturas escalonadas)
    rr(24.0, 8.5, 31.0, 27.0, 3.2)
    rr(30.0, 11.5, 37.0, 28.0, 3.2)
    rr(35.5, 15.5, 42.0, 30.0, 3.2)
    # Palma
    rr(13.0, 20.0, 42.0, 44.0, 8.0)
    # Polegar apontando para a esquerda
    largura = int(7.5 * S)
    d.line([(17.0 * S, 33.5 * S), (6.8 * S, 27.0 * S)], fill=255, width=largura)
    for cx, cy in ((17.0, 33.5), (6.8, 27.0)):
        r = 7.5 / 2
        d.ellipse([(cx - r) * S, (cy - r) * S, (cx + r) * S, (cy + r) * S], fill=255)
    return img


def desenhar_texto() -> Image.Image:
    img, d = novo_mask()

    def rr(x0, y0, x1, y1, raio):
        d.rounded_rectangle([x0 * S, y0 * S, x1 * S, y1 * S], radius=raio * S, fill=255)

    # Haste vertical
    rr(22.0, 4.0, 26.0, 44.0, 1.5)
    # Serifas superior e inferior
    rr(13.0, 4.0, 35.0, 8.0, 1.8)
    rr(13.0, 40.0, 35.0, 44.0, 1.8)
    return img


def compor(mask: Image.Image, cor: tuple[int, int, int, int], cor_contorno: tuple[int, int, int, int]) -> Image.Image:
    r = int(round(CONTORNO * S / 2))
    dilatada = mask.filter(ImageFilter.MaxFilter(2 * r + 1))

    saida = Image.new("RGBA", (LADO, LADO), (0, 0, 0, 0))
    camada_contorno = Image.new("RGBA", (LADO, LADO), cor_contorno)
    camada_preenchimento = Image.new("RGBA", (LADO, LADO), cor)
    saida.paste(camada_contorno, (0, 0), dilatada)
    saida.paste(camada_preenchimento, (0, 0), mask)
    return saida.resize((TAMANHO, TAMANHO), Image.Resampling.LANCZOS)


def main() -> int:
    destino = Path(__file__).resolve().parent.parent / "src" / "assets" / "cursors"
    destino.mkdir(parents=True, exist_ok=True)
    formas = {
        "seta": {
            "amarelo": desenhar_seta(1.65),
            "preto": desenhar_seta(1.45),
            "branco": desenhar_seta(1.45),
        },
        "mao": {"amarelo": desenhar_mao(), "preto": desenhar_mao(), "branco": desenhar_mao()},
        "texto": {"amarelo": desenhar_texto(), "preto": desenhar_texto(), "branco": desenhar_texto()},
    }
    for estilo, (cor, contorno) in ESTILOS.items():
        for forma, mascaras in formas.items():
            mask = mascaras[estilo]
            imagem = compor(mask, cor, contorno)
            caminho = destino / f"{estilo}-{forma}.png"
            imagem.save(caminho, "PNG", optimize=True)
            print(f"gerado: {caminho.name} ({caminho.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
