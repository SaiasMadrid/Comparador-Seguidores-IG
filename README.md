# Comparador-Seguidores-IG
Comparador de seguidores y seguidos en Instagram. Haciendo uso de las herramientas de exportacion proveida por la misma aplicación.
Información retornada:
- A quién sigues que no te sigue
- Quién te sigue y tú no sigues
- Seguidores mutuos

## Indicaciones de Uso
Clonar el repositorio 
```bash
git clone https://github.com/SaiasMadrid/Comparador-Seguidores-IG.git
```
O puede usar Code → Descargar ZIP, y descomprimirlo en su ubicacion de preferencia.


### Requisitos previos:
- Python 3.9 o superior
- Solo para la interfaz gráfica: Tkinter y un entorno de escritorio

### Para el Tkinter:
- Windows / macOS (python.org): Incluido en el instalador (opción "tcl/tk and IDLE")
- macOS (Homebrew):	brew install python-tk
- Ubuntu / Debian:	sudo apt install python3-tk
- Fedora:	sudo dnf install python3-tkinter

## Uso 
1. Exporta tus datos de Instagram
- Entra al Centro de cuentas (Accounts Center) de Instagram.
- Busca la opción para exportar o descargar tu información.
- Selecciona los datos de seguidores y seguidos.
- Elige formato JSON (no HTML) y como rango de fechas todo el historial.
- Cuando este lista, descarga el archivo .zip y descomprimelo en una carpeta facil de ubicar.

Los archivos suelen estar en connections/followers_and_following/:
- followers_1.json
- following.json

Idealmente, tener estos archivos en la misma carpeta que este programa.

2. Ejecuta el programa

<i>En macOS y Linux usa python3 en lugar de python</i>

### Con interfaz gráfica (recomendado)
```bash
python comparador_instagram.py
```
### Con línea de comandos (necesario tener los archivos en la misma carpeta del programa)
```bash
python comparador_instagram.py --followers followers_1.json followers_2.json --following following.json
```

## Resultados
- no_me_siguen.csv:	Los sigues, pero no te siguen
- no_los_sigo.csv:	Te siguen, pero no los sigues
- mutuos.csv:	Se siguen mutuamente
- comparacion.csv:	Todas las cuentas con su categoría
- auditoria.json:	Resumen, estadísticas y advertencias

## Limitaciones
- Los resultados reflejan el momento de la exportación, no el estado actual.
- No puede verificar que los archivos sean de la misma cuenta o exportación.
- Si Instagram cambia el formato de la exportación, el programa puede dejar de funcionar.
- Toma en cuenta cuentas deshabilitadas/eliminadas.

## Uso de IA
El programa fue desarrollado con apoyo de IA, principalmente en la interfaz grafica (GUI) y creación de archivos (comparacion.csv y auditoria.csv).
