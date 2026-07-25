"""
backup.py
Antes de borrar u organizar nada de forma definitiva, se guarda un registro
de la acción y (para borrados) una copia en una "papelera" propia, para
poder deshacer la última acción si el usuario se equivoca.
"""

import json
import shutil
import time
from pathlib import Path

BASE_DIR = Path.home() / ".sysmanager"
BACKUP_DIR = BASE_DIR / "papelera"
LOG_PATH = BASE_DIR / "acciones.json"


def _load_log():
    if LOG_PATH.exists():
        try:
            with open(LOG_PATH, "r", encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, OSError):
            return []
    return []


def _save_log(log):
    BASE_DIR.mkdir(parents=True, exist_ok=True)
    with open(LOG_PATH, "w", encoding="utf-8") as f:
        json.dump(log, f, ensure_ascii=False, indent=2)


def soft_delete(paths):
    """Mueve archivos a una papelera propia en vez de borrarlos. Devuelve (ok, error)."""
    stamp = time.strftime("%Y%m%d_%H%M%S")
    dest_dir = BACKUP_DIR / stamp
    dest_dir.mkdir(parents=True, exist_ok=True)

    items, errores = [], []
    for i, raw in enumerate(paths):
        src = Path(raw)
        if not src.exists():
            continue
        dest = dest_dir / f"{i}_{src.name}"
        try:
            shutil.move(str(src), str(dest))
            items.append({"original": str(src), "backup": str(dest)})
        except (OSError, shutil.Error) as e:
            errores.append(f"{raw}: {e}")

    if items:
        log = _load_log()
        log.append({
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
            "accion": "eliminar",
            "items": items,
        })
        _save_log(log)

    return len(items), errores


def record_move(items):
    """Registra un movimiento de organización (origen -> destino) para poder deshacerlo."""
    if not items:
        return
    log = _load_log()
    log.append({
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        "accion": "organizar",
        "items": [{"origen": i["origen"], "destino": i["destino"]} for i in items],
    })
    _save_log(log)


def last_action():
    log = _load_log()
    return log[-1] if log else None


def undo_last():
    """Deshace la última acción registrada (borrado o movimiento). Devuelve (ok, mensaje)."""
    log = _load_log()
    if not log:
        return False, "No hay ninguna acción registrada para deshacer."

    entry = log.pop()
    restaurados, errores = 0, []

    if entry["accion"] == "eliminar":
        for item in entry["items"]:
            backup = Path(item["backup"])
            original = Path(item["original"])
            if not backup.exists():
                errores.append(f"Falta en la papelera: {backup}")
                continue
            try:
                original.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(backup), str(original))
                restaurados += 1
            except (OSError, shutil.Error) as e:
                errores.append(str(e))

    elif entry["accion"] == "organizar":
        for item in entry["items"]:
            destino = Path(item["destino"])
            origen = Path(item["origen"])
            if not destino.exists():
                errores.append(f"Falta el archivo movido: {destino}")
                continue
            try:
                origen.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(destino), str(origen))
                restaurados += 1
            except (OSError, shutil.Error) as e:
                errores.append(str(e))

    _save_log(log)
    msg = f"Deshecho: {entry['accion']} del {entry['timestamp']} — {restaurados} archivos restaurados."
    if errores:
        msg += f" ({len(errores)} con errores)"
    return restaurados > 0 or not entry["items"], msg


def history(limit=10):
    log = _load_log()
    return log[-limit:][::-1]
