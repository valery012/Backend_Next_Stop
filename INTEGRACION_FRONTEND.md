# 🔗 Reporte de Integración Frontend ↔ Backend

**Fecha:** 16 de noviembre de 2025  
**Revisión:** Microservicios Java/Flask + Bridge API + Frontend React

---

## ✅ Cambios Aplicados

### 1. **CORS actualizado en `bridge_api.py`**
```python
origins = [
    "http://localhost:5173",      # ✅ Vite dev server AÑADIDO
    "http://127.0.0.1:5173",      # ✅ AÑADIDO
    # ... puertos anteriores mantenidos
]
```

### 2. **Login simulado en frontend**
Como el microservicio de usuarios **NO tiene endpoint de autenticación**, implementé solución temporal:
- Busca usuario por email en `/api/users`
- Genera token mock (`btoa(userId:timestamp)`)
- Guarda en `localStorage` para autorización

---

## 🔴 CRÍTICO: Falta endpoint de autenticación

### **Problema detectado:**
El `UserController.java` solo tiene operaciones CRUD básicas:
- ✅ GET `/api/users` - Listar todos
- ✅ GET `/api/users/{id}` - Obtener por ID
- ✅ POST `/api/users` - Crear
- ✅ PUT `/api/users/{id}` - Actualizar
- ✅ DELETE `/api/users/{id}` - Eliminar

**FALTA:**
- ❌ POST `/api/users/login` - Autenticación
- ❌ POST `/api/users/register` - Registro con validación
- ❌ JWT token generation
- ❌ Password hashing (bcrypt/argon2)

### **Modelo User actual:**
```java
@Entity
public class User {
    private String id;
    private String name;
    private String gender;
    private String Email;
    private String PhoneNumber;
    private Address address;
    // ❌ NO tiene campo 'password'
    // ❌ NO tiene campo 'role' (user/moderator/admin)
}
```

---

## 🛠️ Soluciones Recomendadas

### **Opción A: Añadir autenticación al microservicio (RECOMENDADO)**

1. **Agregar campos al modelo `User.java`:**
```java
@Column(nullable = false)
private String password;  // Hash bcrypt

@Column(nullable = false)
private String role = "user";  // user | moderator | admin
```

2. **Crear `AuthController.java`:**
```java
@RestController
@RequestMapping("/api/users")
public class AuthController {
    
    @PostMapping("/login")
    public ResponseEntity<LoginResponse> login(@RequestBody LoginRequest req) {
        User user = userService.findByEmail(req.getEmail());
        if (user != null && passwordEncoder.matches(req.getPassword(), user.getPassword())) {
            String token = jwtUtil.generateToken(user);
            return ResponseEntity.ok(new LoginResponse(token, user));
        }
        return ResponseEntity.status(401).body(null);
    }
    
    @PostMapping("/register")
    public ResponseEntity<User> register(@RequestBody RegisterRequest req) {
        req.setPassword(passwordEncoder.encode(req.getPassword()));
        return ResponseEntity.ok(userService.save(req));
    }
}
```

3. **Dependencias necesarias (pom.xml):**
```xml
<dependency>
    <groupId>org.springframework.boot</groupId>
    <artifactId>spring-boot-starter-security</artifactId>
</dependency>
<dependency>
    <groupId>io.jsonwebtoken</groupId>
    <artifactId>jjwt-api</artifactId>
    <version>0.11.5</version>
</dependency>
```

### **Opción B: Usar login simulado temporal (ACTUAL)**
- ✅ Ya implementado en `api.ts`
- ⚠️ Solo válido para desarrollo
- ⚠️ Sin seguridad real
- ⚠️ Todos pueden acceder sin contraseña

---

## 🟡 Ajustes Menores Detectados

### **1. Lugares: Status mismatch**
**Backend Spring Boot:**
```java
enum PlaceStatus { PENDING, ACCEPTED, REJECTED }
```

**Frontend espera:**
```typescript
status: 'pending' | 'approved' | 'rejected'
```

**Solución actual:** Frontend normaliza en `api.ts`:
```typescript
if (params?.status === 'approved') url = '/api/places/accepted';
```

**Mejor solución:** Cambiar enum backend a lowercase o normalizar en respuesta.

### **2. Notificaciones: Campo `read` faltante**
**Backend Flask:**
```python
# ¿Existe campo 'leida' o 'estado'?
```

**Frontend espera:**
```typescript
interface NotificationDTO {
    read: boolean;  // ← Verificar en modelo Flask
}
```

### **3. Timestamps inconsistentes**
- Backend Java usa `LocalDateTime` o `Date`
- Backend Flask puede usar `datetime` o strings
- Frontend espera `ISO 8601` strings

**Solución:** Serializar fechas como `.toISOString()` en respuestas JSON.

---

## 📋 Checklist de Pruebas

### **Frontend (ya completado):**
- [x] `.env` con URLs correctas
- [x] `agentService.ts` creado
- [x] `AgentChat` conectado a backend real
- [x] Rutas ajustadas en `api.ts`
- [x] Servidor dev corriendo en `:5173`

### **Backend (pendiente):**
- [ ] Docker Compose levantado (`docker-compose up -d`)
- [ ] Verificar todos los servicios healthy:
  ```bash
  docker ps
  # Debe mostrar: ms_usuarios, ms_lugares, ms_notificaciones, ms_solicitudes, ms_admins, bridge_api
  ```
- [ ] Probar endpoints manualmente:
  ```bash
  curl http://localhost:8083/api/users
  curl http://localhost:8082/api/places
  curl http://localhost:5005/notificaciones
  curl http://localhost:9000/estado
  ```

### **Integración (siguiente paso):**
- [ ] Abrir frontend en navegador
- [ ] Intentar login (debería funcionar con email existente)
- [ ] Crear nuevo lugar (POST a `/api/places`)
- [ ] Abrir chat IA y enviar mensaje
- [ ] Verificar respuesta de Gemini en cards

---

## 🚀 Comandos para levantar todo

```bash
# 1. Backend (Docker)
cd C:\Users\Lenovo\Documents\Next_stop
docker-compose up -d

# Esperar ~60s para healthchecks de MariaDB

# 2. Frontend (Vite)
cd D:\Electiva\Front\frontNext
npm run dev

# Abrir navegador: http://localhost:5173
```

---

## 📞 Próximos Pasos

1. **Inmediato:** Levantar Docker Compose y probar integración visual
2. **Corto plazo:** Implementar endpoint `/api/users/login` con JWT
3. **Mediano plazo:** Añadir campo `password` y `role` a modelo User
4. **Opcional:** WebSockets/SSE para notificaciones en tiempo real

---

## ⚠️ Notas de Seguridad

- Login actual **NO ES SEGURO** (sin validación de contraseña)
- Tokens mock pueden ser decodificados fácilmente
- Sin rate limiting en endpoints
- CORS permite cualquier origen en `origins` array
- Contraseñas de DB en `docker-compose.yml` sin secretos

**Para producción:**
- Implementar autenticación JWT real
- Usar variables de entorno para secrets
- Añadir HTTPS con certificados
- Rate limiting con Redis
- Validación de inputs con DTOs
