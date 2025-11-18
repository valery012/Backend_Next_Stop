import asyncio
import json
import requests
import re  # Para extracción de JSON
import os
from mirascope.core.gemini import gemini_call
import google.generativeai as genai

# Configurar API KEY de Gemini
genai.configure(api_key=os.getenv("GEMINI_API_KEY", "AIzaSyBnkvmMzgrxBBU5MojGCvaKYEiEJDRuljA"))

# ================= BASE URLs =================
# Detectar automáticamente si estamos en Docker
def is_running_in_docker():
    """Detecta si el script está corriendo dentro de un contenedor Docker.
    Métodos:
    - Presencia de archivo '/.dockerenv' (fiable en la mayoría de imágenes)
    - Contenido de '/proc/1/cgroup' conteniendo 'docker' o 'containerd'
    """
    try:
        # Indicador más fiable
        if os.path.exists('/.dockerenv'):
            return True
        # Fallback por cgroup
        with open('/proc/1/cgroup', 'r') as f:
            data = f.read().lower()
            return ('docker' in data) or ('containerd' in data)
    except Exception:
        return False

# Auto-detectar o usar variable de entorno
USE_DOCKER_NETWORK = os.getenv("USE_DOCKER_NETWORK", "auto").lower()
if USE_DOCKER_NETWORK == "auto":
    USE_DOCKER_NETWORK = is_running_in_docker()
else:
    USE_DOCKER_NETWORK = USE_DOCKER_NETWORK == "true"

if USE_DOCKER_NETWORK:
    # URLs para ejecución dentro de la red de Docker
    BASE_URL_SOLICITUDES = "http://solicitudes:5007/solicitudes"
    BASE_URL_NOTIFICACIONES = "http://notificaciones:5005/notificaciones"
    BASE_URL_ADMINS = "http://admins:8080/api/admins"
    BASE_URL_LUGARES = "http://lugares:8082/api/places"
    BASE_URL_USUARIOS = "http://users:8083/api/users"
    BASE_URL_AUTH = "http://auth:8085/auth"
    print("🐳 Usando red Docker (nombres de servicios)")
else:
    # URLs para ejecución local (fuera de Docker)
    BASE_URL_SOLICITUDES = "http://localhost:5007/solicitudes"
    BASE_URL_NOTIFICACIONES = "http://localhost:5005/notificaciones"
    BASE_URL_ADMINS = "http://localhost:8080/api/admins"
    BASE_URL_LUGARES = "http://localhost:8082/api/places"
    BASE_URL_USUARIOS = "http://localhost:8083/api/users"
    BASE_URL_AUTH = "http://localhost:8085/auth"
    print("💻 Usando localhost (ejecución local)")

