import os
from flask import Flask, request, jsonify
from flask_cors import CORS
import mysql.connector
from mysql.connector import Error

app = Flask(__name__)
# Habilitar CORS para todos los orígenes
CORS(app, origins="*")

# Configuración de la base de datos mediante variables de entorno
DB_HOST = os.environ.get('DB_HOST', 'localhost')
DB_USER = os.environ.get('DB_USER', 'root')
DB_PASSWORD = os.environ.get('DB_PASSWORD', 'contrasena')
DB_NAME = os.environ.get('DB_NAME', 'directorio')
DB_PORT = os.environ.get('DB_PORT', '3306')


def get_db_connection():
    """Establece y retorna una conexión a la base de datos MySQL."""
    return mysql.connector.connect(
        host=DB_HOST,
        user=DB_USER,
        password=DB_PASSWORD,
        database=DB_NAME,
        port=DB_PORT
    )


# ==========================================
# ENDPOINTS: DOCENTES
# ==========================================

@app.route('/api/v1/docentes', methods=['GET'])
def get_docentes():
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT id, nombre, email FROM docentes")
        docentes = cursor.fetchall()
        cursor.close()
        conn.close()
        return jsonify(docentes), 200
    except Error as e:
        return jsonify({
            "code": "INTERNAL_SERVER_ERROR",
            "message": f"Ocurrió un error inesperado al procesar la solicitud en la base de datos: {str(e)}"
        }), 500


@app.route('/api/v1/docentes', methods=['POST'])
def create_docente():
    data = request.get_json() or {}
    nombre = data.get('nombre')
    email = data.get('email')

    if not nombre or not email or len(nombre) > 100 or len(email) > 100:
        return jsonify({
            "code": "BAD_REQUEST",
            "message": "El formato del email proporcionado no es válido o faltan campos obligatorios."
        }), 400

    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        
        query = "INSERT INTO docentes (nombre, email) VALUES (%s, %s)"
        cursor.execute(query, (nombre, email))
        conn.commit()
        
        nuevo_id = cursor.lastrowid
        cursor.close()
        conn.close()
        
        return jsonify({
            "id": nuevo_id,
            "nombre": nombre,
            "email": email
        }), 201
    except Error as e:
        if e.errno == 1062:
            return jsonify({
                "code": "BAD_REQUEST",
                "message": "El email proporcionado ya se encuentra registrado."
            }), 400
        return jsonify({
            "code": "INTERNAL_SERVER_ERROR",
            "message": "Ocurrió un error inesperado al procesar la solicitud en la base de datos."
        }), 500


@app.route('/api/v1/docentes/<int:id>', methods=['GET'])
def get_docente_by_id(id):
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT id, nombre, email FROM docentes WHERE id = %s", (id,))
        docente = cursor.fetchone()
        cursor.close()
        conn.close()

        if not docente:
            return jsonify({
                "code": "NOT_FOUND",
                "message": "El recurso con el ID especificado no existe."
            }), 404

        return jsonify(docente), 200
    except Error as e:
        return jsonify({
            "code": "INTERNAL_SERVER_ERROR",
            "message": "Ocurrió un error inesperado al procesar la solicitud en la base de datos."
        }), 500


@app.route('/api/v1/docentes/<int:id>', methods=['PUT'])
def update_docente(id):
    data = request.get_json() or {}
    nombre = data.get('nombre')
    email = data.get('email')

    if not nombre or not email or len(nombre) > 100 or len(email) > 100:
        return jsonify({
            "code": "BAD_REQUEST",
            "message": "El formato del email proporcionado no es válido o faltan campos obligatorios."
        }), 400

    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute("SELECT id FROM docentes WHERE id = %s", (id,))
        if not cursor.fetchone():
            cursor.close()
            conn.close()
            return jsonify({
                "code": "NOT_FOUND",
                "message": "El recurso con el ID especificado no existe."
            }), 404

        query = "UPDATE docentes SET nombre = %s, email = %s WHERE id = %s"
        cursor.execute(query, (nombre, email, id))
        conn.commit()
        
        cursor.close()
        conn.close()
        
        return jsonify({
            "id": id,
            "nombre": nombre,
            "email": email
        }), 200
    except Error as e:
        if e.errno == 1062:
            return jsonify({
                "code": "BAD_REQUEST",
                "message": "El email proporcionado ya está siendo usado por otro docente."
            }), 400
        return jsonify({
            "code": "INTERNAL_SERVER_ERROR",
            "message": "Ocurrió un error inesperado al procesar la solicitud en la base de datos."
        }), 500


