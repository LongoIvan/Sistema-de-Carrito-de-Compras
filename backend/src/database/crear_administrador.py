from contextlib import closing
from getpass import getpass

from psycopg2 import IntegrityError
from werkzeug.security import generate_password_hash

from backend.config import Config
from backend.src.database.database import get_connection


def crear_administrador():

    if not Config.DATABASE_URL:
        print("DATABASE_URL no está configurada.")
        return

    with closing(get_connection(Config.DATABASE_URL)) as connection:

        with connection:
            with connection.cursor() as cursor:

                cursor.execute("""
                    SELECT idusuario
                    FROM usuario
                    WHERE rol = 'Administrador'
                    LIMIT 1
                """)

                if cursor.fetchone():
                    print("Ya existe un administrador.")
                    return

    nombre = input("Nombre: ").strip()
    mail = input("Correo electrónico: ").strip().lower()
    contrasenia = getpass("Contraseña: ")
    confirmacion = getpass("Confirmar contraseña: ")

    if not 4 <= len(nombre) <= 49:
        print("El nombre debe tener entre 4 y 49 caracteres.")
        return

    if not all(c.isalpha() or c == " " for c in nombre):
        print("El nombre solo puede contener letras y espacios.")
        return

    if (
        not 6 <= len(mail) <= 49
        or mail.count("@") != 1
        or any(c.isspace() for c in mail)
    ):
        print("Correo electrónico inválido.")
        return

    usuario, dominio = mail.split("@")

    if (
        not usuario
        or "." not in dominio
        or dominio.startswith(".")
        or dominio.endswith(".")
    ):
        print("Correo electrónico inválido.")
        return

    if not 8 <= len(contrasenia) <= 128:
        print("La contraseña debe tener entre 8 y 128 caracteres.")
        return

    if not any(c.isupper() for c in contrasenia):
        print("La contraseña debe contener una mayúscula.")
        return

    if contrasenia != confirmacion:
        print("Las contraseñas no coinciden.")
        return

    contrasenia_hash = generate_password_hash(contrasenia)

    try:
        with closing(get_connection(Config.DATABASE_URL)) as connection:

            with connection:
                with connection.cursor() as cursor:

                    cursor.execute("""
                        LOCK TABLE usuario
                        IN SHARE ROW EXCLUSIVE MODE
                    """)

                    cursor.execute("""
                        SELECT idusuario
                        FROM usuario
                        WHERE rol = 'Administrador'
                        LIMIT 1
                    """)

                    if cursor.fetchone():
                        print("Ya existe un administrador.")
                        return

                    cursor.execute("""
                        INSERT INTO usuario
                            (nombre, mail, contrasenia, rol)
                        VALUES (%s, %s, %s, %s)
                        RETURNING idusuario
                    """, (
                        nombre,
                        mail,
                        contrasenia_hash,
                        "Administrador"
                    ))

                    administrador = cursor.fetchone()

        print("Administrador creado correctamente.")
        print(f"ID: {administrador['idusuario']}")

    except IntegrityError:
        print("No se pudo crear el administrador. Revisá los datos.")


if __name__ == "__main__":
    crear_administrador()