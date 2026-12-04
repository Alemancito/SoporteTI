# SoporteTI · Gestión de incidencias
Proyecto académico de Ingeniería de Software. Aplicación Django local. Rama desarrollo para pruebas y mejoras; main para versiones verificadas.

## Instalación Windows (PowerShell)
Requisitos: Python 3.12 o 3.13, MySQL 8 y Git. Desde la raíz de esta rama:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
notepad .env
```

En MySQL Workbench o cliente mysql, como administrador, ejecute (cambie la clave):

```sql
CREATE DATABASE IF NOT EXISTS soporteti CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER IF NOT EXISTS 'soporteti'@'localhost' IDENTIFIED BY 'CAMBIAR_CLAVE';
GRANT ALL PRIVILEGES ON soporteti.* TO 'soporteti'@'localhost';
GRANT ALL PRIVILEGES ON test_soporteti.* TO 'soporteti'@'localhost';
```

Asegure que .env coincide con su usuario/clave. Si ya existe el usuario MySQL, use su clave real.
```powershell
.\.venv\Scripts\python.exe manage.py makemigrations desk
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py seed_demo
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py runserver
```

Abra http://127.0.0.1:8000/. Cuentas demo: admin, empleado, tecnico y tecnico2. Contraseña inicial para todas: DemoSoporte2026! Solo para demostración local; no usar en producción.

## Flujo de demostración
Empleado crea ticket con título, categoría, urgencia y descripción (mínimo 20 caracteres); evidencia JPG/PNG opcional. Administrador asigna técnico y prioridad. Técnico abre el caso, pasa a En proceso, puede poner En espera y volver a En proceso, finalmente registra solución y cierra. Empleado consulta bitácora y notificaciones. Administrador filtra historial y exporta PDF/XLSX.

## Pruebas
```powershell
.\.venv\Scripts\python.exe manage.py test desk -v 2
```
Las pruebas usan una base separada test_soporteti. Para una revisión rápida sin MySQL, solo durante desarrollo:
```powershell
$env:DESK_SQLITE="1"
.\.venv\Scripts\python.exe manage.py test desk -v 2
Remove-Item Env:DESK_SQLITE
```
La entrega debe probarse con MySQL. No registrar resultados como exitosos hasta ejecutar.

## Arquitectura y patrones
Django monolítico MVT. Modelos User, Category, Ticket, Event y Notification; vistas con permisos y formularios, plantillas HTML/CSS local. State (desk/states.py) controla transiciones y solución obligatoria; Strategy (desk/reports.py) selecciona PDF o Excel. La desactivación de cuentas y restricción de borrado de tickets preservan historial. El sistema puede ejecutarse sin internet después de descargar las dependencias visuales con setup_ui.py. No está configurado para producción pública.

## Interfaz visual sin conexión
Se usan Bootstrap 5.3.8 y SweetAlert2 11.26.25, además de iconos SVG locales y CSS propio. Por defecto las bibliotecas se sirven desde jsDelivr. Para descargar una copia local de las bibliotecas y sus licencias antes de la defensa, ejecute una vez con internet:

```powershell
python setup_ui.py
```

Django prioriza automáticamente los recursos locales en static/vendor. Si no hay red ni copia local, el CSS propio conserva la apariencia básica y las alertas tienen respaldo nativo del navegador. El modo claro/oscuro se guarda en el navegador.

### Diseño V3
Marca local PNG, favicon, filtros agrupados, estados vacíos, alertas personalizadas y transición de tema circular (View Transitions API en navegadores compatibles, con alternativa visual y respeto a movimiento reducido).

## Validación final V4
Solo el administrador asigna técnicos; los técnicos ven sus tickets asignados y los que hayan reportado. Las transiciones válidas se muestran en el formulario. Las notificaciones pueden abrirse individualmente y quedan leídas. Los filtros de fecha usan límites del día local y no dependen de las tablas de zona horaria de MySQL.

Si ya tiene el entorno virtual activo (por ejemplo, en la carpeta superior), ejecute desde la carpeta que contiene manage.py:

```powershell
Copy-Item .env.example .env # solo si .env no existe
notepad .env
Remove-Item Env:DESK_SQLITE -ErrorAction SilentlyContinue
python manage.py makemigrations desk
python manage.py migrate
python manage.py seed_demo
python manage.py check
python manage.py test desk -v 2
python manage.py runserver
```
Las bases SQLite y MySQL son independientes; los datos de prueba existentes en SQLite no se copian automáticamente. No incluya .env, datos reales ni imágenes confidenciales en Git.

Opcional: python manage.py seed_demo --tickets añade cuatro tickets ficticios en distintos estados para capturas y demostración. No los presente como evidencia de pruebas ejecutadas ni como datos de la organización real.
