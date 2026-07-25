"""
junk_cleaner.py
Detecta candidatos a "archivos basura": cachés, temporales, papelera,
logs antiguos, miniaturas. SOLO detecta y lista; el borrado real requiere
confirmación explícita del usuario (ver eliminar_archivos).
"""

import os
import time
from pathlib import Path

JUNK_LOCATIONS = [
    ("~/.cache", "Caché de aplicaciones"),
    ("~/.local/share/Trash", "Papelera"),
    ("/tmp", "Archivos temporales del sistema"),
    ("~/.thumbnails", "Miniaturas de imágenes"),
    ("~/.cache/thumbnails", "Miniaturas (nuevo)"),
]

LOG_MAX_AGE_DAYS = 30

# Patrones que indican que un archivo está probablemente en uso ahora mismo:
# no se deben ofrecer para borrar, aunque estén en una carpeta de caché/temporales.
EXTENSIONES_ACTIVAS = {".lock", ".pid", ".sock", ".swp"}
ANTIGUEDAD_MINIMA_SEGUNDOS = 120  # ignora archivos modificados hace menos de 2 min


def _es_archivo_activo(fpath, mtime):
    if fpath.suffix.lower() in EXTENSIONES_ACTIVAS:
        return True
    if (time.time() - mtime) < ANTIGUEDAD_MINIMA_SEGUNDOS:
        return True
    return False


def _dir_size_and_files(path):
    total = 0
    files = []
    excluidos = 0
    for dirpath, _, filenames in os.walk(path):
        for fname in filenames:
            fpath = Path(dirpath) / fname
            try:
                stat = fpath.stat()
            except (OSError, PermissionError):
                continue
            if _es_archivo_activo(fpath, stat.st_mtime):
                excluidos += 1
                continue
            total += stat.st_size
            files.append(str(fpath))
    return total, files, excluidos


def find_junk():
    """Devuelve una lista de categorías basura con tamaño total y archivos."""
    results = []
    for raw_path, label in JUNK_LOCATIONS:
        path = Path(raw_path).expanduser()
        if not path.exists():
            continue
        size, files, excluidos = _dir_size_and_files(path)
        if size > 0:
            results.append({
                "categoria": label,
                "ruta": str(path),
                "tamano_bytes": size,
                "num_archivos": len(files),
                "archivos": files,
                "excluidos_en_uso": excluidos,
            })

    # Logs antiguos en /var/log (requiere permisos; se ignoran errores)
    log_path = Path("/var/log")
    if log_path.exists():
        old_logs = []
        cutoff = time.time() - LOG_MAX_AGE_DAYS * 86400
        for dirpath, _, filenames in os.walk(log_path):
            for fname in filenames:
                fpath = Path(dirpath) / fname
                try:
                    stat = fpath.stat()
                except (OSError, PermissionError):
                    continue
                if stat.st_mtime < cutoff:
                    old_logs.append(str(fpath))
        if old_logs:
            results.append({
                "categoria": f"Logs con más de {LOG_MAX_AGE_DAYS} días",
                "ruta": str(log_path),
                "tamano_bytes": sum(
                    Path(f).stat().st_size for f in old_logs if Path(f).exists()
                ),
                "num_archivos": len(old_logs),
                "archivos": old_logs,
                "excluidos_en_uso": 0,
            })

    return results


def eliminar_archivos(lista_rutas):
    """Elimina únicamente los archivos pasados explícitamente. Devuelve (ok, error)."""
    borrados, errores = 0, []
    for ruta in lista_rutas:
        p = Path(ruta)
        try:
            if p.is_file() or p.is_symlink():
                p.unlink()
                borrados += 1
        except (OSError, PermissionError) as e:
            errores.append(f"{ruta}: {e}")
    return borrados, errores


def human_size(num_bytes):
    for unit in ["B", "KB", "MB", "GB", "TB"]:
        if num_bytes < 1024:
            return f"{num_bytes:.1f} {unit}"
        num_bytes /= 1024
    return f"{num_bytes:.1f} PB"
