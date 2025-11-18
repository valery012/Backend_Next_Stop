from fastapi import FastAPI
from pydantic import BaseModel
import json
import requests
import uvicorn

# Importar funciones del agente
from agent import interpretar_con_gemini, extraer_json, ejecutar_accion, intentar_parsear_accion

app = FastAPI()

# ================= CORS =================
from fastapi.middleware.cors import CORSMiddleware

origins = [
    "http://localhost:5173",      # Vite dev server (React/Vue)
    "http://127.0.0.1:5173",
    "http://localhost:63342",     # JetBrains IDE
    "http://127.0.0.1:63342",
    "http://localhost:5500",      # Live Server
    "http://127.0.0.1:5500"
]


app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ================= MODELOS =================
class UserMessage(BaseModel):
    message: str

# ================= ENDPOINT /chat =================
@app.post("/chat")
async def chat(msg: UserMessage):
    try:
        print(f"\n📩 MENSAJE RECIBIDO: {msg.message}")

        # Interpretar instrucción con Gemini
        respuesta = interpretar_con_gemini(msg.message)
        interpretado_crudo = respuesta.content
        interpretado_json = extraer_json(interpretado_crudo)
        accion = intentar_parsear_accion(interpretado_json)

        if isinstance(accion, dict) and 'error' in accion and len(accion) == 1:
            return {"type": "error", "data": accion['error']}
        if not isinstance(accion, dict) or 'modulo' not in accion or 'accion' not in accion:
            return {"type": "error", "data": "Salida del modelo inválida. Debe incluir 'modulo' y 'accion'."}

        print(f"🧠 Interpretado: {accion}")

        # Ejecutar acción real
        resultado = ejecutar_accion(accion)
        print(f"✅ Resultado real: {resultado}")

        # Detectar si el resultado es lista (para render cards)
        if isinstance(resultado, list):
            # Normalizar status null a PENDING para visualización
            for item in resultado:
                if isinstance(item, dict) and item.get('status') is None:
                    item['status'] = 'PENDING'
            return {
                "type": "cards",
                "modulo": accion.get("modulo", "general"),
                "data": resultado
            }
        
        # Si es un solo objeto con status null, también normalizar
        if isinstance(resultado, dict) and resultado.get('status') is None:
            resultado['status'] = 'PENDING'

        # Si solo es texto o mensaje simple
        if isinstance(resultado, dict) and "error" in resultado:
            return {"type": "error", "data": resultado["error"]}

        # Si no es lista ni error, es texto o dict simple
        return {"type": "text", "data": json.dumps(resultado, ensure_ascii=False, indent=2)}

    except Exception as e:
        print(f"⚠️ Error en /chat: {e}")
        return {"type": "error", "data": str(e)}

# ================= ENDPOINT ESTADO =================
@app.get("/estado")
async def estado():
    return {"status": "online", "precision": 92, "lugares": 48, "conocimiento": 95}

# ================= RUN =================
if __name__ == "__main__":
    uvicorn.run("bridge_api:app", host="127.0.0.1", port=9000, reload=True)
