import getpass
from pymongo import MongoClient

# Se pide la URI por consola para conectarnos a MongoDB Atlas sin dejar  la clave escrita en el código
uri = getpass.getpass("Ingresa tu URI de MongoDB Atlas: ")

# Conectamos al clúster y entramos a la base de datos mercabox
cliente = MongoClient(uri)
db = cliente["mercabox"]

# Q1: Buscar los pedidos completados de un cliente
coleccion = db["pedidos"]

# Sacamos un cliente_id de prueba para hacer el filtro
cliente_id = coleccion.find_one({}, {"cliente_id": 1})

if cliente_id:
    identificador = cliente_id["cliente_id"]

    # Filtramos por ese cliente y que el estado sea Completado (acá se oculta el _id para que el dato salga limpio)
    resultados = coleccion.find(
        {
            "cliente_id": identificador,
            "estado": "Completado"
        },
        {
            "_id": 0,
            "fecha": 1,
            "estado": 1
        }
    )

    print("\nQ1 - Pedidos completados del cliente:", identificador)

    for pedido in resultados:
        print(pedido)
else:
    print("No se encontraron pedidos.")


# Q2: Sacar los 5 productos con más unidades vendidas
coleccion = db["pedidos"]

pipeline_q2 = [

    # Acá vamos a desarmar el arreglo de items para trabajar cada producto por separado
    {"$unwind": "$items"},
    # Agrupamos por producto_id y sumamos las cantidades vendidas
    {
        "$group": {
            "_id": "$items.producto_id",
            "unidades_vendidas": {"$sum": "$items.cantidad"}
        }
    },
    # Ordenamos de mayor a menor según las unidades vendidas
    {"$sort": {"unidades_vendidas": -1}},
    # Finalmente, nos quedamos solo con los 5 primeros
    {"$limit": 5}
]

# Ejecutamos el pipeline de agregación en la colección
resultados_q2 = coleccion.aggregate(pipeline_q2)

print("\nQ2 - Los 5 productos con más unidades vendidas:")

for producto in resultados_q2:
    print(producto)


# Q3: Calcular el total vendido por mes
coleccion = db["pedidos"]

pipeline_q3 = [
    # Desarmamos el arreglo de items para revisar cada producto del pedido
    {
        "$unwind": "$items"
    },
    # Agrupamos por mes, cortando los primeros 7 caracteres de la fecha, por ejemplo: "2025-01"
    {
        "$group": {
            "_id": {
                "$substr": ["$fecha", 0, 7]
            },
            # Multiplicamos la cantidad por precio unitario, luego lo pasamoos a número decimal y sumamos todo el mes
            "total_vendido": {
                "$sum": {
                    "$multiply": [
                        "$items.cantidad",
                        {"$toDouble": "$items.precio_unitario"}
                    ]
                }
            }
        }
    },
    # Ordenamos cronológicamente de menor a mayor mes
    {
        "$sort": {"_id": 1}
    }
]

# Ejecutamos el pipeline en MongoDB
resultados_q3 = coleccion.aggregate(pipeline_q3)

print("\nQ3 - Total vendido por mes:")

for mes in resultados_q3:
    print(mes)

# Q4: Contar la cantidad de pedidos por región (dejando limpios los nombres)
coleccion = db["pedidos"]

pipeline_q4 = [
    # Cruzamos pedidos con clientes usando cliente_id contra el _id de la colección clientes
    {
        "$lookup": {
            "from": "clientes",
            "localField": "cliente_id",
            "foreignField": "_id",
            "as": "datos_cliente"
        }
    },

    # Desarmamos el arreglo, pero mantenemos los pedidos aunque vengan sin cliente asociado
    {
        "$unwind": {
            "path": "$datos_cliente",
            "preserveNullAndEmptyArrays": True
        }
    },

    # Acá se limpian los espacios, pasamos a mayúsculas y corregimos tildes para que no se separen regiones iguales
    {
        "$set": {
            "region_normalizada": {
                "$switch": {
                    "branches": [
                        {
                            "case": {"$eq": [
                                {"$toLower": {"$trim": {"input": {"$ifNull": ["$datos_cliente.region", ""]}}}},
                                "valparaíso"
                            ]},
                            "then": "VALPARAÍSO"
                        },
                        {
                            "case": {"$eq": [
                                {"$toLower": {"$trim": {"input": {"$ifNull": ["$datos_cliente.region", ""]}}}},
                                "biobío"
                            ]},
                            "then": "BIOBÍO"
                        },
                        {
                            "case": {"$eq": [
                                {"$toLower": {"$trim": {"input": {"$ifNull": ["$datos_cliente.region", ""]}}}},
                                "araucanía"
                            ]},
                            "then": "ARAUCANÍA"
                        }
                    ],
                    # Si no entra en los casos anteriores, la pasamos a mayúsculas, o bien la dejamos en la categoría "SIN REGIÓN" si viene vacía
                    "default": {
                        "$toUpper": {
                            "$trim": {
                                "input": {"$ifNull": ["$datos_cliente.region", "SIN REGIÓN"]}
                            }
                        }
                    }
                }
            }
        }
    },

    # Agrupamos por la región ya normalizada y contamos cuántos pedidos tiene cada una
    {
        "$group": {
            "_id": "$region_normalizada",
            "total_pedidos": {"$sum": 1}
        }
    },

    # Ordenamos de mayor a menor cantidad de pedidos
    {
        "$sort": {"total_pedidos": -1}
    }
]

# Ejecutamos el pipeline en MongoDB Atlas
resultados_q4 = coleccion.aggregate(pipeline_q4)

print("\nQ4 - Cantidad de pedidos por región:")

for region in resultados_q4:
    print(region)

# Cerramos la conexión con MongoDB Atlas
cliente.close()