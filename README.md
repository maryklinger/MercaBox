# MercaBox – Análisis de ventas con MongoDB

## Descripción
Proyecto desarrollado para el Examen Transversal de la asignatura BDY0101 – Bases de Datos No Relacionales(Duoc UC). Su objetivo es procesar y analizar la información de ventas del primer semestre de 2025 de MercaBox utilizando MongoDB Atlas, Python y MongoDB Atlas Charts.

El flujo permite consultar datos, ejecutar operaciones CRUD, limpiar y transformar registros mediante un proceso ETL, exponer indicadores a través de una API REST y visualizar los resultados en un dashboard interactivo.

## Tecnologías utilizadas
* Python 3
* MongoDB Atlas
* PyMongo
* Pandas
* Flask
* MongoDB Atlas Charts

## Estructura del proyecto
* `cargar.py`: carga los archivos JSON iniciales (`clientes`, `productos` y `pedidos`) hacia MongoDB Atlas.
* `consultas.py`: ejecuta las consultas exploratorias `Q1` a `Q4` sobre la base de datos.
* `crud.py`: realiza operaciones de creación, lectura, actualización y eliminación de registros.
* `etl.py`: aplica las transformaciones `T1` a `T6` y guarda los datos limpios en la base analítica.
* `api.py`: levanta una API REST sencilla con Flask para consultar indicadores y productos destacados.
* `agregar_pedidos.py`: incorpora 10 pedidos adicionales de prueba para validar la actualización de los indicadores.

## Requisitos previos
* Python 3 instalado.
* Cuenta y clúster activo en MongoDB Atlas.
* Usuario con permisos de lectura y escritura sobre las bases de datos del proyecto.

## Instalación
Instalar las librerías necesarias desde la terminal:

```bash
pip install pymongo pandas flask
```

## Configuración
Por seguridad, los scripts solicitan la URI de conexión a MongoDB Atlas mediante ingreso por consola (`getpass`), evitando dejar credenciales o contraseñas expuestas en el código ni en el repositorio.

## Ejecución
Ejecutar los scripts desde la terminal según la etapa que se requiera:

```bash
python cargar.py
python consultas.py
python crud.py
python etl.py
```

**Para levantar la API local:**
```bash
python api.py
```

Una vez iniciada, los siguientes endpoints permiten consultar los resultados en formato JSON:
* `http://127.0.0.1:5000/kpis`
* `http://127.0.0.1:5000/top-productos`

**Para ejecutar la prueba de actualización:**
```bash
python agregar_pedidos.py
python etl.py
```

## Bases de datos
El proyecto trabaja con dos bases de datos en MongoDB Atlas:
* `mercabox`: almacena las colecciones originales (`clientes`, `productos` y `pedidos`).
* `mercabox_analitica`: almacena las colecciones ya depuradas y listas para analizar (`pedidos_limpios` y `detalle_ventas`).

## Visualización
Las colecciones de `mercabox_analitica` se conectan directamente con MongoDB Atlas Charts para alimentar el **Dashboard MercaBox**, donde se presentan los 4 KPIs principales, la evolución mensual de ventas, el desglose por categoría, región y campaña, además del ranking con los 10 mejores clientes.

---
**Proyecto académico – Duoc UC**  
Asignatura: BDY0101 – Bases de Datos No Relacionales