"""
report.py
Genera un informe HTML con diseño moderno (tema oscuro, tarjetas) resumiendo
lo que ha hecho SysManager durante la sesión: espacio liberado, archivos
organizados, duplicados eliminados y optimizaciones aplicadas.
"""

import time
from pathlib import Path

REPORTS_DIR = Path.home() / ".sysmanager" / "informes"

TEMPLATE = """<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8">
<title>Informe SysManager — {fecha}</title>
<style>
  :root {{
    --bg: #0f1220; --card: #171b2e; --accent: #7dd3fc; --accent2: #c084fc;
    --text: #e5e7eb; --muted: #9ca3af; --good: #34d399;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    background: linear-gradient(160deg, #0f1220, #161a2e 60%, #1a1030);
    color: var(--text); font-family: 'Segoe UI', system-ui, sans-serif;
    margin: 0; padding: 40px 20px;
  }}
  .contenedor {{ max-width: 860px; margin: 0 auto; }}
  h1 {{
    font-size: 2.2rem; margin-bottom: 4px;
    background: linear-gradient(90deg, var(--accent), var(--accent2));
    -webkit-background-clip: text; background-clip: text; color: transparent;
  }}
  .subtitulo {{ color: var(--muted); margin-bottom: 32px; }}
  .grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 16px; margin-bottom: 32px; }}
  .card {{
    background: var(--card); border-radius: 14px; padding: 20px;
    border: 1px solid rgba(255,255,255,0.06);
  }}
  .card .valor {{ font-size: 1.8rem; font-weight: 700; color: var(--good); }}
  .card .etiqueta {{ color: var(--muted); font-size: 0.9rem; margin-top: 4px; }}
  section {{ margin-bottom: 28px; }}
  section h2 {{ font-size: 1.1rem; color: var(--accent); border-bottom: 1px solid rgba(255,255,255,0.08); padding-bottom: 8px; }}
  ul {{ color: var(--muted); line-height: 1.6; }}
  footer {{ color: var(--muted); font-size: 0.8rem; text-align: center; margin-top: 40px; }}
</style>
</head>
<body>
<div class="contenedor">
  <h1>NOVA · Informe del sistema</h1>
  <div class="subtitulo">Generado el {fecha}</div>

  <div class="grid">
    {tarjetas}
  </div>

  {secciones}

  <footer>Generado automáticamente por SysManager (NOVA)</footer>
</div>
</body>
</html>
"""


def _tarjeta(valor, etiqueta):
    return f'<div class="card"><div class="valor">{valor}</div><div class="etiqueta">{etiqueta}</div></div>'


def _seccion(titulo, lineas):
    if not lineas:
        return ""
    items = "".join(f"<li>{l}</li>" for l in lineas)
    return f"<section><h2>{titulo}</h2><ul>{items}</ul></section>"


def generar_informe(session):
    """session: dict acumulado durante el uso del programa, con claves opcionales:
    espacio_basura_liberado, espacio_duplicados_liberado, archivos_organizados,
    optimizaciones_aplicadas (lista), duplicados_eliminados, notas (lista)."""
    from modules.junk_cleaner import human_size

    tarjetas = [
        _tarjeta(human_size(session.get("espacio_basura_liberado", 0)), "Espacio liberado (basura)"),
        _tarjeta(human_size(session.get("espacio_duplicados_liberado", 0)), "Espacio liberado (duplicados)"),
        _tarjeta(session.get("archivos_organizados", 0), "Archivos organizados"),
        _tarjeta(session.get("duplicados_eliminados", 0), "Duplicados eliminados"),
    ]

    secciones = _seccion("Optimizaciones aplicadas", session.get("optimizaciones_aplicadas", []))
    secciones += _seccion("Notas de la sesión", session.get("notas", []))

    html = TEMPLATE.format(
        fecha=time.strftime("%Y-%m-%d %H:%M:%S"),
        tarjetas="\n    ".join(tarjetas),
        secciones=secciones,
    )

    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    out_path = REPORTS_DIR / f"informe_{time.strftime('%Y%m%d_%H%M%S')}.html"
    out_path.write_text(html, encoding="utf-8")
    return out_path