@app.route('/api/v1/docentes/<int:id>', methods=['DELETE'])
def delete_docente(id):
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute("SELECT id FROM docentes WHERE id = %s", (id,))
        if not cursor.fetchone():
            cursor.close()
            conn.close()
            return jsonify({
                "code": "NOT_FOUND",
                "message": "El recurso con el ID especificado no existe."
            }), 404

        cursor.execute("DELETE FROM docentes WHERE id = %s", (id,))
        conn.commit()
        
        cursor.close()
        conn.close()
        
        return '', 204
    except Error as e:
        return jsonify({
            "code": "INTERNAL_SERVER_ERROR",
            "message": "Ocurrió un error inesperado al procesar la solicitud en la base de datos."
        }), 500


# ==========================================
# RELACIÓN N:M (Docente asignado a Materia)
# ==========================================

@app.route('/api/v1/docentes/<int:docenteId>/materias', methods=['GET'])
def get_materias_by_docente(docenteId):
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        
        # Verificar existencia del docente
        cursor.execute("SELECT id FROM docentes WHERE id = %s", (docenteId,))
        if not cursor.fetchone():
            cursor.close()
            conn.close()
            return jsonify({
                "code": "NOT_FOUND",
                "message": "El recurso con el ID especificado no existe."
            }), 404

        # Consultar las materias cruzando la tabla intermedia
        query = """
            SELECT m.id, m.clave, m.nombre, m.creditos 
            FROM materias m
            INNER JOIN docente_materia dm ON m.id = dm.materia_id
            WHERE dm.docente_id = %s
        """
        cursor.execute(query, (docenteId,))
        materias_asignadas = cursor.fetchall()
        
        cursor.close()
        conn.close()
        
        return jsonify(materias_asignadas), 200
    except Error as e:
        return jsonify({
            "code": "INTERNAL_SERVER_ERROR",
            "message": f"Ocurrió un error inesperado al procesar la solicitud en la base de datos: {str(e)}"
        }), 500


@app.route('/api/v1/docentes/<int:docenteId>/materias/<int:materiaId>', methods=['POST'])
def assign_materia_to_docente(docenteId, materiaId):
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute("SELECT id FROM docentes WHERE id = %s", (docenteId,))
        if not cursor.fetchone():
            cursor.close()
            conn.close()
            return jsonify({
                "code": "NOT_FOUND",
                "message": "El recurso con el ID especificado no existe."
            }), 404

        cursor.execute("SELECT id FROM materias WHERE id = %s", (materiaId,))
        if not cursor.fetchone():
            cursor.close()
            conn.close()
            return jsonify({
                "code": "NOT_FOUND",
                "message": "El recurso con el ID especificado no existe."
            }), 404

        query = "INSERT INTO docente_materia (docente_id, materia_id) VALUES (%s, %s)"
        cursor.execute(query, (docenteId, materiaId))
        conn.commit()
        
        cursor.close()
        conn.close()

        return jsonify({
            "docente_id": docenteId,
            "materia_id": materiaId
        }), 201
    except Error as e:
        if e.errno == 1062:
            return jsonify({
                "code": "BAD_REQUEST",
                "message": "Esta asignación ya se encuentra registrada."
            }), 400
        return jsonify({
            "code": "INTERNAL_SERVER_ERROR",
            "message": "Ocurrió un error inesperado al procesar la solicitud en la base de datos."
        }), 500


@app.route('/api/v1/docentes/<int:docenteId>/materias/<int:materiaId>', methods=['DELETE'])
def unassign_materia_from_docente(docenteId, materiaId):
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute(
            "SELECT docente_id FROM docente_materia WHERE docente_id = %s AND materia_id = %s",
            (docenteId, materiaId)
        )
        if not cursor.fetchone():
            cursor.close()
            conn.close()
            return jsonify({
                "code": "NOT_FOUND",
                "message": "El recurso con el ID especificado no existe."
            }), 404

        cursor.execute(
            "DELETE FROM docente_materia WHERE docente_id = %s AND materia_id = %s",
            (docenteId, materiaId)
        )
        conn.commit()

        cursor.close()
        conn.close()

        return '', 204
    except Error as e:
        return jsonify({
            "code": "INTERNAL_SERVER_ERROR",
            "message": "Ocurrió un error inesperado al procesar la solicitud en la base de datos."
        }), 500


# ==========================================
# ENDPOINTS: MATERIAS
# ==========================================

