from repositories.solicitud_repository import SolicitudRepository
import requests

LUGARES_BASE_URL = "http://lugares:8082/api/places"

class SolicitudService:
    def __init__(self):
        self.repo = SolicitudRepository()
    
    # Listar todas las solicitudes
    def listar(self):
        return self.repo.obtener_todas()

    # Buscar por ID
    def buscar_por_id(self, id):
        return self.repo.obtener_por_id(id)

    # Crear una nueva solicitud
    def crear(self, data):
        result = self.repo.crear(data)
        # Notificar al usuario que su solicitud fue recibida
        try:
            user_email = data.get("user_email")
            if user_email:
                notif_payload = {
                    "mensaje": f"Tu solicitud para el lugar '{data.get('nombre')}' fue recibida y está pendiente de revisión.",
                    "tipo": "solicitud_recibida",
                    "user_email": user_email
                }
                requests.post("http://notificaciones:5005/notificaciones", json=notif_payload, timeout=5)
        except Exception as ne:
            print(f"⚠️ Error enviando notificación de solicitud recibida: {ne}")
        return result

    # Aprobar una solicitud
    def aprobar(self, id):
        solicitud = self.repo.obtener_por_id(id)
        if not solicitud:
            return {"error": "Solicitud no encontrada"}
        if solicitud.get("estado") == "aceptada":
            return {"mensaje": "Solicitud ya aceptada"}

        # Preparar datos para crear lugar en microservicio de lugares
        payload = {
            "name": solicitud.get("nombre"),
            "description": f"{solicitud.get('ubicacion')}",
            "category": solicitud.get("categoria"),
            "status": "PENDING",
            "latitude": float(solicitud.get("latitude")) if solicitud.get("latitude") is not None else None,
            "longitude": float(solicitud.get("longitude")) if solicitud.get("longitude") is not None else None,
            "photoUrl": solicitud.get("photo_url")
        }

        import sys
        print(f"🗺️ Payload enviado al micro de Lugares: {payload}", flush=True, file=sys.stderr)

        try:
            # Paso 1: Crear el lugar con estado PENDING
            resp = requests.post(LUGARES_BASE_URL, json=payload, timeout=10)
            print(f"📍 Respuesta del micro de Lugares (status {resp.status_code}): {resp.text}", flush=True, file=sys.stderr)
            if resp.status_code not in (200, 201):
                # NO actualizar estado si falla la creación del lugar
                return {"error": "Error creando lugar en microservicio de lugares", "detalle": resp.text}

            lugar_creado = resp.json()
            lugar_id = lugar_creado.get("id")

            # Paso 2: Aceptar automáticamente el lugar para que los usuarios lo vean
            accept_resp = requests.post(f"{LUGARES_BASE_URL}/{lugar_id}/accept", timeout=10)
            if accept_resp.status_code != 200:
                # Si falla la aceptación, eliminar el lugar creado (rollback)
                requests.delete(f"{LUGARES_BASE_URL}/{lugar_id}", timeout=5)
                return {"error": "Error aceptando el lugar", "detalle": accept_resp.text}

            # Paso 3: Solo actualizar estado de la solicitud si todo fue exitoso
            self.repo.actualizar_estado(id, "aceptada")
            # Paso 4: Disparar notificación de aprobación
            try:
                user_email = solicitud.get("user_email")
                if user_email:
                    notif_payload = {
                        "mensaje": f"¡Felicidades! Tu lugar '{solicitud.get('nombre')}' fue aprobado y ya es visible para todos.",
                        "tipo": "place_approved",
                        "user_email": user_email,
                        "place_id": lugar_id
                    }
                    requests.post("http://notificaciones:5005/notificaciones", json=notif_payload, timeout=5)
            except Exception as ne:
                print(f"⚠️ Error enviando notificación de aprobación: {ne}", flush=True, file=sys.stderr)
            return {"mensaje": "Solicitud aceptada y lugar disponible para usuarios", "lugar_id": lugar_id}
        except Exception as e:
            # NO actualizar estado si hay error de conexión
            return {"error": "Fallo de conexión con microservicio de lugares", "detalle": str(e)}

    # Rechazar una solicitud
    def rechazar(self, id):
        solicitud = self.repo.obtener_por_id(id)
        result = self.repo.actualizar_estado(id, "rechazada")
        # Notificar al usuario que su lugar fue rechazado
        try:
            user_email = solicitud.get("user_email") if solicitud else None
            if user_email:
                notif_payload = {
                    "mensaje": f"Tu lugar '{solicitud.get('nombre')}' fue rechazado. Puedes revisar y volver a intentarlo.",
                    "tipo": "place_rejected",
                    "user_email": user_email,
                    "place_id": solicitud.get('id') if solicitud else None
                }
                requests.post("http://notificaciones:5005/notificaciones", json=notif_payload, timeout=5)
        except Exception as ne:
            print(f"⚠️ Error enviando notificación de rechazo: {ne}")
        return result
    
    # Listar solicitudes pendientes
    def pendientes(self):
        return self.repo.obtener_por_estado("pendiente")
    
    # Listar solicitudes aprobadas
    def aceptadas(self):
        return self.repo.obtener_por_estado("aceptada")

    # Listar solicitudes rechazadas
    def rechazadas(self):
        return self.repo.obtener_por_estado("rechazada")

    # Eliminar una solicitud
    def eliminar(self, id):
        return self.repo.eliminar(id)
    
    # Obtener solicitudes de un usuario por estado
    def por_usuario_estado(self, user_email, estado):
        return self.repo.obtener_por_usuario_estado(user_email, estado)
    
    # Obtener todas las solicitudes de un usuario
    def por_usuario(self, user_email):
        return self.repo.obtener_por_usuario(user_email)
