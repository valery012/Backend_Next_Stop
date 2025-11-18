from flask import Flask
from controllers.notificacion_controller import notificacion_bp
from database import init_database

app = Flask(__name__)

# Inicializar base de datos al arrancar
try:
    init_database()
except Exception as e:
    print(f"⚠️ Error inicializando base de datos: {e}")

app.register_blueprint(notificacion_bp)

if __name__ == "__main__":
    app.run(host='0.0.0.0', port=5005, debug=True)
