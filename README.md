# MedCheck

**Tu progreso en Medicina, en un solo lugar.**

MedCheck es una aplicación gratuita y sin fines de lucro para estudiantes de Medicina de la Universidad de la República (Uruguay). Permite registrar las materias aprobadas, consultar las previaturas, ver cuáles se van habilitando y llevar la cuenta de los créditos de la carrera.

<p align="center">
  <img src="imagenes/logo.png" alt="Logo de MedCheck" width="100">
</p>

## Entrar a MedCheck

🌐 **[Abrir MedCheck en el navegador](https://proviuy.github.io/medcheck/)**

No necesitás registrarte ni descargar nada para empezar. La web funciona en computadora, iPhone y Android.

## Qué podés hacer

- Ver las 25 unidades curriculares del plan, organizadas por año y semestre.
- Marcar y desmarcar materias aprobadas.
- Consultar previaturas: las aprobadas aparecen tachadas y las pendientes se mantienen visibles.
- Registrar, editar y eliminar optativas y electivas con sus créditos.
- Consultar el avance general sobre **801 créditos** (741 obligatorios y hasta 60 complementarios), los hitos de la carrera y los mínimos complementarios.
- Guardar tu progreso automáticamente en tu dispositivo, sin cuentas ni bases de datos online.

El registro contempla los mínimos de 15 créditos optativos y 10 electivos. Los créditos complementarios que excedan las exigencias no inflan el porcentaje de avance.

## Cómo instalar la versión web

### iPhone (Safari)

1. Abrí [MedCheck](https://proviuy.github.io/medcheck/) en Safari.
2. Tocá **Compartir** (el cuadrado con la flecha).
3. Elegí **Agregar a pantalla de inicio**.
4. Confirmá con **Agregar**.

### Android (Chrome)

1. Abrí [MedCheck](https://proviuy.github.io/medcheck/) en Chrome.
2. Tocá el menú de tres puntos.
3. Elegí **Instalar aplicación** o **Agregar a pantalla de inicio** (el texto puede variar).
4. Confirmá la instalación.

### Computadora (Chrome o Edge)

Abrí [MedCheck](https://proviuy.github.io/medcheck/); si tu navegador ofrece instalar el sitio, usá el icono de instalación o la opción del menú. También podés usarla directamente como página web.

> La versión web puede funcionar sin conexión después de que se cargue completamente por primera vez y se instalen sus recursos locales.

## Versión de escritorio (Python)

La versión de escritorio usa Tkinter y SQLite; no necesita instalar paquetes con pip. Requiere Python 3.10 o superior con Tkinter.

### Descargar sin Git

1. [Descargá MedCheck como ZIP](https://github.com/Proviuy/medcheck/archive/refs/heads/main.zip).
2. Descomprimí el archivo completo. Conservá la carpeta `imagenes` junto a `MedCheck.py`.
3. Instalá Python desde [python.org](https://www.python.org/downloads/) si todavía no lo tenés.
4. Abrí una terminal en la carpeta descomprimida y ejecutá:

**Windows (PowerShell):**

```powershell
py MedCheck.py
```

**macOS y Linux:**

```bash
python3 MedCheck.py
```

En algunas distribuciones Linux con Debian/Ubuntu es necesario instalar Tkinter primero:

```bash
sudo apt install python3-tk
```

### Descargar con Git (desde la terminal)

Necesitás Git y Python instalados.

```bash
git clone https://github.com/Proviuy/medcheck.git
cd medcheck
```

Luego ejecutá `py MedCheck.py` en Windows o `python3 MedCheck.py` en macOS/Linux.

En Windows, si querés abrirla sin mantener una consola visible, podés ejecutar:

```powershell
pyw MedCheck.py
```

Para actualizar una copia clonada, cerrá la aplicación y ejecutá `git pull` en la misma carpeta.

## Privacidad y progreso

- **Web:** cada navegador guarda su propio progreso en el almacenamiento local. Borrar los datos del sitio, usar modo privado o cambiar de dispositivo puede hacer que el registro deje de estar disponible. No hay sincronización entre dispositivos.
- **Escritorio:** el archivo `progreso.sqlite3` se crea en la carpeta de la app. Para conservar tus datos al actualizar, mantené ese archivo; podés hacer una copia de respaldo con la app cerrada.
- Las versiones web y de escritorio guardan sus datos por separado. No subas tu archivo de progreso al repositorio.

## ¿Por qué hice esta app?

Soy estudiante de Medicina de la Udelar y quería tener un lugar donde llevar un registro de qué materias ya aprobé, cuáles me faltan y qué previaturas necesito para avanzar, sin andar revisando todo por separado.

No soy programador: hago estas aplicaciones pensando en mí y en las cosas que necesito en mi día a día, pero las comparto por si a alguien más le sirven. MedCheck no tiene fines de lucro y no es una aplicación oficial de la Facultad.

## Fuente y contacto

El registro se basa en el [sistema de previaturas de la Facultad de Medicina](https://www.fmed.edu.uy/gestion/bedelia/dr-en-medicina/sistema-de-previaturas). Es una herramienta orientativa: consultá con Bedelía para confirmar tu escolaridad, las equivalencias y las condiciones vigentes.

Si encontrás un error, podés abrir un [issue en GitHub](https://github.com/Proviuy/medcheck/issues) o contactarme en Instagram: [@provi.uy](https://www.instagram.com/provi.uy/).

**– by Provi –**
