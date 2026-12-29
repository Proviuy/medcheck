# <img src="imagenes/logo-readme.png" alt="Logo de MedCheck" width="32" height="40" align="absmiddle"> MedCheck

**Tu progreso en Medicina, en un solo lugar.**

MedCheck es una aplicación gratuita y sin fines de lucro para estudiantes de Medicina de la Universidad de la República (Uruguay).

### 🌐 [Abrir MedCheck](https://proviuy.github.io/medcheck/)

## 📝 ¿Qué podés hacer?

- Registrar materias aprobadas y consultar previaturas.
- Agregar optativas y electivas.
- Seguir tu avance hacia los **801 créditos** de la carrera.
- Exportar un informe PDF y transferir tu progreso entre dispositivos con una copia JSON.

## 📲 Cómo instalar

### 📱 iPhone (Safari)

1. Abrí [MedCheck](https://proviuy.github.io/medcheck/) en Safari.
2. Tocá **Compartir**.
3. Elegí **Agregar a pantalla de inicio**.
4. Confirmá con **Agregar**.

### 🤖 Android (Chrome)

1. Abrí [MedCheck](https://proviuy.github.io/medcheck/) en Chrome.
2. Tocá el menú de tres puntos.
3. Elegí **Instalar aplicación** o **Agregar a pantalla de inicio**.
4. Confirmá la instalación.

## 💻 Descargar con Git (desde la terminal)

Necesitás Git y Python 3.10 o superior con Tkinter.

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

## 💾 Copia de seguridad

En **Gestionar progreso** podés exportar un informe PDF para consultar o imprimir, y guardar una copia de seguridad JSON. El archivo JSON se puede importar tanto en la versión web como en la de Python, sin cuentas ni servidores. Antes de importar, MedCheck muestra el contenido de la copia y pide confirmar el reemplazo del registro actual.

## 💡 ¿Por qué hice esta app?

Soy estudiante de Medicina de la Udelar y quería tener un lugar donde llevar un registro de qué materias ya aprobé, cuáles me faltan y qué previaturas necesito para avanzar, sin andar revisando todo por separado.

No soy programador: hago estas aplicaciones pensando en mí y en las cosas que necesito en mi día a día, pero las comparto por si a alguien más le sirven. MedCheck no tiene fines de lucro y no es una aplicación oficial de la Facultad.

## 📚 Fuente

El registro se basa en el [sistema de previaturas de la Facultad de Medicina](https://www.fmed.edu.uy/gestion/bedelia/dr-en-medicina/sistema-de-previaturas). Es una herramienta orientativa: consultá con Bedelía para confirmar tu escolaridad, las equivalencias y las condiciones vigentes.

**– by Provi –**

