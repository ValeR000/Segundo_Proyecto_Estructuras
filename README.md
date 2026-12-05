# Configuración del entorno

Estas instrucciones preparan el proyecto en Windows usando PowerShell.

## Requisitos

- Python 3.10 o posterior. El código usa `match/case`, disponible desde Python 3.10.
- Se recomienda Python 3.14.3, versión usada en el entorno de desarrollo actual.
- El lanzador `py` de Windows facilita elegir la versión instalada.

## Crear el entorno virtual

Abre PowerShell en la carpeta raíz del repositorio y ejecuta:

```powershell
py -3.14 -m venv frontend\.venv
```

Si no tienes Python 3.14 instalado, puedes usar la versión predeterminada de `py`:

```powershell
py -m venv frontend\.venv
```

## Instalar dependencias

Instala los paquetes declarados por el frontend:

```powershell
.\frontend\.venv\Scripts\python.exe -m pip install --upgrade pip
.\frontend\.venv\Scripts\python.exe -m pip install -r frontend\requirements.txt
```

Las dependencias actuales son `pygame-ce` y `pygame-visor`. No se necesita activar
el entorno virtual para ejecutar estos comandos. Si prefieres activarlo:

```powershell
.\frontend\.venv\Scripts\Activate.ps1
```

Después de activarlo, puedes usar `python` en lugar de
`.\frontend\.venv\Scripts\python.exe`.

## Ejecutar

Desde la raíz del repositorio:

```powershell
.\frontend\.venv\Scripts\python.exe frontend\main.py
```

## Seleccionar el intérprete en VS Code

1. Abre la carpeta raíz del repositorio en VS Code.
2. Ejecuta **Python: Select Interpreter** desde la paleta de comandos.
3. Selecciona `frontend\.venv\Scripts\python.exe`.

