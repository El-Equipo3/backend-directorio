# Directorio Académico — Backend (API REST)

API REST construida con **Flask** y **MySQL** para gestionar un directorio académico: docentes, materias y la asignación de materias a docentes (relación muchos-a-muchos).

Este repositorio contiene únicamente el servidor de la API. La interfaz web vive en un repositorio aparte (frontend) y consume estos endpoints.

---

## ¿Para qué sirve?

Permite administrar tres entidades y sus relaciones:

- **Docentes** — profesores con nombre y correo electrónico.
- **Materias** — asignaturas con clave, nombre y créditos.
- **Asignaciones** — qué materias imparte cada docente (relación N:M a través de una tabla intermedia).

Sobre cada entidad ofrece las operaciones CRUD completas (crear, leer, actualizar y eliminar) mediante una API REST con respuestas en formato JSON.

---

## ¿Cómo funciona?

- El servidor se levanta con **Flask** y escucha en el puerto `3000`.
- **CORS** está habilitado para todos los orígenes (`*`), de modo que el frontend pueda llamar a la API desde otro dominio.
- Cada petición abre una conexión a **MySQL** mediante `mysql-connector-python`, ejecuta la consulta y cierra la conexión.
- La configuración de la base de datos se toma de **variables de entorno** (con valores por defecto para desarrollo).
- Los errores se devuelven en un formato JSON consistente con un `code` y un `message`.

### Formato de errores

```json
{
  "code": "NOT_FOUND",
  "message": "El recurso con el ID especificado no existe."
}
```

Códigos usados: `BAD_REQUEST` (400), `NOT_FOUND` (404), `INTERNAL_SERVER_ERROR` (500).

---

## Endpoints

Todos cuelgan del prefijo `/api/v1`.

### Docentes

| Método | Ruta | Descripción |
|--------|------|-------------|
| `GET` | `/docentes` | Lista todos los docentes. |
| `POST` | `/docentes` | Crea un docente. Body: `{ "nombre", "email" }`. |
| `GET` | `/docentes/{id}` | Obtiene un docente por su ID. |
| `PUT` | `/docentes/{id}` | Actualiza un docente. Body: `{ "nombre", "email" }`. |
| `DELETE` | `/docentes/{id}` | Elimina un docente. |

### Materias

| Método | Ruta | Descripción |
|--------|------|-------------|
| `GET` | `/materias` | Lista todas las materias. |
| `POST` | `/materias` | Crea una materia. Body: `{ "clave", "nombre", "creditos" }`. |
| `GET` | `/materias/{id}` | Obtiene una materia por su ID. |
| `PUT` | `/materias/{id}` | Actualiza una materia. Body: `{ "clave", "nombre", "creditos" }`. |
| `DELETE` | `/materias/{id}` | Elimina una materia. |

### Asignaciones (Docente ↔ Materia, relación N:M)

| Método | Ruta | Descripción |
|--------|------|-------------|
| `GET` | `/docentes/{docenteId}/materias` | Lista las materias asignadas a un docente. |
| `POST` | `/docentes/{docenteId}/materias/{materiaId}` | Asigna una materia a un docente. |
| `DELETE` | `/docentes/{docenteId}/materias/{materiaId}` | Quita la asignación entre docente y materia. |

### Validaciones y reglas

- `nombre` y `email` son obligatorios y no pueden superar **100 caracteres**.
- `clave` es obligatoria (máx. **20 caracteres**) y `nombre` de materia obligatorio (máx. **100**).
- `email` (docentes) y `clave` (materias) deben ser **únicos**; un duplicado devuelve `400 BAD_REQUEST`.
- Una asignación duplicada (mismo docente y materia) también devuelve `400 BAD_REQUEST`.

---

## Requisitos previos

- **Python 3.8+**
- **MySQL 5.7+** (o MariaDB equivalente) en ejecución
- `pip` para instalar dependencias

---

## Instalación

```bash
# 1. Clona el repositorio
git clone <url-del-repo-backend>
cd <carpeta-del-repo>

# 2. (Recomendado) Crea y activa un entorno virtual
python -m venv venv
source venv/bin/activate        # En Windows: venv\Scripts\activate

# 3. Instala las dependencias
pip install Flask flask-cors mysql-connector-python
```

> Sugerencia: crea un archivo `requirements.txt` con el contenido siguiente para que la instalación sea reproducible:
>
> ```
> Flask
> flask-cors
> mysql-connector-python
> ```
>
> y luego instala con `pip install -r requirements.txt`.

---

## Base de datos

El backend espera una base de datos con tres tablas. Puedes crearla con este script (ajusta nombres/tipos a tu gusto):

```sql
CREATE DATABASE IF NOT EXISTS directorio;
USE directorio;

CREATE TABLE docentes (
    id     INT AUTO_INCREMENT PRIMARY KEY,
    nombre VARCHAR(100) NOT NULL,
    email  VARCHAR(100) NOT NULL UNIQUE
);

CREATE TABLE materias (
    id       INT AUTO_INCREMENT PRIMARY KEY,
    clave    VARCHAR(20)  NOT NULL UNIQUE,
    nombre   VARCHAR(100) NOT NULL,
    creditos INT NULL
);

CREATE TABLE docente_materia (
    docente_id INT NOT NULL,
    materia_id INT NOT NULL,
    PRIMARY KEY (docente_id, materia_id),
    FOREIGN KEY (docente_id) REFERENCES docentes(id) ON DELETE CASCADE,
    FOREIGN KEY (materia_id) REFERENCES materias(id) ON DELETE CASCADE
);
```

---

## Configuración

La conexión se controla con variables de entorno. Si no las defines, se usan estos valores por defecto:

| Variable | Por defecto | Descripción |
|----------|-------------|-------------|
| `DB_HOST` | `localhost` | Host del servidor MySQL. |
| `DB_USER` | `root` | Usuario de la base de datos. |
| `DB_PASSWORD` | `contrasena` | Contraseña del usuario. |
| `DB_NAME` | `directorio` | Nombre de la base de datos. |
| `DB_PORT` | `3306` | Puerto de MySQL. |

Ejemplo de configuración antes de arrancar:

```bash
export DB_HOST=localhost
export DB_USER=root
export DB_PASSWORD=mi_password
export DB_NAME=directorio
export DB_PORT=3306
```

(En Windows PowerShell usa `setx` o `$env:DB_USER="root"`.)

---

## Cómo ejecutarlo

```bash
python main.py
```

Al iniciar verás que Flask levanta el servidor en:

```
http://0.0.0.0:3000
```

La API queda disponible bajo `http://localhost:3000/api/v1`.

> El servidor arranca con `debug=True`, ideal para desarrollo (recarga automática y trazas de error). **No uses `debug=True` en producción**; para producción usa un servidor WSGI como `gunicorn` o `waitress`.

### Prueba rápida

```bash
# Listar docentes
curl http://localhost:3000/api/v1/docentes

# Crear un docente
curl -X POST http://localhost:3000/api/v1/docentes \
  -H "Content-Type: application/json" \
  -d '{"nombre":"Ada Lovelace","email":"ada@ejemplo.com"}'
```

---

## Conexión con el frontend

El repositorio del frontend apunta a esta API mediante una constante `API_URL`. Asegúrate de que esa URL coincida con la dirección donde corre este backend (por ejemplo `http://localhost:3000/api/v1` en desarrollo local).

---

## Estructura del proyecto

```
.
├── main.py          # Aplicación Flask con todos los endpoints
└── requirements.txt # Dependencias (recomendado crearlo)
```
