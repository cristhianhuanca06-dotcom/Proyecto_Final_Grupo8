# Sistema de Control del Consumo de Agua

Aplicación web desarrollada en Django para gestionar edificios, medidores, lecturas periódicas de agua, cálculo de consumo, alertas por exceso de límite (`limite_m3`), usuarios con contraseñas cifradas con `bcrypt` y reportes por edificio, mes y periodo.

## Estructura principal del proyecto

- `config_agua/`: configuración general del proyecto Django (`settings.py`, `urls.py`).
- `control_agua/`: aplicación principal con modelos (`models.py`), formularios (`forms.py`), vistas (`views.py`), administración (`admin.py`), plantillas (`templates/`) y archivos estáticos (`static/`).
- `db.sqlite3`: base de datos SQLite del proyecto.
- `backup_datos.json`: respaldo de los datos de la aplicación (`dumpdata`).
- `requirements.txt`: dependencias de Python del entorno virtual.

## Requisitos e instalación

1. Clonar el repositorio y entrar a la carpeta del proyecto:

   ```bash
   git clone [https://github.com/cristhianhuanca06-dotcom/Proyecto_Final_Grupo8.git](https://github.com/cristhianhuanca06-dotcom/Proyecto_Final_Grupo8.git)
   cd Proyecto_Final_Grupo8