"""
organizer.py
Organiza archivos de un directorio en subcarpetas según su categoría
(documentos, imágenes, video, audio, comprimidos, instaladores, otros).
Nunca mueve nada sin que el usuario lo confirme antes.
"""

import shutil
from pathlib import Path

CATEGORIES = {
    "Documentos": {".pdf", ".doc", ".docx", ".odt", ".txt", ".md", ".xls", ".xlsx", ".ppt", ".pptx", ".csv"},
    "Imagenes": {".jpg", ".jpeg", ".png", ".gif", ".svg", ".webp", ".bmp", ".tiff"},
    "Video": {".mp4", ".mkv", ".avi", ".mov", ".webm"},
    "Audio": {".mp3", ".wav", ".flac", ".ogg", ".m4a"},
    "Comprimidos": {".zip", ".tar", ".gz", ".rar", ".7z", ".xz"},
    "Instaladores": {".deb", ".rpm", ".AppImage", ".run", ".sh"},
    "Codigo": {".py", ".js", ".ts", ".c", ".cpp", ".java", ".go", ".rs", ".json", ".yml", ".yaml"},
}


def _category_for(ext):
    ext = ext.lower()
    for cat, exts in CATEGORIES.items():
        if ext in exts:
            return cat
    return "Otros"


def _ruta_sin_colision(dest):
    """Si 'dest' ya existe, añade (1), (2)... hasta encontrar un nombre libre."""
    if not dest.exists():
        return dest
    stem, suffix, parent = dest.stem, dest.suffix, dest.parent
    contador = 1
    while True:
        candidato = parent / f"{stem} ({contador}){suffix}"
        if not candidato.exists():
            return candidato
        contador += 1


def plan_organization(directory):
    """Devuelve un plan de movimientos sin mover nada todavía. Evita sobrescribir
    archivos ya existentes en el destino renombrando automáticamente."""
    directory = Path(directory).expanduser()
    plan = []
    if not directory.exists():
        return plan

    destinos_previstos = set()
    for item in sorted(directory.iterdir()):
        if item.is_file():
            dest_folder = directory / _category_for(item.suffix)
            dest = dest_folder / item.name
            # comprueba colisión tanto en disco como con otros movimientos ya planeados
            while dest.exists() or str(dest) in destinos_previstos:
                dest = _ruta_sin_colision(dest)
            destinos_previstos.add(str(dest))
            plan.append({"origen": str(item), "destino": str(dest)})
    return plan


def apply_plan(plan):
    """Ejecuta el plan de organización (mover archivos). Devuelve nº de archivos movidos."""
    moved = 0
    for entry in plan:
        src = Path(entry["origen"])
        dst = Path(entry["destino"])
        if not src.exists():
            continue
        dst.parent.mkdir(parents=True, exist_ok=True)
        try:
            shutil.move(str(src), str(dst))
            moved += 1
        except (OSError, shutil.Error):
            continue
    return moved


def carpetas_desordenadas(candidatas=None, umbral_archivos=15):
    """Revisa carpetas habituales del usuario y devuelve las que tienen muchos
    archivos sueltos en su raíz (sin organizar en subcarpetas)."""
    candidatas = candidatas or [
        "~/Descargas", "~/Downloads", "~/Escritorio", "~/Desktop",
        "~/Documentos", "~/Documents",
    ]
    resultado = []
    vistas = set()
    for raw in candidatas:
        d = Path(raw).expanduser()
        if not d.exists() or str(d) in vistas:
            continue
        vistas.add(str(d))
        try:
            archivos_sueltos = [f for f in d.iterdir() if f.is_file()]
        except (OSError, PermissionError):
            continue
        if len(archivos_sueltos) >= umbral_archivos:
            resultado.append({"ruta": str(d), "num_archivos": len(archivos_sueltos)})
    return resultado
