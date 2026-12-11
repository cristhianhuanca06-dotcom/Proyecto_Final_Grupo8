# Sistema de Control del Consumo de Agua

Aplicación web desarrollada en Django para gestionar edificios, medidores, lecturas periódicas de agua, cálculo de consumo, alertas por exceso de límite (`limite_m3`), usuarios con contraseñas cifradas con `bcrypt` y reportes por edificio, mes y periodo.

## Estructura principal del proyecto

- `config_agua/`: configuración general del proyecto Django (`settings.py`, `urls.py`).
- `control_agua/`: aplicación principal con modelos (`models.py`), formularios (`forms.py`), vistas (`views.py`), administración (`admin.py`), plantillas (`templates/`) y archivos estáticos (`static/`).
- `db.sqlite3`: base de datos SQLite del proyecto.
- `backup_datos.json`: respaldo de los datos de la aplicación (`dumpdata`).
- `requirements.txt`: dependencias de Python del entorno virtual.

## Requisitos e instalación

Requisitos: Python 3.12 o superior y `git`.

1. Clonar el repositorio y entrar a la carpeta del proyecto:

   ```bash
   git clone https://github.com/cristhianhuanca06-dotcom/Proyecto_Final_Grupo8.git
   cd Proyecto_Final_Grupo8
   ```

2. Crear y activar un entorno virtual:

   ```bash
   python -m venv venv
   source venv/bin/activate        # Linux / macOS
   venv\Scripts\activate           # Windows (CMD o PowerShell)
   ```

3. Instalar las dependencias:

   ```bash
   pip install -r requirements.txt
   ```

4. Aplicar las migraciones (el repositorio ya incluye un `db.sqlite3` con datos de ejemplo):

   ```bash
   python manage.py migrate
   ```

5. (Opcional) Crear un superusuario para entrar al panel de administración:

   ```bash
   python manage.py createsuperuser
   ```

6. Iniciar el servidor de desarrollo:

   ```bash
   python manage.py runserver
   ```

## Uso

- Panel principal: <http://127.0.0.1:8000/>. Permite registrar edificios, medidores, usuarios y lecturas, filtrar por edificio, mes o periodo, y ver los reportes de consumo.
- Panel de administración: <http://127.0.0.1:8000/admin/>.

Reglas de las lecturas:

- El acumulado (`acumulado_m3`) nunca puede ser menor que el de la lectura anterior del mismo medidor.
- El consumo (`consumo_m3`) se calcula solo: acumulado actual menos acumulado anterior.
- Al borrar una lectura se recalcula el consumo de las lecturas posteriores.
- Una lectura se marca como "SUPERÓ LÍMITE" cuando su consumo es mayor que el límite del medidor (`limite_m3`).
- No se puede eliminar un usuario que ya tiene lecturas registradas.

## Restaurar los datos de ejemplo

```bash
python manage.py loaddata backup_datos.json
```

## Ejecutar las pruebas

```bash
python manage.py test
```