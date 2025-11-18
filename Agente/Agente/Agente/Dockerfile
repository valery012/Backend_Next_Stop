# ================================
# Dockerfile para el agente y bridge_api
# ================================
FROM python:3.10-slim

# Establecer directorio de trabajo
WORKDIR /app

# Copiar dependencias
COPY requirements.txt .

# Instalar dependencias
RUN pip install --no-cache-dir -r requirements.txt
RUN pip install pillow

# Copiar todo el código al contenedor
COPY . .

# Exponer el puerto donde corre el bridge_api
EXPOSE 9000

# Comando de ejecución
CMD ["uvicorn", "bridge_api:app", "--host", "0.0.0.0", "--port", "9000"]

