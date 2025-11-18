# 🔄 FLUJO CORRECTO: Solicitudes → Lugares

## 📋 Descripción del Flujo

### ✨ Flujo Completo

```
┌──────────────────────────────────────────────────────────────┐
│ 1. USUARIO: Crea Solicitud                                  │
│    - Llena formulario con datos del lugar                   │
│    - POST /solicitudes/ { nombre, categoria, ubicacion }    │
│    - Se guarda en BD solicitudes (estado: "pendiente")      │
└──────────────────────────────────────────────────────────────┘
                            ↓
┌──────────────────────────────────────────────────────────────┐
│ 2. ADMIN: Ve solicitudes pendientes                         │
│    - GET /solicitudes/pendientes                            │
│    - Muestra lista de solicitudes por aprobar               │
└──────────────────────────────────────────────────────────────┘
                            ↓
                    ┌───────┴────────┐
                    │                │
        ┌───────────▼─────┐  ┌──────▼──────────┐
        │   ACEPTA        │  │   RECHAZA       │
        └───────┬─────────┘  └──────┬──────────┘
                │                   │
                ▼                   ▼
┌─────────────────────────┐  ┌─────────────────────────┐
│ PUT /solicitudes/5/     │  │ PUT /solicitudes/5/     │
│     aprobar             │  │     rechazar            │
│                         │  │                         │
│ → Crea LUGAR en BD      │  │ → Solo actualiza        │
│   lugares (ACCEPTED)    │  │   solicitud a           │
│ → Actualiza solicitud   │  │   "rechazada"           │
│   a "aceptada"          │  │ → NO se crea lugar      │
└─────────┬───────────────┘  └─────────┬───────────────┘
          │                            │
          ▼                            ▼
┌─────────────────────────┐  ┌─────────────────────────┐
│ Usuario ve en su perfil:│  │ Usuario ve en su perfil:│
│ - Solicitud: aceptada   │  │ - Solicitud: rechazada  │
│ - Lugar: disponible     │  │ - Lugar: NO existe      │
│   para todos            │  │                         │
└─────────────────────────┘  └─────────────────────────┘
```

---

## 🔧 Implementación Técnica

### **Microservicio Solicitudes (Puerto 5007)**

**Archivo**: `Microservicio_3/services/solicitud_service.py`

```python
def aprobar(self, id):
    solicitud = self.repo.obtener_por_id(id)
    if not solicitud:
        return {"error": "Solicitud no encontrada"}
    
    # Preparar datos del lugar
    payload = {
        "name": solicitud.get("nombre"),
        "description": f"Categoría: {solicitud.get('categoria')} - Ubicación: {solicitud.get('ubicacion')}",
        "status": "PENDING"
    }
    
    try:
        # 1. Crear lugar en microservicio de lugares
        resp = requests.post("http://lugares:8082/api/places", json=payload, timeout=10)
        if resp.status_code not in (200, 201):
            return {"error": "Error creando lugar"}
        
        lugar_creado = resp.json()
        lugar_id = lugar_creado.get("id")
        
        # 2. Aceptar automáticamente el lugar
        accept_resp = requests.post(f"http://lugares:8082/api/places/{lugar_id}/accept", timeout=10)
        if accept_resp.status_code != 200:
            # Rollback: eliminar lugar si falla la aceptación
            requests.delete(f"http://lugares:8082/api/places/{lugar_id}", timeout=5)
            return {"error": "Error aceptando el lugar"}
        
        # 3. Actualizar estado de la solicitud
        self.repo.actualizar_estado(id, "aceptada")
        return {"mensaje": "Solicitud aceptada y lugar disponible", "lugar_id": lugar_id}
        
    except Exception as e:
        return {"error": "Fallo de conexión con microservicio de lugares", "detalle": str(e)}
```

---

### **Endpoints Relevantes**

#### **Solicitudes (ms_solicitudes:5007)**

| Método | Endpoint | Descripción | Quién lo usa |
|--------|----------|-------------|--------------|
| POST | `/solicitudes/` | Crear solicitud | **Usuario** |
| GET | `/solicitudes/pendientes` | Ver pendientes | **Admin** |
| PUT | `/solicitudes/{id}/aprobar` | Aprobar (crea lugar) | **Admin** |
| PUT | `/solicitudes/{id}/rechazar` | Rechazar | **Admin** |
| GET | `/solicitudes/usuario/{email}` | Ver mis solicitudes | **Usuario** |
| GET | `/solicitudes/usuario/{email}?estado=aceptada` | Filtrar por estado | **Usuario** |

