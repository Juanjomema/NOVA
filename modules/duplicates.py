"""
duplicates.py
Detecta archivos duplicados (mismo contenido) dentro de una o varias carpetas,
comparando primero por tamaño (rápido) y luego por hash SHA-256 (fiable).
"""

import hashlib
from collections import defaultdict
from pathlib import Path

CHUNK_SIZE = 1024 * 1024  # 1 MB


def _hash_file(path):
    h = hashlib.sha256()
    try:
        with open(path, "rb") as f:
            while chunk := f.read(CHUNK_SIZE):
                h.update(chunk)
        return h.hexdigest()
    except (OSError, PermissionError):
        return None


def find_duplicates(directories):
    """Devuelve una lista de grupos de duplicados:
    [{'tamano_bytes': N, 'archivos': [ruta1, ruta2, ...]}, ...]
    Cada grupo tiene 2+ archivos idénticos; el primero de la lista es el
    'original' sugerido (el más antiguo) y el resto son candidatos a borrar.
    """
    by_size = defaultdict(list)

    for d in directories:
        root = Path(d).expanduser()
        if not root.exists():
            continue
        for path in root.rglob("*"):
            if path.is_file():
                try:
                    size = path.stat().st_size
                except (OSError, PermissionError):
                    continue
                if size > 0:  # ignora archivos vacíos, no merece la pena comparar
                    by_size[size].append(path)

    grupos = []
    for size, paths in by_size.items():
        if len(paths) < 2:
            continue
        by_hash = defaultdict(list)
        for p in paths:
            h = _hash_file(p)
            if h:
                by_hash[h].append(p)
        for h, dup_paths in by_hash.items():
            if len(dup_paths) < 2:
                continue
            dup_paths.sort(key=lambda p: p.stat().st_mtime)  # el más antiguo primero
            grupos.append({
                "tamano_bytes": size,
                "archivos": [str(p) for p in dup_paths],
            })

    grupos.sort(key=lambda g: g["tamano_bytes"] * (len(g["archivos"]) - 1), reverse=True)
    return grupos


def espacio_recuperable(grupos):
    """Espacio que se liberaría si se borran todas las copias menos la original de cada grupo."""
    return sum(g["tamano_bytes"] * (len(g["archivos"]) - 1) for g in grupos)
