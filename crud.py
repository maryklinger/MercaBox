from getpass import getpass
from pymongo import MongoClient
from datetime import datetime

# Se pide la URI por consola para conectarnos a MongoDB Atlas sin dejar  la clave escrita en el código
uri = getpass("Ingresa tu URI de MongoDB Atlas: ")

# Conectamos al clúster y entramos a la base de datos mercabox
cliente = MongoClient(uri)


db = cliente["mercabox"]

try:
    # CREATE: Insertamos un cliente de prueba en la colección clientes
    coleccion_clientes = db["clientes"]

    cliente_prueba = {
        "_id": "cliente_crud_prueba",
        "nombre": "Cliente CRUD",
        "email": "crud@mercabox.cl",
        "region": "Metropolitana",
        "fecha_registro": datetime.now().isoformat()
    }

    resultado = coleccion_clientes.insert_one(cliente_prueba)
    print("\nCREATE - Cliente insertado:")
    print(resultado.inserted_id)

    # READ: Buscamos el cliente recién creado usando su _id para comprobar que se guardó bien
    cliente_encontrado = coleccion_clientes.find_one(
        {"_id": "cliente_crud_prueba"}
    )

    print("\nREAD - Cliente encontrado:")
    print(cliente_encontrado)

    # UPDATE: Actualizamos el nombre del cliente usando $set
    resultado = coleccion_clientes.update_one(
        {"_id": "cliente_crud_prueba"},
        {"$set": {"nombre": "Cliente CRUD actualizado"}}
    )

    print("\nUPDATE - Documentos modificados:")
    print(resultado.modified_count)

    # Volvemos a consultar el documento para confirmar que el cambio quedó guardado
    cliente_actualizado = coleccion_clientes.find_one(
        {"_id": "cliente_crud_prueba"}
    )

    print("Cliente después de la modificación:")
    print(cliente_actualizado)

    # DELETE: Borramos el registro de prueba para no dejar datos basura en la colección
    resultado = coleccion_clientes.delete_one(
        {"_id": "cliente_crud_prueba"}
    )

    print("\nDELETE - Documentos eliminados:")
    print(resultado.deleted_count)

finally:
    # Cerramos la conexión con MongoDB Atlas
    cliente.close()