#### **Lugares (ms_lugares:8082)**

| Método | Endpoint | Descripción | Quién lo usa |
|--------|----------|-------------|--------------|
| POST | `/api/places` | Crear lugar | **Solo ms_solicitudes** |
| POST | `/api/places/{id}/accept` | Aceptar lugar | **Solo ms_solicitudes** |
| GET | `/api/places` | Listar todos | **Todos** |
| GET | `/api/places/accepted` | Solo aceptados | **Usuarios** |
| GET | `/api/places/pending` | Solo pendientes | **Admin** |

---

## 🎨 Frontend - Componentes Necesarios

### **1. Formulario de Nueva Solicitud (Usuario)**

```typescript
// components/Pages/CreatePlaceRequestPage.tsx
async function handleSubmit(data: CreateSolicitudRequest) {
  try {
    const result = await apiCreateSolicitud({
      nombre: data.nombre,
      categoria: data.categoria,
      ubicacion: data.ubicacion,
      estado: 'pendiente'
    });
    
    showNotification('Solicitud enviada', 'success');
    navigate('/mis-solicitudes');
  } catch (error) {
    showNotification('Error al crear solicitud', 'error');
  }
}
```

### **2. Dashboard Admin - Solicitudes Pendientes**

```typescript
// components/Pages/AdminSolicitudesPage.tsx
const [pendingSolicitudes, setPendingSolicitudes] = useState<SolicitudDTO[]>([]);

useEffect(() => {
  async function loadPending() {
    const data = await apiGetSolicitudesPendientes();
    setPendingSolicitudes(data);
  }
  loadPending();
}, []);

async function handleAprobar(id: number) {
  try {
    await apiAprobarSolicitud(id);
    showNotification('Solicitud aprobada y lugar creado', 'success');
    // Recargar lista
    loadPending();
  } catch (error) {
    showNotification('Error al aprobar solicitud', 'error');
  }
}

async function handleRechazar(id: number) {
  try {
    await apiRechazarSolicitud(id);
    showNotification('Solicitud rechazada', 'success');
    loadPending();
  } catch (error) {
    showNotification('Error al rechazar solicitud', 'error');
  }
}
```

### **3. Perfil Usuario - Mis Solicitudes**

```typescript
// components/Pages/MyRequestsPage.tsx
const [solicitudes, setSolicitudes] = useState({
  pendientes: [] as SolicitudDTO[],
  aceptadas: [] as SolicitudDTO[],
  rechazadas: [] as SolicitudDTO[]
});

useEffect(() => {
  async function loadMySolicitudes() {
    const userEmail = localStorage.getItem('userEmail');
    if (!userEmail) return;
    
    const [pendientes, aceptadas, rechazadas] = await Promise.all([
      apiGetSolicitudesByUser(userEmail, 'pendiente'),
      apiGetSolicitudesByUser(userEmail, 'aceptada'),
      apiGetSolicitudesByUser(userEmail, 'rechazada')
    ]);
    
    setSolicitudes({ pendientes, aceptadas, rechazadas });
  }
  loadMySolicitudes();
}, []);

// Mostrar en pestañas:
// - Pendientes (badge amarillo)
// - Aceptadas (badge verde + link al lugar creado)
// - Rechazadas (badge rojo)
```

---

## 🚫 Restricciones Importantes

### ❌ **LO QUE NO SE PUEDE HACER**

1. **Usuarios NO pueden crear lugares directamente**
   - Endpoint `POST /api/places` solo lo llama `ms_solicitudes`
   - Frontend NO debe tener formulario de crear lugar
   
2. **Lugares NO se crean en estado PENDING para usuarios**
   - Cuando admin aprueba, el lugar se crea en ACCEPTED
   - PENDING solo existe internamente durante la creación

3. **NO hay endpoint público para aceptar/rechazar lugares**
   - Los endpoints `/api/places/{id}/accept` y `/reject` solo los usa `ms_solicitudes` internamente
   - Admin interactúa con solicitudes, no con lugares directamente

---

## ✅ **LO QUE SÍ SE PUEDE HACER**