# ================= PROMPT =================
PLANTILLA_PROMPT = """
Eres un asistente JSON para una aplicación de lugares turísticos. 

⚠️ CRÍTICO: SIEMPRE responde SOLO con JSON válido. NO uses variables de Python (como tipo, nombre_var). 
Todos los valores deben estar entre comillas si son strings: "valor" NO valor

Arquitectura:
- USUARIOS: Crean SOLICITUDES (estado: pendiente) con datos del lugar
- ADMIN: Ve solicitudes pendientes y decide:
  * ACEPTA → Se crea LUGAR automáticamente (status: ACCEPTED) + solicitud → aceptada
  * RECHAZA → Solicitud → rechazada (NO se crea lugar)
- LUGARES: Solo se crean cuando admin aprueba una solicitud
- Estados: Solicitudes (pendiente/aceptada/rechazada), Lugares (PENDING/ACCEPTED/REJECTED)

FORMATO JSON OBLIGATORIO:

EJEMPLOS CONCRETOS (copia la estructura exacta):

1. LISTAR lugares aceptados:
{{"modulo": "lugares", "accion": "aceptadas"}}

2. LISTAR lugares pendientes:
{{"modulo": "lugares", "accion": "pendientes"}}

3. CREAR nueva solicitud de lugar (usuario):
{{"modulo": "solicitudes", "accion": "crear", "data": {{"nombre": "Café Secreto", "categoria": "restaurant", "ubicacion": "Centro", "estado": "pendiente"}}}}

4. APROBAR solicitud (admin - esto crea el lugar automáticamente):
{{"modulo": "solicitudes", "accion": "aprobar", "id": 5}}

4b. APROBAR solicitud por nombre (busca automáticamente):
{{"modulo": "solicitudes", "accion": "aprobar", "nombre": "Café Secreto"}}

5. RECHAZAR solicitud por ID:
{{"modulo": "solicitudes", "accion": "rechazar", "id": 5}}

6. OBTENER detalles de un lugar:
{{"modulo": "lugares", "accion": "obtener", "id": 3}}

7. LISTAR usuarios:
{{"modulo": "usuarios", "accion": "listar"}}

8. LISTAR administradores:
{{"modulo": "admins", "accion": "listar"}}

REGLAS:
1. SIEMPRE devuelve JSON válido con estructura {{"modulo": "...", "accion": "...", ...}}
2. Para crear lugares usa módulo "solicitudes" con estado "pendiente"
3. Para APROBAR/RECHAZAR usa módulo "solicitudes" (NO "lugares")
4. Si el usuario dice "acepta el lugar X" → {{"modulo": "solicitudes", "accion": "aprobar", "nombre": "X"}}
5. Si el usuario pide "usuarios" o "dame los usuarios" → {{"modulo": "usuarios", "accion": "listar"}}
6. NO inventes IDs, usa "nombre" si no tienes el ID
7. Si falta información, pide al usuario que complete los datos necesarios
8. NUNCA uses variables sin comillas en el JSON (ej: tipo debe ser "tipo")

# SOLICITUDES (nombre*, categoria*, ubicacion*, estado*)
{{ "modulo": "solicitudes", "accion": "listar" }}
{{ "modulo": "solicitudes", "accion": "pendientes" }}
{{ "modulo": "solicitudes", "accion": "aceptadas" }}
{{ "modulo": "solicitudes", "accion": "rechazadas" }}
{{ "modulo": "solicitudes", "accion": "crear", "data": {{"nombre": "Parque Central", "categoria": "Natural", "ubicacion": "Centro Ciudad", "estado": "pendiente"}} }}
{{ "modulo": "solicitudes", "accion": "actualizar", "id": 3, "data": {{"estado": "aceptada"}} }}
{{ "modulo": "solicitudes", "accion": "eliminar", "id": 3 }}

# NOTIFICACIONES (mensaje*, tipo default=general, estado default=pendiente)
{{ "modulo": "notificaciones", "accion": "listar" }}
{{ "modulo": "notificaciones", "accion": "obtener", "id": 2 }}
{{ "modulo": "notificaciones", "accion": "estado", "estado": "pendiente" }}
{{ "modulo": "notificaciones", "accion": "crear", "data": {{"mensaje": "Nueva solicitud pendiente", "tipo": "info", "estado": "pendiente"}} }}
{{ "modulo": "notificaciones", "accion": "actualizar", "id": 2, "data": {{"estado": "enviada"}} }}  // Cambia estado
{{ "modulo": "notificaciones", "accion": "eliminar", "id": 2 }}

# Para ADMINS (campos: name*, email*, gender, phone_number, street, number, neighborhood, city, postal_code; * = NOT NULL. ID es UUID auto)
{{ "modulo": "admins", "accion": "listar" }}
{{ "modulo": "admins", "accion": "obtener", "id": "uuid-admin" }}
{{ "modulo": "admins", "accion": "crear", "data": {{"name": "Juan Pérez", "email": "juan@ejemplo.com", "gender": "masculino", "phone_number": "123456789", "street": "Calle Principal", "number": "123", "neighborhood": "Centro", "city": "Madrid", "postal_code": "28001"}} }}
{{ "modulo": "admins", "accion": "actualizar", "id": "uuid-admin", "data": {{"name": "Juan Pérez Actualizado", "phone_number": "987654321"}} }}  // Parcial
{{ "modulo": "admins", "accion": "eliminar", "id": "uuid-admin" }}

# LUGARES (name*, description, status* = PENDING|ACCEPTED|REJECTED) - NO crear directo
{{ "modulo": "lugares", "accion": "listar" }}
{{ "modulo": "lugares", "accion": "obtener", "id": 5 }}
{{ "modulo": "lugares", "accion": "pendientes" }}
{{ "modulo": "lugares", "accion": "aceptadas" }}
{{ "modulo": "lugares", "accion": "rechazadas" }}
{{ "modulo": "lugares", "accion": "aceptar", "id": 5 }}
{{ "modulo": "lugares", "accion": "rechazar", "id": 5 }}
{{ "modulo": "lugares", "accion": "eliminar", "id": 5 }}

# Para USUARIOS (campos: name*, email*, gender, phone_number, street, number, neighborhood, city, postal_code; * = NOT NULL. ID es UUID auto)
{{ "modulo": "usuarios", "accion": "listar" }}
{{ "modulo": "usuarios", "accion": "obtener", "id": "uuid-usuario" }}
{{ "modulo": "usuarios", "accion": "crear", "data": {{"name": "Ana Gómez", "email": "ana@ejemplo.com", "gender": "femenino", "phone_number": "987654321", "street": "Calle Secundaria", "number": "456", "neighborhood": "Norte", "city": "Barcelona", "postal_code": "08001"}} }}
{{ "modulo": "usuarios", "accion": "actualizar", "id": "uuid-usuario", "data": {{"city": "Valencia", "phone_number": "123123123"}} }}  // Parcial
{{ "modulo": "usuarios", "accion": "eliminar", "id": "uuid-usuario" }}
{{ "modulo": "usuarios", "accion": "buscar_por_nombre", "nombre": "Ana" }}  // Busca usuarios por nombre

Instrucción: {instruccion}
"""

