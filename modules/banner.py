"""
banner.py
Pantalla de portada moderna (arte de texto en bloques + degradado de color ANSI).
"""

import os

RESET = "\033[0m"
BOLD = "\033[1m"
DIM = "\033[2m"
# Degradado cian -> violeta (códigos de color de terminal de 256 colores)
GRADIENT = [51, 45, 39, 33, 93, 129, 165, 201]

FONT = {
    "N": ["█   █", "██  █", "█ █ █", "█  ██", "█   █"],
    "O": [" ███ ", "█   █", "█   █", "█   █", " ███ "],
    "V": ["█   █", "█   █", "█   █", " █ █ ", "  █  "],
    "A": [" ███ ", "█   █", "█████", "█   █", "█   █"],
}


def _supports_color():
    return os.environ.get("TERM") not in (None, "dumb") and os.environ.get("NO_COLOR") is None


def render_word(word):
    color_on = _supports_color()
    rows = ["", "", "", "", ""]
    for i, ch in enumerate(word.upper()):
        glyph = FONT.get(ch, ["      "] * 5)
        color = f"\033[38;5;{GRADIENT[i % len(GRADIENT)]}m" if color_on else ""
        reset = RESET if color_on else ""
        for r in range(5):
            rows[r] += f"{color}{glyph[r]}{reset}  "
    return rows


def print_banner(word="NOVA", subtitle="Panel de control de tu sistema Linux"):
    try:
        os.system("clear")
    except Exception:
        pass

    print()
    for row in render_word(word):
        print("   " + row)
    print()
    ancho = 62
    linea = "─" * ancho
    color_on = _supports_color()
    dim = DIM if color_on else ""
    reset = RESET if color_on else ""
    print(f"   {dim}{linea}{reset}")
    print(f"   {BOLD if color_on else ''}{subtitle}{reset if color_on else ''}")
    print(f"   {dim}{linea}{reset}")
    print()