@app.route('/api/v1/materias', methods=['GET'])
def get_materias():
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT id, clave, nombre, creditos FROM materias")
        materias = cursor.fetchall()
        cursor.close()
        conn.close()
        return jsonify(materias), 200
    except Error as e:
        return jsonify({
            "code": "INTERNAL_SERVER_ERROR",
            "message": "Ocurrió un error inesperado al procesar la solicitud en la base de datos."
        }), 500


@app.route('/api/v1/materias', methods=['POST'])
def create_materia():
    data = request.get_json() or {}
    clave = data.get('clave')
    nombre = data.get('nombre')
    creditos = data.get('creditos')

    if not clave or not nombre or len(clave) > 20 or len(nombre) > 100:
        return jsonify({
            "code": "BAD_REQUEST",
            "message": "El formato del email proporcionado no es válido o faltan campos obligatorios."
        }), 400

    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        query = "INSERT INTO materias (clave, nombre, creditos) VALUES (%s, %s, %s)"
        cursor.execute(query, (clave, nombre, creditos))
        conn.commit()
        
        nuevo_id = cursor.lastrowid
        cursor.close()
        conn.close()

        return jsonify({
            "id": nuevo_id,
            "clave": clave,
            "nombre": nombre,
            "creditos": creditos
        }), 201
    except Error as e:
        if e.errno == 1062:
            return jsonify({
                "code": "BAD_REQUEST",
                "message": "La clave de la materia ya se encuentra registrada."
            }), 400
        return jsonify({
            "code": "INTERNAL_SERVER_ERROR",
            "message": "Ocurrió un error inesperado al procesar la solicitud en la base de datos."
        }), 500


@app.route('/api/v1/materias/<int:id>', methods=['GET'])
def get_materia_by_id(id):
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT id, clave, nombre, creditos FROM materias WHERE id = %s", (id,))
        materia = cursor.fetchone()
        cursor.close()
        conn.close()

        if not materia:
            return jsonify({
                "code": "NOT_FOUND",
                "message": "El recurso con el ID especificado no existe."
            }), 404

        return jsonify(materia), 200
    except Error as e:
        return jsonify({
            "code": "INTERNAL_SERVER_ERROR",
            "message": "Ocurrió un error inesperado al procesar la solicitud en la base de datos."
        }), 500


@app.route('/api/v1/materias/<int:id>', methods=['PUT'])
def update_materia(id):
    data = request.get_json() or {}
    clave = data.get('clave')
    nombre = data.get('nombre')
    creditos = data.get('creditos')

    if not clave or not nombre or len(clave) > 20 or len(nombre) > 100:
        return jsonify({
            "code": "BAD_REQUEST",
            "message": "El formato del email proporcionado no es válido o faltan campos obligatorios."
        }), 400

    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute("SELECT id FROM materias WHERE id = %s", (id,))
        if not cursor.fetchone():
            cursor.close()
            conn.close()
            return jsonify({
                "code": "NOT_FOUND",
                "message": "El recurso con el ID especificado no existe."
            }), 404

        query = "UPDATE materias SET clave = %s, nombre = %s, creditos = %s WHERE id = %s"
        cursor.execute(query, (clave, nombre, creditos, id))
        conn.commit()
        
        cursor.close()
        conn.close()

        return jsonify({
            "id": id,
            "clave": clave,
            "nombre": nombre,
            "creditos": creditos
        }), 200
    except Error as e:
        if e.errno == 1062:
            return jsonify({
                "code": "BAD_REQUEST",
                "message": "La clave proporcionada ya está siendo utilizada en otra materia."
            }), 400
        return jsonify({
            "code": "INTERNAL_SERVER_ERROR",
            "message": "Ocurrió un error inesperado al procesar la solicitud en la base de datos."
        }), 500


@app.route('/api/v1/materias/<int:id>', methods=['DELETE'])
def delete_materia(id):
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute("SELECT id FROM materias WHERE id = %s", (id,))
        if not cursor.fetchone():
            cursor.close()
            conn.close()
            return jsonify({
                "code": "NOT_FOUND",
                "message": "El recurso con el ID especificado no existe."
            }), 404

        cursor.execute("DELETE FROM materias WHERE id = %s", (id,))
        conn.commit()
        
        cursor.close()
        conn.close()
        
        return '', 204
    except Error as e:
        return jsonify({
            "code": "INTERNAL_SERVER_ERROR",
            "message": "Ocurrió un error inesperado al procesar la solicitud en la base de datos."
        }), 500


if __name__ == '__main__':
    # Configurado en el puerto 3000 de acuerdo al entorno de desarrollo indicado
    app.run(host='0.0.0.0', port=3000, debug=True)