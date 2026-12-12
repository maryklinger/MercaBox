import getpass
from flask import Flask, jsonify
from pymongo import MongoClient

# Se pide la URI por consola para conectarnos a MongoDB Atlas sin dejar  la clave escrita en el código
uri = getpass.getpass("Ingresa tu URI de MongoDB Atlas: ")


# Se crea el cliente con un tiempo máximo de espera de 10 segundos, 
# en caso de haber problemas de red
cliente = MongoClient(uri, serverSelectionTimeoutMS=10000)

# Apuntamos directo a la base de datos analítica donde ya dejamos los datos limpios en la ETL
db = cliente["mercabox_analitica"]

pedidos = db["pedidos_limpios"]
detalles = db["detalle_ventas"]

# Inicializamos la aplicación web en Flask
app = Flask(__name__)



# ENDPOINT 1: KPIs


@app.route("/kpis", methods=["GET"])
def obtener_kpis():

    # K1 y K2: Se filtra solo los pedidos completados para sacar las ventas totales y el ticket promedio
    pipeline_ventas = [
        {"$match": {"completado": 1}},
        {
            "$group": {
                "_id": None,
                "ventas_totales": {"$sum": "$total"},
                "ticket_promedio": {"$avg": "$total"}
            }
        }
    ]

    resultado_ventas = list(pedidos.aggregate(pipeline_ventas))

    # Si hay datos, guardamos los resultados, si la colección está vacía, los dejamos en 0 para que no se caiga
    if resultado_ventas:
        ventas_totales = resultado_ventas[0]["ventas_totales"]
        ticket_promedio = resultado_ventas[0]["ticket_promedio"]
    else:
        ventas_totales = 0
        ticket_promedio = 0

    # K3 y K4: Se deja como completado y cliente_nuevo valdrían de 1 o 0, sacamos el promedio para obtener la proporción
    pipeline_porcentajes = [
        {
            "$group": {
                "_id": None,
                "tasa_conversion": {"$avg": "$completado"},
                "clientes_nuevos": {"$avg": "$cliente_nuevo"}
            }
        }
    ]

    resultado_porcentajes = list(pedidos.aggregate(pipeline_porcentajes))

    # Multiplicamos por 100 para dejar los valores expresados en porcentaje
    
    if resultado_porcentajes:
        tasa_conversion = (
            resultado_porcentajes[0].get("tasa_conversion") or 0
        ) * 100

        clientes_nuevos = (
            resultado_porcentajes[0].get("clientes_nuevos") or 0
        ) * 100
    else:
        tasa_conversion = 0
        clientes_nuevos = 0

    # Devolvemos todos los indicadores en formato JSON redondeados a 2 decimales
    return jsonify({
        "ventas_totales": float(ventas_totales),
        "ticket_promedio": float(ticket_promedio),
        "tasa_conversion": round(tasa_conversion, 2),
        "pedidos_clientes_nuevos": round(clientes_nuevos, 2)
    })


# ENDPOINT 2: TOP 5 PRODUCTOS


@app.route("/top-productos", methods=["GET"])
def obtener_top_productos():

    # Agrupamos por producto, sumamos el monto total vendido y nos quedamos con los 5 mayores
    pipeline = [
        {
            "$group": {
                "_id": "$producto",
                "monto_vendido": {"$sum": "$monto"}
            }
        },
        {"$sort": {"monto_vendido": -1}},
        {"$limit": 5},
        # Limpiamos la salida ocultando el _id y renombrándolo a "producto"
        {
            "$project": {
                "_id": 0,
                "producto": "$_id",
                "monto_vendido": 1
            }
        }
    ]

    resultado = list(detalles.aggregate(pipeline))

    # Retornamos la lista del top 5 en formato JSON
    return jsonify(resultado)



# INICIAR API


if __name__ == "__main__":

    try:
        # Hacemos un ping rápido para comprobar que la conexión con el clúster, 
        # para comprobar que funciona antes de levantar el servidor
        cliente.admin.command("ping")
        print("Conexión exitosa con MongoDB Atlas")
        print("API disponible en http://127.0.0.1:5000")
        print("Endpoint KPIs: http://127.0.0.1:5000/kpis")
        print("Endpoint Top Productos: http://127.0.0.1:5000/top-productos")

        # Levantamos el servidor local, luego desactivamos el reloader para que no pida la URI dos veces por consola.
        app.run(debug=True, use_reloader=False)

    except Exception as error:
        print("Error al iniciar la API:", error)

    finally:
    # Cerramos la conexión con MongoDB Atlas
        cliente.close()