# Gemini
@gemini_call(model="models/gemini-2.5-flash")
def interpretar_con_gemini(texto: str) -> str:
    return PLANTILLA_PROMPT.format(instruccion=texto)


# ================= FUNCIÓN PARA EXTRAER JSON =================
def extraer_json(texto: str) -> str:
    """
    Extrae el contenido JSON de una respuesta que podría estar envuelta en bloques de código Markdown
    como ```json ... ```.
    """
    # Buscar bloques ```json ... ```
    match = re.search(r'```json\s*(.*?)\s*```', texto, re.DOTALL | re.IGNORECASE)
    if match:
        return match.group(1).strip()
    
    # Si no hay bloque, buscar cualquier bloque de código genérico
    match = re.search(r'```\s*(.*?)\s*```', texto, re.DOTALL)
    if match:
        return match.group(1).strip()
    
    # Si no hay bloques, devolver el texto limpio
    return texto.strip()

# ================= VALIDACIÓN / FALLBACK =================
def intentar_parsear_accion(crudo: str):
    """Intenta obtener un dict accion desde texto crudo incluso si viene mal formateado.
    Reglas:
    - Detecta el token trivial "accion" (con o sin comillas/backticks) y devuelve error estructurado
    - Si crudo ya es JSON válido -> retornar dict
    - Si contiene pares tipo modulo: xxx, accion: yyy sin llaves -> construir JSON
    - Si falla todo -> mensaje de error
    """
    crudo_strip = crudo.strip()
    # Normalización básica para detectar casos como '"accion"', "'accion'", ```accion```
    simple_token = re.sub(r"[\s`'\"]+", "", crudo_strip.lower())

    # Detectar antes de intentar json.loads para capturar "accion" (que json.loads convertiría a string)
    if simple_token == "accion" or re.fullmatch(r'[\"\']?accion[\"\']?', crudo_strip, re.IGNORECASE):
        return {"error": "Respuesta incompleta del modelo: falta modulo y datos. Reformula tu instrucción con un verbo y el nombre del lugar."}

    # Sanitizar JSON: Envolver valores sin comillas en strings
    # Buscar patrones como: "key": value (sin comillas en value)
    sanitized = re.sub(r':\s*([a-zA-Z_][a-zA-Z0-9_]*)\s*([,}])', r': "\1"\2', crudo_strip)
    
    # Intento directo con JSON sanitizado
    try:
        return json.loads(sanitized)
    except Exception:
        pass
    
    # Intento directo con original
    try:
        return json.loads(crudo_strip)
    except Exception:
        pass

    # Buscar modulo y accion con regex suelta
    modulo_match = re.search(r'modulo\s*[:=]\s*"?([a-zA-Z_]+)"?', crudo_strip)
    accion_match = re.search(r'accion\s*[:=]\s*"?([a-zA-Z_]+)"?', crudo_strip)
    data_match = re.search(r'data\s*[:=]\s*(\{.*\})', crudo_strip)
    id_match = re.search(r'id\s*[:=]\s*"?([0-9A-Za-z\-]+)"?', crudo_strip)

    if modulo_match and accion_match:
        accion_dict = {
            "modulo": modulo_match.group(1),
            "accion": accion_match.group(1)
        }
        if id_match:
            accion_dict["id"] = id_match.group(1)
        if data_match:
            try:
                accion_dict["data"] = json.loads(data_match.group(1))
            except Exception:
                pass
        return accion_dict

    # Intento de extraer bloque JSON entre llaves
    bloque = re.search(r'(\{.*\})', crudo_strip, re.DOTALL)
    if bloque:
        try:
            return json.loads(bloque.group(1))
        except Exception:
            return {"error": "Bloque JSON detectado pero inválido. Reformula tu instrucción de manera más clara."}

    return {"error": "No se pudo interpretar la respuesta del modelo. Por favor reformula: ej. 'crea un lugar con nombre X categoría Y ubicación Z'."}


