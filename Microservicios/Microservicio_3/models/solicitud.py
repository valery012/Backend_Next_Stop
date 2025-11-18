class Solicitud:
    def __init__(self, id, nombre, categoria, ubicacion, estado="pendiente", user_email=None, latitude=None, longitude=None, photo_url=None):
        self.id = id
        self.nombre = nombre
        self.categoria = categoria
        self.ubicacion = ubicacion
        self.estado = estado
        self.user_email = user_email
        self.latitude = latitude
        self.longitude = longitude
        self.photo_url = photo_url

    def to_dict(self):
        return {
            "id": self.id,
            "nombre": self.nombre,
            "categoria": self.categoria,
            "ubicacion": self.ubicacion,
            "estado": self.estado,
            "user_email": self.user_email,
            "latitude": self.latitude,
            "longitude": self.longitude,
            "photo_url": self.photo_url
        }
