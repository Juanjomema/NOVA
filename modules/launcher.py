"""
launcher.py
Lista las aplicaciones instaladas (a partir de los ficheros .desktop del
sistema) y permite lanzar cualquiera de ellas desde la herramienta.
"""

import json
import subprocess
from pathlib import Path

DESKTOP_DIRS = [
    "/usr/share/applications",
    "/usr/local/share/applications",
    "~/.local/share/applications",
]

USAGE_PATH = Path.home() / ".sysmanager" / "uso_apps.json"


def _load_usage():
    if USAGE_PATH.exists():
        try:
            with open(USAGE_PATH, "r", encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, OSError):
            return {}
    return {}


def _save_usage(data):
    USAGE_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(USAGE_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def _registrar_uso(nombre):
    data = _load_usage()
    data[nombre] = data.get(nombre, 0) + 1
    _save_usage(data)


def apps_mas_usadas(limit=5):
    data = _load_usage()
    return sorted(data.items(), key=lambda kv: kv[1], reverse=True)[:limit]


def list_applications():
    """Devuelve [{'nombre':..., 'exec':..., 'archivo':...}] a partir de .desktop."""
    apps = []
    seen = set()
    for raw_dir in DESKTOP_DIRS:
        d = Path(raw_dir).expanduser()
        if not d.exists():
            continue
        for desktop_file in d.glob("*.desktop"):
            name, exec_cmd = None, None
            try:
                text = desktop_file.read_text(errors="ignore")
            except OSError:
                continue
            for line in text.splitlines():
                if line.startswith("Name=") and name is None:
                    name = line.split("=", 1)[1]
                elif line.startswith("Exec=") and exec_cmd is None:
                    exec_cmd = line.split("=", 1)[1]
                if line.strip() == "NoDisplay=true":
                    name = None
                    break
            if name and exec_cmd and name not in seen:
                seen.add(name)
                # Quita los códigos de campo %u %f etc. del Exec
                clean_exec = " ".join(p for p in exec_cmd.split() if not p.startswith("%"))
                apps.append({"nombre": name, "exec": clean_exec, "archivo": str(desktop_file)})
    return sorted(apps, key=lambda a: a["nombre"].lower())


def launch_application(exec_cmd, nombre=None):
    """Lanza una aplicación en segundo plano. Devuelve (ok, mensaje)."""
    try:
        subprocess.Popen(
            exec_cmd, shell=True,
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
        if nombre:
            _registrar_uso(nombre)
        return True, "Aplicación lanzada."
    except Exception as e:
        return False, str(e)


def run_custom_command(command):
    """Ejecuta un comando arbitrario escrito por el usuario y devuelve su salida.
    Pensado para usuarios avanzados: se ejecuta con permisos del usuario actual,
    nunca con sudo automático."""
    try:
        result = subprocess.run(
            command, shell=True, capture_output=True, text=True, timeout=60
        )
        return result.returncode == 0, (result.stdout + result.stderr).strip()
    except subprocess.TimeoutExpired:
        return False, "El comando ha tardado demasiado (más de 60s) y se ha cancelado."
    except Exception as e:
        return False, str(e)