1. **Usuario**: Crear solicitudes ilimitadas
2. **Usuario**: Ver estado de sus solicitudes (pendiente/aceptada/rechazada)
3. **Usuario**: Ver lugares aceptados globales (`GET /api/places/accepted`)
4. **Admin**: Ver solicitudes pendientes
5. **Admin**: Aprobar/Rechazar solicitudes
6. **Admin**: Ver estadísticas (total lugares, pendientes, etc.)

---

## 🔄 Estados y Transiciones

### **Solicitud (BD: solicitudes_db)**

```
[CREADA]
   ↓
pendiente ──────→ aceptada (lugar creado)
   ↓
   └──────────→ rechazada (sin lugar)
```

### **Lugar (BD: lugar_db)**

```
[NO EXISTE] ──── (admin aprueba) ───→ ACCEPTED
```

**NOTA**: Los lugares solo tienen estado ACCEPTED porque se crean ya aprobados.
El estado PENDING y REJECTED existen en el modelo pero no se usan en este flujo.

---

## 📊 Datos a Almacenar

### **Solicitud**
```json
{
  "id": 5,
  "nombre": "Café Central",
  "categoria": "restaurante",
  "ubicacion": "Calle 10 #5-20",
  "estado": "pendiente",
  "user_email": "usuario@ejemplo.com",
  "fecha_creacion": "2025-11-17T14:30:00"
}
```

### **Lugar (creado tras aprobación)**
```json
{
  "id": 123,
  "name": "Café Central",
  "description": "Categoría: restaurante - Ubicación: Calle 10 #5-20",
  "status": "ACCEPTED",
  "createdAt": "2025-11-17T14:35:00"
}
```

---

## 🎯 Próximos Pasos de Implementación

1. ✅ **Solicitudes → Lugares**: Ya implementado en `solicitud_service.py`
2. ✅ **Agente actualizado**: Prompt y lógica corregidos
3. ✅ **Frontend API actualizado**: Funciones correctas en `api.ts`
4. ⏳ **Crear componentes UI**:
   - Formulario crear solicitud
   - Dashboard admin solicitudes
   - Perfil usuario mis solicitudes
5. ⏳ **Agregar validaciones**:
   - Solo usuarios autenticados pueden crear solicitudes
   - Solo admins pueden aprobar/rechazar
6. ⏳ **Notificaciones automáticas**:
   - Notificar admin cuando llega solicitud
   - Notificar usuario cuando solicitud es aprobada/rechazada

---

## 🧪 Testing del Flujo

### **Test 1: Usuario crea solicitud**
```bash
# 1. Crear solicitud
curl -X POST http://localhost:5007/solicitudes/ \
  -H "Content-Type: application/json" \
  -d '{
    "nombre": "Parque Nacional",
    "categoria": "natural",
    "ubicacion": "Entrada norte km 5"
  }'

# Respuesta esperada:
# {"id": 1, "mensaje": "Solicitud creada", "estado": "pendiente"}
```

### **Test 2: Admin ve pendientes**
```bash
curl http://localhost:5007/solicitudes/pendientes

# Respuesta esperada:
# [{"id": 1, "nombre": "Parque Nacional", "estado": "pendiente", ...}]
```

### **Test 3: Admin aprueba (crea lugar)**
```bash
curl -X PUT http://localhost:5007/solicitudes/1/aprobar

# Respuesta esperada:
# {"mensaje": "Solicitud aceptada y lugar disponible", "lugar_id": 123}
```

### **Test 4: Verificar lugar creado**
```bash
curl http://localhost:8082/api/places/accepted

# Respuesta esperada:
# [{"id": 123, "name": "Parque Nacional", "status": "ACCEPTED", ...}]
```

---

## 📝 Resumen

**FLUJO CORRECTO:**
1. Usuario → Crea Solicitud (pendiente)
2. Admin → Ve solicitudes pendientes
3. Admin → Aprueba → Se crea Lugar (ACCEPTED) + Solicitud (aceptada)
4. Admin → Rechaza → Solo Solicitud (rechazada), NO se crea lugar
5. Usuario → Ve sus solicitudes con estados
6. Todos → Ven lugares aceptados globales

**RESTRICCIÓN CLAVE:**
Los lugares **SOLO** se crean cuando un admin **aprueba** una solicitud.
No hay otra forma de crear lugares en el sistema.
