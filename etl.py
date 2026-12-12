
import getpass
import pandas as pd
from pymongo import MongoClient

# Se pide la URI por consola para conectarnos a MongoDB Atlas sin dejar  la clave escrita en el código
uri = getpass.getpass("Ingresa tu URI de MongoDB Atlas: ")

# Conectamos al clúster y entramos a la base de datos mercabox

cliente = MongoClient(uri)

db = cliente["mercabox"]

# Creamo una base de datos nueva donde guardaremos todo los datos limpios
db_analitica = cliente["mercabox_analitica"]

try:
    # Sacamos las tres colecciones originales desde MongoDB y las pasamos a DataFrames de Pandas
    pedidos = pd.DataFrame(list(db["pedidos"].find()))
    clientes = pd.DataFrame(list(db["clientes"].find()))
    productos = pd.DataFrame(list(db["productos"].find()))

    print("REGISTROS ORIGINALES")
    print("Pedidos:", len(pedidos))
    print("Clientes:", len(clientes))
    print("Productos:", len(productos))

    # T1: Vamos a eliminar los pedidos duplicados filtrando por cliente y fecha exacta
    pedidos = pedidos.drop_duplicates(
        subset=["cliente_id", "fecha"]
    ).copy()

    print("\nT1 - Pedidos después de eliminar duplicados:")
    print(len(pedidos))

    # T2: En la T2 limpiaremos los espacios y dejamos los nombres de las regiones en formato Título para que no se dupliquen
    clientes["region"] = (
        clientes["region"]
        .astype(str)
        .str.strip()
        .str.title()
    )

    print("\nT2 - Regiones normalizadas:")
    print(sorted(clientes["region"].dropna().unique()))

    # T3: En la T3, desarmamos la lista de items de cada pedido para trabajar cada producto como una fila separada
    # Conservamos el identificador original para relacionar cada detalle con su pedido
    pedidos["pedido_id"] = pedidos["_id"]

    pedidos["items"] = pedidos["items"].apply(
        lambda items: items if isinstance(items, list) else []
    )

    detalles = pedidos.explode("items").copy()
    detalles = detalles.dropna(subset=["items"]).reset_index(drop=True)

    # Convertimos los diccionarios de items en columnas normales y los unimos al detalle
    items = pd.json_normalize(detalles["items"]).reset_index(drop=True)

    detalles = detalles.drop(columns=["items"]).reset_index(drop=True)
    detalles = pd.concat([detalles, items], axis=1)

    # Pasamos cantidad y precio unitario a números para poder hacer cálculos sin errores
    detalles["cantidad"] = pd.to_numeric(
        detalles["cantidad"], errors="coerce"
    ).fillna(0)

    detalles["precio_unitario"] = pd.to_numeric(
        detalles["precio_unitario"], errors="coerce"
    )

    print("\nT3 - Conversión de precios:")
    print(detalles["precio_unitario"].dtype)

    # T4: En la T4, convertimos las fechas a formato datetime y sacamos el año-mes
    # por ejemplo: "2025-01", para agrupar después
    pedidos["fecha"] = pd.to_datetime(
        pedidos["fecha"], errors="coerce"
    )
    detalles["fecha"] = pd.to_datetime(
        detalles["fecha"], errors="coerce"
    )

    pedidos["mes"] = pedidos["fecha"].dt.strftime("%Y-%m")
    detalles["mes"] = detalles["fecha"].dt.strftime("%Y-%m")

    print("\nT4 - Meses identificados:")
    print(sorted(pedidos["mes"].dropna().unique()))

    # T5: Acá cruzamos los pedidos con los datos de clientes: nombre, región y fecha de registro
    pedidos = pedidos.merge(
        clientes[["_id", "nombre", "region", "fecha_registro"]].rename(
            columns={"nombre": "cliente_nombre"}
        ),
        left_on="cliente_id",
        right_on="_id",
        how="left",
        suffixes=("", "_cliente")
    )

    pedidos = pedidos.drop(columns=["_id_cliente"], errors="ignore")

    pedidos["campana"] = (
        pedidos["campana"]
        .fillna("Sin campaña")
        .astype(str)
        .str.strip()
        .replace("", "Sin campaña")
    )

    # Cruzamos el detalle de ventas con productos para traer el nombre y la categoría de cada ítem
    detalles = detalles.merge(
        productos[["_id", "nombre", "categoria"]].rename(columns={"nombre": "producto"}),
        left_on="producto_id",
        right_on="_id",
        how="left"
    )

    detalles = detalles.drop(
        columns=["_id", "_id_producto"], errors="ignore"
    )

    # También sumamos los datos del cliente al detalle de ventas para analizar por región o tipo de cliente
    detalles = detalles.merge(
        clientes[["_id", "nombre", "region", "fecha_registro"]],
        left_on="cliente_id",
        right_on="_id",
        how="left",
        suffixes=("", "_cliente")
    )

    detalles = detalles.drop(columns=["_id"], errors="ignore")

    detalles["campana"] = (
        detalles["campana"]
        .fillna("Sin campaña")
        .astype(str)
        .str.strip()
        .replace("", "Sin campaña")
    )

    print("\nT5 - Integración de datos completada.")
    print("Registros de detalle:", len(detalles))

    # T6: Por último, calculamos el total por línea, cantidad * precio, y creamos marcas binarias de 1 o 0, para filtrar fácil
    detalles["monto"] = detalles["cantidad"] * detalles["precio_unitario"]

    detalles["completado"] = (detalles["estado"].astype(str).str.strip().str.lower() == "completado").astype(int)

    detalles["fecha_registro"] = pd.to_datetime(
        detalles["fecha_registro"], errors="coerce"
    )

    # Marcamos con 1 si el cliente se registró en 2025, en este caso sería un cliente nuevo
    # o 0 si es antiguo
    detalles["cliente_nuevo"] = (
        detalles["fecha_registro"].dt.year == 2025
    ).astype(int)

    # Recalculamos el monto total de cada pedido y lo mapeamos a la tabla general de pedidos
    totales = detalles.groupby("pedido_id")["monto"].sum()

    pedidos["total"] = pedidos["_id"].map(totales)

    # Repetimos las marcas de pedido completado y cliente nuevo en la colección de pedidos
    pedidos["completado"] = (pedidos["estado"].astype(str).str.strip().str.lower() == "completado").astype(int)

    pedidos["fecha_registro"] = pd.to_datetime(
        pedidos["fecha_registro"], errors="coerce"
    )

    pedidos["cliente_nuevo"] = (
        pedidos["fecha_registro"].dt.year == 2025
    ).astype(int)

    detalles = detalles[detalles["completado"] == 1].copy()

    print("\nT6 - Cálculos completados.")
    print("Total de ventas:", detalles["monto"].sum())

    # Sacamos el _id antiguo y cambiamos los valores nulos por NaN o NaT, a None para que MongoDB los acepte sin problemas
    pedidos = pedidos.drop(columns=["_id"], errors="ignore")

    def preparar_documentos(df):
        df = df.astype(object).where(pd.notna(df), None)
        return df.to_dict("records")

    documentos_pedidos = preparar_documentos(pedidos)
    documentos_detalles = preparar_documentos(detalles)

    # Limpiamos las colecciones analíticas antes de insertar para no duplicar datos si corremos el script de nuevo
    db_analitica["pedidos_limpios"].delete_many({})
    db_analitica["detalle_ventas"].delete_many({})

    # Cargamos los documentos ya limpios y listos en la base de datos creada: mercabox_analitica
    if documentos_pedidos:
        db_analitica["pedidos_limpios"].insert_many(
            documentos_pedidos
        )

    if documentos_detalles:
        db_analitica["detalle_ventas"].insert_many(
            documentos_detalles
        )

    print("\nETL FINALIZADA")
    print("Pedidos limpios:", len(documentos_pedidos))
    print("Detalles de venta:", len(documentos_detalles))
    print("Base de datos: mercabox_analitica")

finally:
    # Cerramos la conexión con MongoDB Atlas
    cliente.close()
