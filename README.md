# NOVA (SysManager)

Herramienta de línea de comandos con portada moderna para **analizar y
gestionar tu sistema Linux**: escanea archivos y paquetes instalados,
organiza tus carpetas, detecta y elimina archivos basura y duplicados,
diagnostica el rendimiento real antes de sugerir optimizaciones, y te deja
lanzar cualquier aplicación instalada, todo desde un único menú.

> ⚠️ Pensada y probada en distribuciones basadas en Debian/Ubuntu (usa
> `apt`, `dpkg`, opcionalmente `snap` y `flatpak`). Las acciones que borran
> o modifican archivos **siempre piden confirmación explícita**, y los
> borrados van primero a una papelera propia (`~/.sysmanager/papelera`)
> para poder deshacerlos.

## Funciones

1. **Escanear y visualizar** — inventario de paquetes de sistema vs. usuario
   (apt/dpkg, snap, flatpak) y de archivos en tus carpetas habituales, con
   búsqueda por nombre y ranking de los archivos más grandes.
2. **Organizar archivos** — detecta automáticamente qué carpetas tienen
   muchos archivos sueltos, genera un plan por categoría (Documentos,
   Imágenes, Video...) y **nunca sobrescribe** un archivo existente: renombra
   con `(1)`, `(2)`... si hay colisión.
3. **Analizar archivos basura** — caché, papelera, temporales y logs
   antiguos, ignorando automáticamente archivos que parecen estar en uso
   ahora mismo (modificados hace menos de 2 minutos, `.lock`, `.pid`...).
4. **Eliminar archivos basura** — mueve lo elegido a una papelera propia
   (no borrado permanente inmediato) y queda registrado para poder
   deshacerlo.
5. **Buscar y eliminar duplicados** — compara por tamaño y hash SHA-256,
   conserva automáticamente la copia más antigua de cada grupo y manda el
   resto a la papelera.
6. **Optimizar rendimiento** — diagnostica CPU, memoria, disco, tamaño del
   journal de systemd y revisiones de snap antiguas, y solo sugiere lo que
   realmente aplica a tu situación actual (no una lista fija).
7. **Ejecutar aplicaciones** — lista las apps instaladas (`.desktop`),
   recuerda las que más usas desde la herramienta, y permite ejecutar un
   comando personalizado para usuarios avanzados.
8. **Deshacer la última acción** — revierte el último borrado u
   organización (mueve los archivos de vuelta a su sitio original).
9. **Generar informe de la sesión** — exporta un HTML con diseño moderno
   (tema oscuro, tarjetas) resumiendo espacio liberado, archivos organizados
   y optimizaciones aplicadas.

## Uso

```bash
git clone <tu-repo>
cd sysmanager
python3 main.py
```

No requiere dependencias externas: usa solo la librería estándar de Python 3.

## Estructura

```
sysmanager/
├── main.py                 # Menú interactivo + portada
├── modules/
│   ├── banner.py             # Portada con arte de texto y degradado de color
│   ├── scanner.py            # Escaneo de paquetes y archivos
│   ├── organizer.py           # Organización automática (sin colisiones)
│   ├── junk_cleaner.py        # Detección de archivos basura (evita los activos)
│   ├── duplicates.py          # Detección de duplicados por hash
│   ├── perf.py                # Diagnóstico real de CPU/memoria/disco/journal
│   ├── optimizer.py           # Catálogo de acciones de optimización
│   ├── launcher.py            # Listado/ejecución de apps + comandos propios
│   ├── backup.py              # Papelera propia y "deshacer"
│   └── report.py              # Informe HTML de la sesión
└── README.md
```

## Seguridad

- Ninguna acción destructiva se realiza sin confirmación explícita en el
  momento.
- Los borrados (basura y duplicados) van a `~/.sysmanager/papelera` antes de
  desaparecer de verdad, y quedan en `~/.sysmanager/acciones.json` para
  poder deshacerlos con la opción 8.
- Los archivos que parecen estar en uso (recién modificados, `.lock`,
  `.pid`, `.sock`) se excluyen automáticamente del análisis de basura.
- El organizador nunca sobrescribe: si el nombre de destino ya existe,
  renombra el archivo entrante.

## Licencia

MIT
