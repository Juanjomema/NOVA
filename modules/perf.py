"""
perf.py
Diagnóstico real del sistema (CPU, memoria, disco, tamaño del journal, snaps
con revisiones antiguas) usando solo /proc y la librería estándar, para poder
filtrar las sugerencias de optimizer.py y mostrar solo lo que aplica de verdad.
"""

import os
import re
import shutil
import subprocess
from pathlib import Path


def _run(cmd):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=15).stdout
    except Exception:
        return ""


def cpu_load_percent():
    """Aproxima el % de uso de CPU a partir de la carga media (load average) y nº de núcleos."""
    try:
        load1, _, _ = os.getloadavg()
        cores = os.cpu_count() or 1
        return round(min(load1 / cores, 1.0) * 100, 1)
    except (OSError, AttributeError):
        return None


def memory_percent():
    meminfo_path = Path("/proc/meminfo")
    if not meminfo_path.exists():
        return None
    data = {}
    for line in meminfo_path.read_text().splitlines():
        m = re.match(r"(\w+):\s+(\d+)", line)
        if m:
            data[m.group(1)] = int(m.group(2))
    total = data.get("MemTotal")
    available = data.get("MemAvailable")
    if not total or available is None:
        return None
    used_pct = round((1 - available / total) * 100, 1)
    return used_pct


def disk_percent(path="/"):
    try:
        usage = shutil.disk_usage(path)
        return round(usage.used / usage.total * 100, 1)
    except OSError:
        return None


def journal_size_mb():
    out = _run(["journalctl", "--disk-usage"])
    m = re.search(r"([\d.]+)\s*([KMG])", out)
    if not m:
        return 0
    value, unit = float(m.group(1)), m.group(2)
    factor = {"K": 1 / 1024, "M": 1, "G": 1024}[unit]
    return round(value * factor, 1)


def snap_extra_revisions():
    """Cuenta revisiones de snaps 'disabled' (antiguas) que se podrían liberar."""
    out = _run(["snap", "list", "--all"])
    return out.count(" disabled")


def get_stats():
    return {
        "cpu_pct": cpu_load_percent(),
        "mem_pct": memory_percent(),
        "disk_pct": disk_percent(),
        "journal_mb": journal_size_mb(),
        "snap_revisiones_extra": snap_extra_revisions(),
    }


def relevant_suggestion_ids(stats):
    """Decide qué IDs de optimizer.SUGGESTIONS tienen sentido según el diagnóstico."""
    ids = []
    if stats["disk_pct"] is not None and stats["disk_pct"] >= 70:
        ids += ["autoremove", "apt_clean", "trash_empty"]
    if stats["journal_mb"] and stats["journal_mb"] >= 100:
        ids.append("journal_vacuum")
    if stats["snap_revisiones_extra"]:
        ids.append("snap_clean")
    # Si el disco está muy ajustado, todo suma aunque no cumpla el umbral individual
    if stats["disk_pct"] is not None and stats["disk_pct"] >= 90:
        ids = ["autoremove", "apt_clean", "journal_vacuum", "snap_clean", "trash_empty"]
    # sin duplicados y manteniendo orden
    return list(dict.fromkeys(ids))