# ================= EJECUTAR ACCIÓN =================
def ejecutar_accion(accion: dict):
    print(f"DEBUG: Iniciando ejecución de acción: {accion}")  # Debug
    
    try:
        modulo = accion.get("modulo")
        accion_tipo = accion.get("accion")
        print(f"DEBUG: Módulo: {modulo}, Acción: {accion_tipo}")  # Debug

        # ----- SOLICITUDES -----
        if modulo == "solicitudes":
            url_base = BASE_URL_SOLICITUDES
            
            # --- Listar solicitudes pendientes ---
            if accion_tipo == "pendientes":
                url = f"{url_base}/pendientes"
                print(f"DEBUG: Haciendo GET a {url}")
                response = requests.get(url, timeout=5)
                response.raise_for_status()
                return response.json()
            
            # --- Listar solicitudes ---
            if accion_tipo == "listar":
                url = url_base
                print(f"DEBUG: Haciendo GET a {url}")
                response = requests.get(url, timeout=5)
                response.raise_for_status()
                return response.json()
            
            # --- Listar solicitudes aceptadas ---
            if accion_tipo == "aceptadas":
                url = f"{url_base}/aceptadas"
                print(f"DEBUG: Haciendo GET a {url}")
                response = requests.get(url, timeout=5)
                response.raise_for_status()
                return response.json()
            
            # --- Listar solicitudes rechazadas ---
            if accion_tipo == "rechazadas":
                url = f"{url_base}/rechazadas"
                print(f"DEBUG: Haciendo GET a {url}")
                response = requests.get(url, timeout=5)
                response.raise_for_status()
                return response.json()
            
            # --- Obtener solicitud por ID ---
            if accion_tipo == "obtener":
                id_val = accion.get('id')
                if not id_val:
                    return {"error": "ID requerido para 'obtener'"}
                url = f"{url_base}/{id_val}"
                print(f"DEBUG: Haciendo GET a {url}")
                response = requests.get(url, timeout=5)
                response.raise_for_status()
                return response.json()
            
            # --- Crear solicitud ---
            if accion_tipo == "crear":
                data = accion.get("data", {})
                if not all(key in data for key in ['nombre', 'categoria', 'ubicacion', 'estado']):
                    return {"error": "Faltan campos obligatorios para solicitudes: nombre, categoria, ubicacion, estado"}
                print(f"DEBUG: Haciendo POST a {url_base} con data: {data}")
                response = requests.post(url_base, json=data, timeout=5)
                response.raise_for_status()
                return response.json()
            
            # --- Actualizar solicitud ---
            if accion_tipo == "actualizar":
                id_val = accion.get('id')
                data = accion.get("data", {})
                if not id_val:
                    return {"error": "ID requerido para 'actualizar'"}
                if not data:
                    return {"error": "Datos requeridos para 'actualizar' (al menos un campo)"}
                valid_keys = ['nombre', 'categoria', 'ubicacion', 'estado']
                data = {k: v for k, v in data.items() if k in valid_keys}
                if not data:
                    return {"error": "No hay campos válidos para actualizar en solicitudes"}
                url = f"{url_base}/{id_val}"
                print(f"DEBUG: Haciendo PUT a {url} con data: {data}")
                response = requests.put(url, json=data, timeout=5)
                response.raise_for_status()
                return response.json()
            
            # --- Eliminar solicitud ---
            if accion_tipo == "eliminar":
                id_val = accion.get('id')
            # --- Aprobar solicitud (ADMIN) - Crea lugar automáticamente ---
            if accion_tipo in ["aprobar", "approve", "aceptar", "accept"]:
                id_val = accion.get('id')
                if not id_val:
                    # Intentar buscar por nombre en solicitudes pendientes
                    nombre = accion.get('nombre') or accion.get('name')
                    if nombre:
                        try:
                            r = requests.get(f"{url_base}/pendientes", timeout=5)
                            r.raise_for_status()
                            pendientes = r.json() if isinstance(r.json(), list) else []
                            nombre_lower = str(nombre).strip().lower()
                            # Buscar coincidencia exacta o parcial
                            for sol in pendientes:
                                sol_nombre = (sol.get('nombre') or '').strip().lower()
                                if nombre_lower == sol_nombre or nombre_lower in sol_nombre:
                                    id_val = sol.get('id')
                                    print(f"DEBUG: Solicitud '{nombre}' encontrada con ID {id_val}")
                                    break
                            if not id_val:
                                return {"error": f"No se encontró solicitud pendiente con nombre '{nombre}'"}
                        except Exception as e:
                            return {"error": f"Error buscando solicitud por nombre: {str(e)}"}
                    else:
                        return {"error": "ID o nombre requerido para 'aprobar'"}
                url = f"{url_base}/{id_val}/aprobar"
                print(f"DEBUG: Haciendo PUT a {url} (esto creará el lugar)")
                response = requests.put(url, json={}, timeout=10)
                response.raise_for_status()
                return response.json()
            
            # --- Actualizar solicitud ---
            if accion_tipo == "actualizar":
                id_val = accion.get('id')
                data = accion.get("data", {})
                if not id_val:
                    return {"error": "ID requerido para 'actualizar'"}
                if not data:
                    return {"error": "Datos requeridos para 'actualizar' (al menos un campo)"}
                valid_keys = ['nombre', 'categoria', 'ubicacion', 'estado']
                data = {k: v for k, v in data.items() if k in valid_keys}
                if not data:
                    return {"error": "No hay campos válidos para actualizar en solicitudes"}
                url = f"{url_base}/{id_val}"
                print(f"DEBUG: Haciendo PUT a {url} con data: {data}")
                response = requests.put(url, json=data, timeout=5)
                response.raise_for_status()
                return response.json()
            
        if modulo == "notificaciones":
            url_base = BASE_URL_NOTIFICACIONES
            # -- Obtener notificación por ID ---
            if accion_tipo == "obtener":
                id_val = accion.get('id')
                if not id_val:
                    return {"error": "ID requerido para 'obtener'"}
                url = f"{url_base}/{id_val}"
                print(f"DEBUG: Haciendo GET a {url}")
                response = requests.get(url, timeout=5)
                response.raise_for_status()
                return response.json()
            
            # --- Listar notificaciones por estado ---
            if accion_tipo == "estado":
                estado = accion.get('estado')
                if not estado:
                    return {"error": "Estado requerido para 'estado'"}
                url = f"{url_base}/estado/{estado}"
                print(f"DEBUG: Haciendo GET a {url}")
                response = requests.get(url, timeout=5)
                response.raise_for_status()
                return response.json()
            
            # --- Crear notificación ---
            if accion_tipo == "crear":
                data = accion.get("data", {})
                if 'mensaje' not in data:
                    return {"error": "Falta campo obligatorio para notificaciones: mensaje"}
                data.setdefault('tipo', 'general')
                data.setdefault('estado', 'pendiente')
                print(f"DEBUG: Haciendo POST a {url_base} con data: {data}")
                response = requests.post(url_base, json=data, timeout=5)
                response.raise_for_status()
                return response.json()

            # --- Actualizar estado de notificación ---
            if accion_tipo == "actualizar":
                id_val = accion.get('id')
                data = accion.get("data", {})
                if not id_val:
                    return {"error": "ID requerido para 'actualizar'"}
                if not data:
                    return {"error": "Datos requeridos para 'actualizar'"}
                valid_keys = ['mensaje', 'tipo', 'estado']
                data = {k: v for k, v in data.items() if k in valid_keys}
                if not data:
                    return {"error": "No hay campos válidos para actualizar en notificaciones"}
                url = f"{url_base}/{id_val}"
                print(f"DEBUG: Haciendo PUT a {url} con data: {data}")
                response = requests.put(url, json=data, timeout=5)
                response.raise_for_status()
                return response.json()
            
            # --- Eliminar notificación ---
            if accion_tipo == "eliminar":
                id_val = accion.get('id')
                if not id_val:
                    return {"error": "ID requerido para 'eliminar'"}
                url = f"{url_base}/{id_val}"
                print(f"DEBUG: Haciendo DELETE a {url}")
                response = requests.delete(url, timeout=5)
                response.raise_for_status()
                return {"message": f"Notificación ID {id_val} eliminada exitosamente"}

        # ----- ADMINS -----
        if modulo == "admins":
            url_base = BASE_URL_ADMINS

            # --- Listar admins ---
            if accion_tipo == "listar":
                url = url_base
                print(f"DEBUG: Haciendo GET a {url}")
                response = requests.get(url, timeout=5)
                response.raise_for_status()
                return response.json()
            
            # --- Obtener admin por ID ---
            if accion_tipo == "obtener":
                id_val = accion.get('id')
                if not id_val:
                    return {"error": "ID requerido para 'obtener'"}
                url = f"{url_base}/{id_val}"
                print(f"DEBUG: Haciendo GET a {url}")
                response = requests.get(url, timeout=5)
                response.raise_for_status()
                return response.json()
            
            # --- Crear admin ---
            if accion_tipo == "crear":
                data = accion.get("data", {})
                if not all(key in data for key in ['name', 'email']):
                    return {"error": "Faltan campos obligatorios para admins: name, email"}
                print(f"DEBUG: Haciendo POST a {url_base} con data: {data}")
                response = requests.post(url_base, json=data, timeout=5)
                response.raise_for_status()
                return response.json()

            # --- Actualizar admin ---
            if accion_tipo == "actualizar":
                id_val = accion.get('id')
                data = accion.get("data", {})
                if not id_val:
                    return {"error": "ID requerido para 'actualizar'"}
                if not data:
                    return {"error": "Datos requeridos para 'actualizar'"}
                valid_keys = ['name', 'gender', 'email', 'phone_number', 'street', 'number', 'neighborhood', 'city', 'postal_code']
                data = {k: v for k, v in data.items() if k in valid_keys}
                if not data:
                    return {"error": "No hay campos válidos para actualizar en admins"}
                url = f"{url_base}/{id_val}"
                print(f"DEBUG: Haciendo PUT a {url} con data: {data}")
                response = requests.put(url, json=data, timeout=5)
                response.raise_for_status()
                return response.json()

            # --- Eliminar admin ---
            if accion_tipo == "eliminar":
                id_val = accion.get('id')
                if not id_val:
                    return {"error": "ID requerido para 'eliminar'"}
                url = f"{url_base}/{id_val}"
                print(f"DEBUG: Haciendo DELETE a {url}")
                response = requests.delete(url, timeout=5)
                response.raise_for_status()
                return {"message": f"Admin ID {id_val} eliminado exitosamente"}

        # Utilidades internas para LUGARES
        def _is_placeholder(val) -> bool:
            if not isinstance(val, str):
                return False
            return 'ID_' in val or 'ID' in val or '[' in val or ']' in val

        def _find_place_id_by_name(name: str):
            try:
                url = BASE_URL_LUGARES
                r = requests.get(url, timeout=5)
                r.raise_for_status()
                items = r.json() if isinstance(r.json(), list) else []
                name_l = name.strip().lower()
                # Búsqueda exacta primero
                for it in items:
                    it_name = (it.get('name') or it.get('nombre') or '').strip().lower()
                    if it_name == name_l:
                        return it.get('id')
                # Fallback contiene
                for it in items:
                    it_name = (it.get('name') or it.get('nombre') or '').strip().lower()
                    if name_l in it_name:
                        return it.get('id')
            except Exception as e:
                print(f"DEBUG: Error resolviendo ID por nombre: {e}")
            return None

        # ----- LUGARES -----
        if modulo == "lugares":
            url_base = BASE_URL_LUGARES

            # --- Listar lugares ---
            if accion_tipo == "listar":
                url = url_base
                print(f"DEBUG: Haciendo GET a {url}")
                response = requests.get(url, timeout=5)
                response.raise_for_status()
                return response.json()

            # --- Obtener lugar por ID o nombre ---
            if accion_tipo == "obtener":
                id_val = accion.get('id')
                # Si no hay ID pero hay nombre, resolver por nombre
                if not id_val or _is_placeholder(str(id_val)):
                    name = accion.get('name') or accion.get('nombre')
                    if name:
                        id_res = _find_place_id_by_name(str(name))
                        if not id_res:
                            return {"error": f"No se encontró lugar con nombre '{name}'"}
                        id_val = id_res
                    else:
                        return {"error": "ID o name requerido para 'obtener'"}
                url = f"{url_base}/{id_val}"
                print(f"DEBUG: Haciendo GET a {url}")
                response = requests.get(url, timeout=5)
                response.raise_for_status()
                return response.json()
            
            # --- Listar lugares pendientes ---
            if accion_tipo == "pendientes":
                # Endpoint real del microservicio: /pending
                url = f"{url_base}/pending"
                print(f"DEBUG: Haciendo GET a {url}")
                response = requests.get(url, timeout=5)
                response.raise_for_status()
                return response.json()

            # --- Listar lugares aceptados ---
            if accion_tipo == "aceptadas":
                # Endpoint real: /accepted
                url = f"{url_base}/accepted"
                print(f"DEBUG: Haciendo GET a {url}")
                response = requests.get(url, timeout=5)
                response.raise_for_status()
                return response.json()
            # --- Crear lugar PROHIBIDO - Solo admin mediante aprobación de solicitud ---
            if accion_tipo == "crear":
                return {"error": "No se pueden crear lugares directamente. Los usuarios deben crear SOLICITUDES que el admin aprueba. Usa: módulo=solicitudes, acción=crear"}
            
            # --- Actualizar lugar ---
            if accion_tipo == "actualizar":
                id_val = accion.get('id')
                data = accion.get("data", {})
                if not id_val:
                    return {"error": "ID requerido para 'actualizar'"}
                if not data:
                    return {"error": "Datos requeridos para 'actualizar'"}
                valid_keys = ['name', 'description', 'status']
                data = {k: v for k, v in data.items() if k in valid_keys}
                # Mapear posibles sinónimos español<->inglés hacia INGLÉS (lo que espera Lugares)
                if 'status' in data:
                    mapping_status = {
                        'PENDING': 'PENDING',
                        'ACCEPTED': 'ACCEPTED',
                        'REJECTED': 'REJECTED',
                        'PENDIENTE': 'PENDING',
                        'ACEPTADO': 'ACCEPTED',
                        'RECHAZADO': 'REJECTED'
                    }
                    val = str(data['status']).upper()
                    if val not in mapping_status:
                        return {"error": "Status inválido: usa PENDING | ACCEPTED | REJECTED"}
                    data['status'] = mapping_status[val]
                if not data:
                    return {"error": "No hay campos válidos para actualizar en lugares"}
                url = f"{url_base}/{id_val}"
                print(f"DEBUG: Haciendo PUT a {url} con data: {data}")
                response = requests.put(url, json=data, timeout=5)
                response.raise_for_status()
                return response.json()
            
            # --- Eliminar lugar ---
            if accion_tipo == "eliminar":
                id_val = accion.get('id')
                if not id_val:
                    return {"error": "ID requerido para 'eliminar'"}
                url = f"{url_base}/{id_val}"
                print(f"DEBUG: Haciendo DELETE a {url}")
                response = requests.delete(url, timeout=5)
                response.raise_for_status()
                return {"message": f"Lugar ID {id_val} eliminado exitosamente"}

            # --- Aceptar lugar (acción dedicada) ---
            if accion_tipo in ["aceptar", "accept"]:
                id_val = accion.get('id')
                if not id_val or _is_placeholder(str(id_val)):
                    # Intentar por nombre
                    name = accion.get('name') or accion.get('nombre')
                    if name:
                        id_res = _find_place_id_by_name(str(name))
                        if not id_res:
                            return {"error": f"No se pudo resolver el ID del lugar con nombre '{name}'"}
                        id_val = id_res
                    else:
                        # Fallback: si solo hay un pendiente, úsalo
                        try:
                            r = requests.get(f"{url_base}/pending", timeout=5)
                            r.raise_for_status()
                            pending = r.json() if isinstance(r.json(), list) else []
                            if len(pending) == 1:
                                id_val = pending[0].get('id')
                            else:
                                return {"error": "ID o name requerido para 'aceptar'"}
                        except Exception:
                            return {"error": "ID o name requerido para 'aceptar'"}
                url = f"{url_base}/{id_val}/accept"
                print(f"DEBUG: Haciendo POST a {url}")
                response = requests.post(url, timeout=5)
                response.raise_for_status()
                return {"message": f"Lugar ID {id_val} aceptado", "status": "ACCEPTED"}

            # --- Rechazar lugar (acción dedicada) ---
            if accion_tipo in ["rechazar", "reject"]:
                id_val = accion.get('id')
                if not id_val or _is_placeholder(str(id_val)):
                    name = accion.get('name') or accion.get('nombre')
                    if name:
                        id_res = _find_place_id_by_name(str(name))
                        if not id_res:
                            return {"error": f"No se pudo resolver el ID del lugar con nombre '{name}'"}
                        id_val = id_res
                    else:
                        # Fallback: si solo hay un pendiente, úsalo
                        try:
                            r = requests.get(f"{url_base}/pending", timeout=5)
                            r.raise_for_status()
                            pending = r.json() if isinstance(r.json(), list) else []
                            if len(pending) == 1:
                                id_val = pending[0].get('id')
                            else:
                                return {"error": "ID o name requerido para 'rechazar'"}
                        except Exception:
                            return {"error": "ID o name requerido para 'rechazar'"}
                url = f"{url_base}/{id_val}/reject"
                print(f"DEBUG: Haciendo POST a {url}")
                response = requests.post(url, timeout=5)
                response.raise_for_status()
                return {"message": f"Lugar ID {id_val} rechazado", "status": "REJECTED"}

        # ----- USUARIOS -----
        if modulo == "usuarios":
            url_base = BASE_URL_USUARIOS

            # --- Listar usuarios ---
            if accion_tipo == "listar":
                # Primero intentar desde Users microservice
                url = url_base
                print(f"DEBUG: Haciendo GET a {url}")
                response = requests.get(url, timeout=5)
                response.raise_for_status()
                usuarios = response.json()
                
                # Si está vacío, consultar Auth como fallback
                if not usuarios or len(usuarios) == 0:
                    print(f"DEBUG: Users vacío, consultando Auth como fallback")
                    auth_url = f"{BASE_URL_AUTH}/accounts"
                    try:
                        auth_response = requests.get(auth_url, timeout=5)
                        if auth_response.status_code == 200:
                            accounts = auth_response.json()
                            # Transformar formato de Auth a formato de Users
                            usuarios = []
                            for acc in accounts:
                                usuarios.append({
                                    "id": acc.get("id"),
                                    "email": acc.get("email"),
                                    "name": acc.get("email").split("@")[0],  # Extraer nombre del email
                                    "role": acc.get("role", "USER")
                                })
                            print(f"DEBUG: Obtenidos {len(usuarios)} usuarios desde Auth")
                    except Exception as e:
                        print(f"DEBUG: Error consultando Auth: {e}")
                
                return usuarios
            
            # --- Obtener usuario por ID ---
            if accion_tipo == "obtener":
                id_val = accion.get('id')
                if not id_val:
                    return {"error": "ID requerido para 'obtener'"}
                url = f"{url_base}/{id_val}"
                print(f"DEBUG: Haciendo GET a {url}")
                response = requests.get(url, timeout=5)
                response.raise_for_status()
                return response.json()
            
            # --- Crear usuario ---
            if accion_tipo == "crear":
                data = accion.get("data", {})
                if not all(key in data for key in ['name', 'email']):
                    return {"error": "Faltan campos obligatorios para usuarios: name, email"}
                print(f"DEBUG: Haciendo POST a {url_base} con data: {data}")
                response = requests.post(url_base, json=data, timeout=5)
                response.raise_for_status()
                return response.json()

            # --- Actualizar usuario ---
            if accion_tipo == "actualizar":
                id_val = accion.get('id')
                data = accion.get("data", {})
                if not id_val:
                    return {"error": "ID requerido para 'actualizar'"}
                if not data:
                    return {"error": "Datos requeridos para 'actualizar'"}
                valid_keys = ['name', 'gender', 'email', 'phone_number', 'street', 'number', 'neighborhood', 'city', 'postal_code']
                data = {k: v for k, v in data.items() if k in valid_keys}
                if not data:
                    return {"error": "No hay campos válidos para actualizar en usuarios"}
                url = f"{url_base}/{id_val}"
                print(f"DEBUG: Haciendo PUT a {url} con data: {data}")
                response = requests.put(url, json=data, timeout=5)
                response.raise_for_status()
                return response.json()
                
            # --- Eliminar usuario ---
            if accion_tipo == "eliminar":
                id_val = accion.get('id')
                if not id_val:
                    return {"error": "ID requerido para 'eliminar'"}
                url = f"{url_base}/{id_val}"
                print(f"DEBUG: Haciendo DELETE a {url}")
                response = requests.delete(url, timeout=5)
                response.raise_for_status()
                return {"message": f"Usuario ID {id_val} eliminado exitosamente"}
            
            # --- Buscar usuario por nombre ---
            if accion_tipo == "buscar_por_nombre":
                nombre = accion.get('nombre')
                if not nombre:
                    return {"error": "Nombre requerido para 'buscar_por_nombre'"}
                url = f"{url_base}/search?name={nombre}"
                print(f"DEBUG: Haciendo GET a {url}")
                response = requests.get(url, timeout=5)
                response.raise_for_status()
                return response.json()

        return {"error": f"Acción no reconocida: {accion_tipo} en {modulo}"}

    except requests.exceptions.RequestException as e:
        error_msg = f"Error en la petición HTTP: {str(e)} (verifica si el servidor está corriendo)"
        print(f"DEBUG: {error_msg}")
        return {"error": error_msg}
    except json.JSONDecodeError as e:
        error_msg = f"Error al decodificar JSON de la respuesta: {str(e)}"
        print(f"DEBUG: {error_msg}")
        return {"error": error_msg}
    except Exception as e:
        error_msg = f"Error inesperado: {str(e)}"
        print(f"DEBUG: {error_msg}")
        return {"error": error_msg}


