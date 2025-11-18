from flask import Flask
from controllers.solicitud_controller import solicitud_bp
from flask_cors import CORS

app = Flask(__name__)

# CORS para frontend Vite (localhost:5173+)
CORS(
    app,
    resources={r"/*": {"origins": "*"}},
    allow_headers=["Content-Type", "Accept"],
    methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
)

app.register_blueprint(solicitud_bp)

if __name__ == "__main__":
    app.run(host='0.0.0.0', port=5007, debug=True)
