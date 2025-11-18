from database import get_connection
from models.solicitud import Solicitud

class SolicitudRepository:

    def _ensure_table(self):
        """Crea la tabla 'solicitudes' si no existe."""
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS solicitudes (
                id INT AUTO_INCREMENT PRIMARY KEY,
                nombre VARCHAR(255) NOT NULL,
                categoria VARCHAR(100) NOT NULL,
                ubicacion VARCHAR(255) NOT NULL,
                estado VARCHAR(50) NOT NULL,
                user_email VARCHAR(255),
                latitude DECIMAL(10, 8),
                longitude DECIMAL(11, 8),
                photo_url VARCHAR(500)
            )
            """
        )
        # Agregar columna user_email si no existe (migración)
        try:
            cursor.execute(
                "ALTER TABLE solicitudes ADD COLUMN user_email VARCHAR(255)"
            )
            conn.commit()
        except:
            pass  # Columna ya existe
        
        # Agregar columnas latitude/longitude si no existen (migración)
        try:
            cursor.execute(
                "ALTER TABLE solicitudes ADD COLUMN latitude DECIMAL(10, 8)"
            )
            conn.commit()
        except:
            pass  # Columna ya existe
        
        try:
            cursor.execute(
                "ALTER TABLE solicitudes ADD COLUMN longitude DECIMAL(11, 8)"
            )
            conn.commit()
        except:
            pass  # Columna ya existe

        # Agregar columna photo_url si no existe
        try:
            cursor.execute(
                "ALTER TABLE solicitudes ADD COLUMN photo_url VARCHAR(500)"
            )
            conn.commit()
        except:
            pass
        
        conn.commit()
        conn.close()

    # Listar todas las solicitudes
    def obtener_todas(self):
        self._ensure_table()
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM solicitudes")
        rows = cursor.fetchall()
        conn.close()
        return [Solicitud(**row).to_dict() for row in rows]

    # Obtener solicitud por ID
    def obtener_por_id(self, id):
        self._ensure_table()
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM solicitudes WHERE id = %s", (id,))
        row = cursor.fetchone()
        conn.close()
        return Solicitud(**row).to_dict() if row else None

    # Crear una nueva solicitud
    def crear(self, data):
        self._ensure_table()
        conn = get_connection()
        cursor = conn.cursor()
        user_email = data.get("user_email")
        latitude = data.get("latitude")
        longitude = data.get("longitude")
        photo_url = data.get("photo_url")
        query = "INSERT INTO solicitudes (nombre, categoria, ubicacion, estado, user_email, latitude, longitude, photo_url) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)"
        cursor.execute(query, (data["nombre"], data["categoria"], data["ubicacion"], "pendiente", user_email, latitude, longitude, photo_url))
        conn.commit()
        nuevo_id = cursor.lastrowid
        conn.close()
        return {"mensaje": "Solicitud creada con éxito", "id": nuevo_id}
    
    # Actualizar estado de una solicitud
    def actualizar_estado(self, id, nuevo_estado):
        self._ensure_table()
        conn = get_connection()
        cursor = conn.cursor()
        query = "UPDATE solicitudes SET estado = %s WHERE id = %s"
        cursor.execute(query, (nuevo_estado, id))
        conn.commit()
        conn.close()
        return {"mensaje": f"Solicitud {nuevo_estado}"}
    
    # Obtener solicitudes por estado
    def obtener_por_estado(self, estado):
        self._ensure_table()
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM solicitudes WHERE estado = %s", (estado,))
        rows = cursor.fetchall()
        conn.close()
        return [Solicitud(**row).to_dict() for row in rows]
    
    # Eliminar una solicitud
    def eliminar(self, id):
        self._ensure_table()
        conn = get_connection()
        cursor = conn.cursor()
        query = "DELETE FROM solicitudes WHERE id = %s"
        cursor.execute(query, (id,))
        conn.commit()
        conn.close()
        return {"mensaje": "Solicitud eliminada"}
    
    # Obtener solicitudes por usuario y estado
    def obtener_por_usuario_estado(self, user_email, estado):
        self._ensure_table()
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM solicitudes WHERE user_email = %s AND estado = %s", (user_email, estado))
        rows = cursor.fetchall()
        conn.close()
        return [Solicitud(**row).to_dict() for row in rows]
    
    # Obtener todas las solicitudes de un usuario
    def obtener_por_usuario(self, user_email):
        self._ensure_table()
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM solicitudes WHERE user_email = %s", (user_email,))
        rows = cursor.fetchall()
        conn.close()
        return [Solicitud(**row).to_dict() for row in rows]
