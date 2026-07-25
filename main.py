#!/usr/bin/env python3
"""
NOVA (SysManager) — panel de control de tu sistema Linux

Funciones:
  1. Escanear y visualizar (buscar, ordenar por tamaño, ver los más grandes)
  2. Organizar archivos automáticamente (detecta carpetas desordenadas)
  3. Analizar archivos basura (evita archivos en uso)
  4. Eliminar archivos basura (con papelera propia y confirmación)
  5. Buscar y eliminar duplicados
  6. Optimizar rendimiento (diagnóstico real antes de sugerir)
  7. Ejecutar una aplicación instalada (o un comando personalizado)
  8. Deshacer la última acción
  9. Generar informe de la sesión

Uso:
    python3 main.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from modules import (
    scanner, organizer, junk_cleaner, optimizer,
    launcher, banner, backup, duplicates, perf, report,
)

NOMBRE = "NOVA"

# Estado acumulado de la sesión, para el informe final
session = {
    "espacio_basura_liberado": 0,
    "espacio_duplicados_liberado": 0,
    "archivos_organizados": 0,
    "duplicados_eliminados": 0,
    "optimizaciones_aplicadas": [],
    "notas": [],
}


def pause():
    input("\nPulsa Enter para continuar...")


def menu_principal():
    banner.print_banner(NOMBRE, "Panel de control de tu sistema Linux")
    while True:
        print("\n" + "─" * 50)
        print(f" {NOMBRE} — Menú principal")
        print("─" * 50)
        print("1. Escanear y visualizar archivos/paquetes")
        print("2. Organizar archivos automáticamente")
        print("3. Analizar archivos basura")
        print("4. Eliminar archivos basura")
        print("5. Buscar y eliminar duplicados")
        print("6. Optimizar rendimiento")
        print("7. Ejecutar una aplicación o comando")
        print("8. Deshacer la última acción")
        print("9. Generar informe de la sesión")
        print("0. Salir")
        opcion = input("\nElige una opción: ").strip()

        acciones = {
            "1": accion_escanear, "2": accion_organizar, "3": accion_analizar_basura,
            "4": accion_eliminar_basura, "5": accion_duplicados, "6": accion_optimizar,
            "7": accion_lanzar_app, "8": accion_deshacer, "9": accion_informe,
        }
        if opcion == "0":
            print(f"Hasta luego. Gracias por usar {NOMBRE}.")
            break
        elif opcion in acciones:
            acciones[opcion]()
        else:
            print("Opción no válida.")


# ---------- 1. Escanear / visualizar ----------
def accion_escanear():
    print("\nEscaneando el sistema (paquetes y carpetas de usuario)...")
    inv = scanner.build_inventory()
    paquetes = inv["paquetes"]
    archivos = inv["archivos"]

    sistema = [p for p in paquetes if p["origen"] == "sistema"]
    usuario = [p for p in paquetes if p["origen"] == "usuario"]

    print(f"\nPaquetes de sistema (predeterminados): {len(sistema)}")
    print(f"Paquetes instalados por el usuario: {len(usuario)}")
    print(f"Archivos indexados en carpetas de usuario: {len(archivos)}")

    print("\na) Ver listado de paquetes de usuario")
    print("b) Buscar un archivo por nombre")
    print("c) Ver los 15 archivos más grandes")
    print("Enter) Volver")
    sub = input("> ").strip().lower()

    if sub == "a":
        for p in usuario[:200]:
            print(f"  - {p['nombre']} ({p['version']}) [{p['gestor']}]")
        if len(usuario) > 200:
            print(f"  ... y {len(usuario) - 200} más (ver {scanner.INVENTORY_PATH})")
    elif sub == "b":
        termino = input("Texto a buscar: ").strip().lower()
        coincidencias = [a for a in archivos if termino in a["ruta"].lower()]
        print(f"\n{len(coincidencias)} coincidencias:")
        for a in coincidencias[:50]:
            print(f"  {a['ruta']}  ({junk_cleaner.human_size(a['tamano_bytes'])})")
    elif sub == "c":
        mayores = sorted(archivos, key=lambda a: a["tamano_bytes"], reverse=True)[:15]
        print("\nArchivos más grandes encontrados:")
        for a in mayores:
            print(f"  {junk_cleaner.human_size(a['tamano_bytes']):>10}  {a['ruta']}")

    print(f"\nInventario completo guardado en: {scanner.INVENTORY_PATH}")
    pause()


# ---------- 2. Organizar ----------
def accion_organizar():
    desordenadas = organizer.carpetas_desordenadas()
    if desordenadas:
        print("\nCarpetas con muchos archivos sueltos detectadas:")
        for i, d in enumerate(desordenadas, 1):
            print(f"  {i}. {d['ruta']} ({d['num_archivos']} archivos sueltos)")
        print("  0. Escribir otra ruta")
        sel = input("\nElige una carpeta a organizar: ").strip()
        if sel.isdigit() and 1 <= int(sel) <= len(desordenadas):
            ruta = desordenadas[int(sel) - 1]["ruta"]
        else:
            ruta = input("Carpeta a organizar (ej. ~/Descargas): ").strip() or "~/Descargas"
    else:
        print("\nNo se han detectado carpetas especialmente desordenadas.")
        ruta = input("Carpeta a organizar (ej. ~/Descargas): ").strip() or "~/Descargas"

    plan = organizer.plan_organization(ruta)
    if not plan:
        print("No hay archivos que organizar en esa carpeta (o no existe).")
        pause()
        return

    print(f"\nSe moverían {len(plan)} archivos, por ejemplo:")
    for entry in plan[:15]:
        print(f"  {entry['origen']}  ->  {entry['destino']}")
    if len(plan) > 15:
        print(f"  ... y {len(plan) - 15} más")
    print("\n(Los nombres que ya existan en destino se renombrarán automáticamente, nunca se sobrescriben)")

    confirmar = input("\n¿Aplicar esta organización? (s/n): ")
    if confirmar.lower() == "s":
        movidos = organizer.apply_plan(plan)
        backup.record_move(plan)
        session["archivos_organizados"] += movidos
        session["notas"].append(f"Organizados {movidos} archivos en {ruta}")
        print(f"Listo: {movidos} archivos movidos. (Puedes deshacerlo con la opción 8)")
    else:
        print("Organización cancelada. No se movió nada.")
    pause()


# ---------- 3. Analizar basura ----------
def accion_analizar_basura():
    print("\nBuscando archivos basura (caché, temporales, papelera, logs antiguos)...")
    junk = junk_cleaner.find_junk()
    if not junk:
        print("No se ha encontrado basura significativa.")
        pause()
        return

    total = sum(j["tamano_bytes"] for j in junk)
    excluidos = sum(j.get("excluidos_en_uso", 0) for j in junk)
    print(f"\nTotal recuperable: {junk_cleaner.human_size(total)}\n")
    for j in junk:
        print(f"  - {j['categoria']}: {junk_cleaner.human_size(j['tamano_bytes'])} "
              f"({j['num_archivos']} archivos) — {j['ruta']}")
    if excluidos:
        print(f"\n({excluidos} archivos ignorados por parecer en uso ahora mismo — no se tocan)")
    pause()


# ---------- 4. Eliminar basura ----------
def accion_eliminar_basura():
    junk = junk_cleaner.find_junk()
    if not junk:
        print("\nNo hay basura detectada. Ejecuta primero el análisis (opción 3).")
        pause()
        return

    print("\nCategorías de basura encontradas:")
    for i, j in enumerate(junk, 1):
        print(f"  {i}. {j['categoria']} — {junk_cleaner.human_size(j['tamano_bytes'])} "
              f"({j['num_archivos']} archivos)")

    seleccion = input(
        "\nIntroduce los números a eliminar separados por coma (o 'todos'): "
    ).strip()
    if seleccion.lower() == "todos":
        elegidas = junk
    else:
        try:
            idxs = [int(x) - 1 for x in seleccion.split(",") if x.strip()]
            elegidas = [junk[i] for i in idxs if 0 <= i < len(junk)]
        except ValueError:
            print("Selección no válida.")
            pause()
            return

    if not elegidas:
        print("Nada seleccionado.")
        pause()
        return

    total = sum(j["tamano_bytes"] for j in elegidas)
    confirmar = input(
        f"\nSe moverán a la papelera de {NOMBRE} {sum(j['num_archivos'] for j in elegidas)} archivos "
        f"({junk_cleaner.human_size(total)}). Podrás deshacerlo después con la opción 8. ¿Confirmas? (s/n): "
    )
    if confirmar.lower() != "s":
        print("Cancelado.")
        pause()
        return

    todas_rutas = [f for j in elegidas for f in j["archivos"]]
    borrados, errores = backup.soft_delete(todas_rutas)
    session["espacio_basura_liberado"] += total
    session["notas"].append(f"Basura eliminada: {junk_cleaner.human_size(total)} ({borrados} archivos)")
    print(f"\nMovidos a la papelera: {borrados} archivos.")
    if errores:
        print(f"Errores ({len(errores)}), por ejemplo:")
        for e in errores[:10]:
            print(f"  - {e}")
    pause()


# ---------- 5. Duplicados ----------
def accion_duplicados():
    carpetas = input(
        "\nCarpetas donde buscar duplicados, separadas por coma "
        "(Enter para usar Descargas/Documentos/Escritorio): "
    ).strip()
    if carpetas:
        dirs = [c.strip() for c in carpetas.split(",")]
    else:
        dirs = ["~/Descargas", "~/Downloads", "~/Documentos", "~/Documents",
                "~/Escritorio", "~/Desktop"]

    print("\nBuscando duplicados (esto puede tardar según el tamaño de las carpetas)...")
    grupos = duplicates.find_duplicates(dirs)
    if not grupos:
        print("No se han encontrado archivos duplicados.")
        pause()
        return

    recuperable = duplicates.espacio_recuperable(grupos)
    print(f"\n{len(grupos)} grupos de duplicados. Espacio recuperable: {junk_cleaner.human_size(recuperable)}\n")
    for i, g in enumerate(grupos[:20], 1):
        print(f"  {i}. {junk_cleaner.human_size(g['tamano_bytes'])} x {len(g['archivos']) - 1} copias de más")
        print(f"     Original (se conserva): {g['archivos'][0]}")
        for dup in g["archivos"][1:]:
            print(f"     Copia: {dup}")

    seleccion = input(
        "\nIntroduce los números de grupo a limpiar (copias -> papelera), separados por coma, o 'todos': "
    ).strip()
    if seleccion.lower() == "todos":
        elegidos = grupos
    else:
        try:
            idxs = [int(x) - 1 for x in seleccion.split(",") if x.strip()]
            elegidos = [grupos[i] for i in idxs if 0 <= i < len(grupos)]
        except ValueError:
            print("Selección no válida.")
            pause()
            return

    if not elegidos:
        print("Nada seleccionado.")
        pause()
        return

    a_borrar = [f for g in elegidos for f in g["archivos"][1:]]  # conserva el primero de cada grupo
    espacio = sum(g["tamano_bytes"] * (len(g["archivos"]) - 1) for g in elegidos)
    confirmar = input(
        f"\nSe moverán {len(a_borrar)} copias duplicadas a la papelera "
        f"({junk_cleaner.human_size(espacio)}). ¿Confirmas? (s/n): "
    )
    if confirmar.lower() != "s":
        print("Cancelado.")
        pause()
        return

    borrados, errores = backup.soft_delete(a_borrar)
    session["espacio_duplicados_liberado"] += espacio
    session["duplicados_eliminados"] += borrados
    session["notas"].append(f"{borrados} duplicados eliminados ({junk_cleaner.human_size(espacio)})")
    print(f"\nMovidas a la papelera: {borrados} copias duplicadas.")
    if errores:
        print(f"Errores: {len(errores)}")
    pause()


# ---------- 6. Optimizar ----------
def accion_optimizar():
    print("\nDiagnosticando el sistema...")
    stats = perf.get_stats()
    print(f"\n  CPU (carga media):  {stats['cpu_pct']}%" if stats['cpu_pct'] is not None else "  CPU: no disponible")
    print(f"  Memoria en uso:     {stats['mem_pct']}%" if stats['mem_pct'] is not None else "  Memoria: no disponible")
    print(f"  Disco en uso (/):   {stats['disk_pct']}%" if stats['disk_pct'] is not None else "  Disco: no disponible")
    print(f"  Journal de systemd: {stats['journal_mb']} MB")
    print(f"  Revisiones snap antiguas: {stats['snap_revisiones_extra']}")

    relevantes_ids = perf.relevant_suggestion_ids(stats)
    todas = optimizer.available_suggestions()

    if not relevantes_ids:
        print("\nSegún el diagnóstico, tu sistema no necesita optimizaciones ahora mismo.")
        ver_todas = input("¿Quieres ver igualmente todas las sugerencias disponibles? (s/n): ")
        sugerencias = todas if ver_todas.lower() == "s" else []
    else:
        sugerencias = [s for s in todas if s["id"] in relevantes_ids]
        print("\nSegún tu sistema, estas optimizaciones tienen sentido ahora:")

    if not sugerencias:
        pause()
        return

    for i, s in enumerate(sugerencias, 1):
        print(f"  {i}. {s['titulo']}")

    seleccion = input(
        "\nIntroduce los números a aplicar separados por coma (o 'ninguna'): "
    ).strip()
    if seleccion.lower() in ("", "ninguna"):
        print("No se aplicó ninguna optimización.")
        pause()
        return

    try:
        idxs = [int(x) - 1 for x in seleccion.split(",") if x.strip()]
        elegidas = [sugerencias[i] for i in idxs if 0 <= i < len(sugerencias)]
    except ValueError:
        print("Selección no válida.")
        pause()
        return

    for s in elegidas:
        confirmar = input(f"\n¿Ejecutar '{s['titulo']}'? (s/n): ")
        if confirmar.lower() != "s":
            print("Omitida.")
            continue
        ok, salida = optimizer.run_suggestion(s)
        estado = "OK" if ok else "ERROR"
        print(f"[{estado}] {s['titulo']}")
        if salida:
            print(salida[:500])
        if ok:
            session["optimizaciones_aplicadas"].append(s["titulo"])
    pause()


# ---------- 7. Lanzar aplicación / comando ----------
def accion_lanzar_app():
    mas_usadas = launcher.apps_mas_usadas()
    if mas_usadas:
        print("\nMás usadas desde aquí:")
        for nombre, veces in mas_usadas:
            print(f"  ★ {nombre} ({veces} veces)")

    apps = launcher.list_applications()
    print(f"\n{len(apps)} aplicaciones encontradas.")
    print("Escribe parte del nombre para filtrar, o 'cmd' para ejecutar un comando personalizado (Enter para ver todas):")
    filtro = input("> ").strip()

    if filtro.lower() == "cmd":
        comando = input("Comando a ejecutar (con tus permisos actuales, sin sudo automático): ").strip()
        if not comando:
            return
        ok, salida = launcher.run_custom_command(comando)
        print(f"\n[{'OK' if ok else 'ERROR'}]")
        if salida:
            print(salida[:1000])
        pause()
        return

    filtradas = [a for a in apps if filtro.lower() in a["nombre"].lower()] if filtro else apps
    for i, a in enumerate(filtradas[:40], 1):
        print(f"  {i}. {a['nombre']}")
    if not filtradas:
        print("Sin resultados.")
        pause()
        return

    seleccion = input("\nNúmero de la app a ejecutar (Enter para cancelar): ").strip()
    if not seleccion:
        return
    try:
        app = filtradas[int(seleccion) - 1]
    except (ValueError, IndexError):
        print("Selección no válida.")
        pause()
        return

    ok, msg = launcher.launch_application(app["exec"], nombre=app["nombre"])
    print(msg)
    pause()


# ---------- 8. Deshacer ----------
def accion_deshacer():
    ultima = backup.last_action()
    if not ultima:
        print("\nNo hay ninguna acción registrada para deshacer.")
        pause()
        return

    print(f"\nÚltima acción: {ultima['accion']} — {ultima['timestamp']} "
          f"({len(ultima['items'])} archivos)")
    confirmar = input("¿Deshacer esta acción? (s/n): ")
    if confirmar.lower() != "s":
        print("Cancelado.")
        pause()
        return

    ok, msg = backup.undo_last()
    print(msg)
    session["notas"].append(msg)
    pause()


# ---------- 9. Informe ----------
def accion_informe():
    ruta = report.generar_informe(session)
    print(f"\nInforme generado en: {ruta}")
    print("Ábrelo con tu navegador para verlo con el diseño completo.")
    pause()


if __name__ == "__main__":
    try:
        menu_principal()
    except KeyboardInterrupt:
        print("\nSaliendo...")
