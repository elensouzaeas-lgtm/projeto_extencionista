#!/usr/bin/env python3
"""Gera os ícones da Integra (extensão, gerenciador e página de recuperação).

O símbolo é um "I" de Integra em âmbar (#c99a2e) sobre o quadrado azul-marinho
(#1b2a4a) arredondado, nas mesmas cores da identidade original.

Uso (requer Pillow, só para desenvolvimento):
    python scripts/gen_icons.py
"""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw

RAIZ = Path(__file__).resolve().parent.parent
NAVY = (27, 42, 74, 255)
AMBER = (201, 154, 46, 255)
LADO = 1024  # desenho grande; depois é reduzido com LANCZOS


def desenhar_mestre() -> Image.Image:
    """Desenha o ícone em 1024x1024 para reduzir sem serrilhado."""
    imagem = Image.new("RGBA", (LADO, LADO), (0, 0, 0, 0))
    desenho = ImageDraw.Draw(imagem)
    raio_fundo = int(LADO * 0.18)
    desenho.rounded_rectangle([0, 0, LADO - 1, LADO - 1], radius=raio_fundo, fill=NAVY)

    # "I" com serifa: barra de cima, haste e barra de baixo, tudo arredondado.
    def retangulo(x0: float, y0: float, x1: float, y1: float, raio: float) -> None:
        desenho.rounded_rectangle(
            [int(LADO * x0), int(LADO * y0), int(LADO * x1), int(LADO * y1)],
            radius=int(LADO * raio),
            fill=AMBER,
        )

    retangulo(0.25, 0.145, 0.75, 0.285, 0.062)  # barra de cima
    retangulo(0.395, 0.24, 0.605, 0.76, 0.045)  # haste
    retangulo(0.25, 0.715, 0.75, 0.855, 0.062)  # barra de baixo
    return imagem


def redimensionar(mestre: Image.Image, lado: int) -> Image.Image:
    return mestre.resize((lado, lado), Image.LANCZOS)


def main() -> int:
    mestre = desenhar_mestre()
    icones = RAIZ / "src" / "assets" / "icons"
    for lado in (16, 48, 128):
        redimensionar(mestre, lado).save(icones / f"icon{lado}.png", optimize=True)

    gerenciador = RAIZ / "gerenciador"
    redimensionar(mestre, 128).save(gerenciador / "icone.png", optimize=True)
    base_ico = redimensionar(mestre, 256)
    base_ico.save(
        gerenciador / "icone.ico",
        format="ICO",
        sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)],
    )

    print("Ícones gerados em src/assets/icons e gerenciador.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
