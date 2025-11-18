from database import get_connection
from models.notificacion import Notificacion

class NotificacionRepository:
    def _ensure_table(self):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS notificaciones (
                id INT AUTO_INCREMENT PRIMARY KEY,
                mensaje VARCHAR(500) NOT NULL,
                tipo VARCHAR(100) NOT NULL,
                estado VARCHAR(50) NOT NULL,
                user_email VARCHAR(255),
                place_id INT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        # Migraciones suaves (si columnas faltan)
        alter_statements = [
            "ALTER TABLE notificaciones ADD COLUMN user_email VARCHAR(255)",
            "ALTER TABLE notificaciones ADD COLUMN place_id INT",
        ]
        for stmt in alter_statements:
            try:
                cursor.execute(stmt)
            except Exception:
                pass
        conn.commit()
        conn.close()

    def guardar_notificacion(self, mensaje, tipo="general", user_email=None, place_id=None):
        self._ensure_table()
        conn = get_connection()
        cursor = conn.cursor()
        query = "INSERT INTO notificaciones (mensaje, tipo, estado, user_email, place_id) VALUES (%s, %s, %s, %s, %s)"
        cursor.execute(query, (mensaje, tipo, "pendiente", user_email, place_id))
        conn.commit()
        new_id = cursor.lastrowid
        cursor.execute("SELECT created_at FROM notificaciones WHERE id = %s", (new_id,))
        row = cursor.fetchone()
        created_at = row[0] if row else None
        conn.close()
        return Notificacion(new_id, mensaje, tipo, "pendiente", user_email, place_id, created_at)

    def listar_notificaciones(self):
        self._ensure_table()
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM notificaciones ORDER BY created_at DESC")
        rows = cursor.fetchall()
        conn.close()
        return [Notificacion(**row).to_dict() for row in rows]

    def listar_por_estado(self, estado):
        self._ensure_table()
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM notificaciones WHERE estado = %s ORDER BY created_at DESC", (estado,))
        rows = cursor.fetchall()
        conn.close()
        return [Notificacion(**row).to_dict() for row in rows]

    def listar_por_usuario(self, user_email):
        self._ensure_table()
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM notificaciones WHERE user_email = %s ORDER BY created_at DESC", (user_email,))
        rows = cursor.fetchall()
        conn.close()
        return [Notificacion(**row).to_dict() for row in rows]

    def obtener_notificacion_por_id(self, notificacion_id):
        self._ensure_table()
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM notificaciones WHERE id = %s", (notificacion_id,))
        row = cursor.fetchone()
        conn.close()
        return Notificacion(**row) if row else None

    def actualizar_estado(self, notificacion_id, nuevo_estado):
        self._ensure_table()
        conn = get_connection()
        cursor = conn.cursor()
        query = "UPDATE notificaciones SET estado = %s WHERE id = %s"
        cursor.execute(query, (nuevo_estado, notificacion_id))
        conn.commit()
        conn.close()
        return {"mensaje": f"Notificación {nuevo_estado}"}

    def eliminar_notificacion(self, notificacion_id):
        self._ensure_table()
        conn = get_connection()
        cursor = conn.cursor()
        query = "DELETE FROM notificaciones WHERE id = %s"
        cursor.execute(query, (notificacion_id,))
        conn.commit()
        conn.close()
        return True
