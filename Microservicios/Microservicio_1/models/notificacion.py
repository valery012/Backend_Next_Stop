class Notificacion:
    def __init__(self, id, mensaje, tipo="general", estado="pendiente", user_email=None, place_id=None, created_at=None):
        self.id = id
        self.mensaje = mensaje
        self.tipo = tipo
        self.estado = estado
        self.user_email = user_email
        self.place_id = place_id
        self.created_at = created_at

    def to_dict(self):
        return {
            "id": self.id,
            "mensaje": self.mensaje,
            "tipo": self.tipo,
            "estado": self.estado,
            "user_email": self.user_email,
            "place_id": self.place_id,
            "created_at": self.created_at
        }
