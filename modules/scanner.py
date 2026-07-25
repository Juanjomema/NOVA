"""
scanner.py
Escanea el sistema: paquetes instalados (predeterminados/sistema y de usuario)
y archivos en directorios habituales, guardando un inventario en JSON.
"""

import json
import os
import shutil
import subprocess
import time
from pathlib import Path

INVENTORY_PATH = Path.home() / ".sysmanager" / "inventory.json"


def _run(cmd):
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        return out.stdout.strip()
    except Exception:
        return ""


def scan_dpkg_packages():
    """Lista paquetes instalados vía dpkg (Debian/Ubuntu) con su descripción corta."""
    packages = []
    if shutil.which("dpkg-query"):
        raw = _run([
            "dpkg-query", "-W",
            "-f=${Package}\t${Version}\t${Priority}\t${Status}\n"
        ])
        for line in raw.splitlines():
            parts = line.split("\t")
            if len(parts) < 4 or "installed" not in parts[3]:
                continue
            name, version, priority = parts[0], parts[1], parts[2]
            # priority "required"/"important"/"standard" ~ viene con el sistema
            origin = "sistema" if priority in ("required", "important", "standard") else "usuario"
            packages.append({
                "nombre": name,
                "version": version,
                "origen": origin,
                "gestor": "apt/dpkg",
            })
    return packages


def scan_snap_packages():
    packages = []
    if shutil.which("snap"):
        raw = _run(["snap", "list"])
        lines = raw.splitlines()[1:]  # salta cabecera
        for line in lines:
            cols = line.split()
            if not cols:
                continue
            packages.append({
                "nombre": cols[0],
                "version": cols[1] if len(cols) > 1 else "",
                "origen": "usuario",
                "gestor": "snap",
            })
    return packages


def scan_flatpak_packages():
    packages = []
    if shutil.which("flatpak"):
        raw = _run(["flatpak", "list", "--columns=name,application,version"])
        for line in raw.splitlines():
            cols = line.split("\t")
            if not cols or not cols[0]:
                continue
            packages.append({
                "nombre": cols[0],
                "version": cols[2] if len(cols) > 2 else "",
                "origen": "usuario",
                "gestor": "flatpak",
            })
    return packages


def scan_directory(root, max_depth=6, skip_dirs=None):
    """Recorre un directorio y devuelve metadatos de cada archivo encontrado."""
    skip_dirs = skip_dirs or {".git", "node_modules", "__pycache__"}
    root = Path(root).expanduser()
    files = []
    if not root.exists():
        return files

    root_depth = len(root.parts)
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in skip_dirs and not d.startswith(".cache")]
        depth = len(Path(dirpath).parts) - root_depth
        if depth >= max_depth:
            dirnames[:] = []
            continue
        for fname in filenames:
            fpath = Path(dirpath) / fname
            try:
                stat = fpath.stat()
            except (OSError, PermissionError):
                continue
            files.append({
                "ruta": str(fpath),
                "tamano_bytes": stat.st_size,
                "modificado": time.strftime("%Y-%m-%d %H:%M", time.localtime(stat.st_mtime)),
                "extension": fpath.suffix.lower(),
            })
    return files


def build_inventory(user_dirs=None):
    """Construye el inventario completo: paquetes + archivos de usuario."""
    user_dirs = user_dirs or [
        str(Path.home() / "Descargas"),
        str(Path.home() / "Downloads"),
        str(Path.home() / "Escritorio"),
        str(Path.home() / "Desktop"),
        str(Path.home() / "Documentos"),
        str(Path.home() / "Documents"),
    ]

    inventory = {
        "generado": time.strftime("%Y-%m-%d %H:%M:%S"),
        "paquetes": scan_dpkg_packages() + scan_snap_packages() + scan_flatpak_packages(),
        "archivos": [],
    }

    for d in user_dirs:
        inventory["archivos"].extend(scan_directory(d))

    INVENTORY_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(INVENTORY_PATH, "w", encoding="utf-8") as f:
        json.dump(inventory, f, ensure_ascii=False, indent=2)

    return inventory


def load_inventory():
    if INVENTORY_PATH.exists():
        with open(INVENTORY_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    return None