# ================= MAIN LOOP =================
async def main():
    print("Agente listo para Solicitudes, Notificaciones, Admins y Lugares (actualizado con esquemas SQL).")
    print("Ejemplos:")
    print("- 'Muéstrame las solicitudes pendientes'")
    print("- 'Dame la lista de notificaciones'")
    print("- 'Dame una lista de los administradores'")
    print("- 'Lista los lugares'")
    print("- 'Crea una solicitud con nombre Parque Central, categoria Natural, ubicacion Centro Ciudad y estado pendiente'")
    print("- 'Crea una notificación con mensaje Bienvenido y tipo info'")
    print("- 'Crea un admin con name Juan Pérez, email juan@ejemplo.com, gender masculino y city Madrid'")
    print("- 'Crea un lugar con name Museo de Historia, description Un museo único y status PENDING'")
    print("- 'Actualiza un usuario con ID 123, name Juan Pérez, email juan@ejemplo.com'")
    print("\nIMPORTANTE: Asegúrate de que tus servidores API estén corriendo y manejen los campos exactos de las tablas SQL.\n")

    while True:
        instruccion = input("> ")
        if instruccion.lower() in ["salir", "exit", "quit"]:
            print("Hasta luego")
            break

        try:
            print(f"DEBUG: Procesando instrucción: '{instruccion}'")
            respuesta = interpretar_con_gemini(instruccion)
            interpretado_crudo = respuesta.content

            # Extraer y limpiar el JSON
            interpretado = extraer_json(interpretado_crudo)
            print("Salida cruda de Gemini:")
            print(interpretado_crudo)
            print("JSON (o texto) extraído:")
            print(interpretado)

            accion = intentar_parsear_accion(interpretado)
            if isinstance(accion, dict) and 'error' in accion and len(accion) == 1:
                print(json.dumps(accion, ensure_ascii=False))
                continue
            # Validación mínima
            if not isinstance(accion, dict) or 'modulo' not in accion or 'accion' not in accion:
                print(json.dumps({"error": "Estructura inválida. Debe incluir 'modulo' y 'accion'."}, ensure_ascii=False))
                continue
            resultado = ejecutar_accion(accion)
            print("Resultado:")
            print(json.dumps(resultado, indent=2, ensure_ascii=False))
        except json.JSONDecodeError as e:
            print(f"Error al interpretar la respuesta de Gemini como JSON: {str(e)}")
            print("Respuesta cruda de Gemini:")
            print(interpretado_crudo)
        except Exception as e:
            print(f"Error inesperado: {str(e)}")

if __name__ == "__main__":
    asyncio.run(main())
