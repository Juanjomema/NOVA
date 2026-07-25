"""
optimizer.py
Sugiere acciones de optimización habituales en Linux. NUNCA se ejecutan solas:
se devuelve la lista de sugerencias con su comando, y el usuario decide
cuáles aceptar antes de que main.py las ejecute.
"""

import shutil
import subprocess

SUGGESTIONS = [
    {
        "id": "autoremove",
        "titulo": "Eliminar paquetes huérfanos (apt autoremove)",
        "cmd": ["sudo", "apt-get", "autoremove", "-y"],
        "requiere": "apt-get",
    },
    {
        "id": "apt_clean",
        "titulo": "Vaciar caché de paquetes descargados (apt clean)",
        "cmd": ["sudo", "apt-get", "clean"],
        "requiere": "apt-get",
    },
    {
        "id": "journal_vacuum",
        "titulo": "Reducir logs de systemd a los últimos 7 días",
        "cmd": ["sudo", "journalctl", "--vacuum-time=7d"],
        "requiere": "journalctl",
    },
    {
        "id": "snap_clean",
        "titulo": "Eliminar revisiones antiguas de paquetes snap",
        "cmd": ["sudo", "snap", "set", "system", "refresh.retain=2"],
        "requiere": "snap",
    },
    {
        "id": "trash_empty",
        "titulo": "Vaciar la papelera del usuario",
        "cmd": ["rm", "-rf", "~/.local/share/Trash/files/*", "~/.local/share/Trash/info/*"],
        "requiere": None,
    },
]


def available_suggestions():
    """Filtra sugerencias según qué herramientas existen en el sistema."""
    out = []
    for s in SUGGESTIONS:
        if s["requiere"] is None or shutil.which(s["requiere"]):
            out.append(s)
    return out


def run_suggestion(suggestion):
    """Ejecuta UNA sugerencia ya aceptada por el usuario. Devuelve (ok, salida)."""
    try:
        result = subprocess.run(
            suggestion["cmd"], capture_output=True, text=True, timeout=120
        )
        ok = result.returncode == 0
        salida = result.stdout + result.stderr
        return ok, salida.strip()
    except Exception as e:
        return False, str(e)
