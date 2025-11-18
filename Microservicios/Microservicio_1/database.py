import mysql.connector
import os

def get_connection():
    conn = mysql.connector.connect(
        host=os.environ.get('DB_HOST', 'localhost'),
        port=int(os.environ.get('DB_PORT', 3306)),
        user=os.environ.get('DB_USER', 'root'),
        password=os.environ.get('DB_PASSWORD', '4787'),
        database=os.environ.get('DB_NAME', 'notificaciones_db')
    )
    return conn

def init_database():
    """Inicializa la base de datos y crea las tablas necesarias"""
    conn = get_connection()
    cursor = conn.cursor()
    
    # Crear tabla de notificaciones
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
    
    # Agregar columnas si no existen (migraciones)
    alter_statements = [
        "ALTER TABLE notificaciones ADD COLUMN user_email VARCHAR(255)",
        "ALTER TABLE notificaciones ADD COLUMN place_id INT",
        "ALTER TABLE notificaciones ADD COLUMN created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP"
    ]
    
    for stmt in alter_statements:
        try:
            cursor.execute(stmt)
        except Exception:
            pass  # Columna ya existe
    
    conn.commit()
    conn.close()
    print("✅ Base de datos de notificaciones inicializada correctamente")
