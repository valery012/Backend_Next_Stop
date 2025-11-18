// =====================
// VARIABLES GLOBALES
// =====================
const chatBox = document.getElementById("chat-box");
const mensajeInput = document.getElementById("mensaje");
const enviarBtn = document.getElementById("enviar");

// =====================
// PREFERENCIAS IA
// =====================
const preferencias = {
    notificaciones: true,
    sugerencias: true,
    soloGratis: false,
    lugaresNocturnos: true
};

document.querySelectorAll('.switch input').forEach(input => {
    input.addEventListener('change', (e) => {
        const label = e.target.nextElementSibling.nextElementSibling.textContent.trim();

        switch(label) {
            case "Notificaciones push":
                preferencias.notificaciones = e.target.checked;
                break;
            case "Sugerencias personalizadas":
                preferencias.sugerencias = e.target.checked;
                break;
            case "Modo solo lugares gratuitos":
                preferencias.soloGratis = e.target.checked;
                break;
            case "Incluir lugares nocturnos":
                preferencias.lugaresNocturnos = e.target.checked;
                break;
        }

        console.log("Preferencias actualizadas:", preferencias);
    });
});

// =====================
// FUNCIÓN PRINCIPAL PARA MOSTRAR RESPUESTAS
// =====================
function mostrarRespuesta(response) {
    console.log("📥 Respuesta recibida del servidor:", response);

    // Si vienen tarjetas (respuesta estructurada)
    if (response.type === "cards" && Array.isArray(response.data)) {
        const modulo = response.modulo || "general";

        response.data.forEach(item => {
            const card = document.createElement("div");
            card.className = `mensaje agente card-respuesta card-${modulo}`;

            if (modulo === "solicitudes") {
                card.innerHTML = `
                    <h3>📋 ${item.nombre}</h3>
                    <p><b>Categoría:</b> ${item.categoria}</p>
                    <p><b>Ubicación:</b> ${item.ubicacion}</p>
                    <p><b>Estado:</b> ${item.estado}</p>
                `;
            } else if (modulo === "lugares") {
                card.innerHTML = `
                    <h3>🏝️ ${item.name}</h3>
                    <p><b>Descripción:</b> ${item.description || "Sin descripción"}</p>
                    <p><b>Estado:</b> ${item.status}</p>
                `;
            } else if (modulo === "notificaciones") {
                card.innerHTML = `
                    <h3>🔔 ${item.tipo || "General"}</h3>
                    <p><b>Mensaje:</b> ${item.mensaje}</p>
                    <p><b>Estado:</b> ${item.estado}</p>
                `;
            } else if (modulo === "admins") {
                card.innerHTML = `
                    <h3>👤 ${item.name}</h3>
                    <p><b>Email:</b> ${item.email}</p>
                    <p><b>Ciudad:</b> ${item.city}</p>
                    <p><b>Teléfono:</b> ${item.phone_number}</p>
                `;
            } else if (modulo === "usuarios") {
                card.innerHTML = `
                    <h3>👥 ${item.name}</h3>
                    <p><b>Email:</b> ${item.email}</p>
                    <p><b>Género:</b> ${item.gender}</p>
                    <p><b>Ciudad:</b> ${item.city}</p>
                    <p><b>Teléfono:</b> ${item.phone_number}</p>
                `;
            } else {
                // fallback general
                card.innerHTML = `<pre>${JSON.stringify(item, null, 2)}</pre>`;
            }

            chatBox.appendChild(card);
        });
    }
    // Si la respuesta es texto simple
    else if (response.type === "text") {
        const div = document.createElement("div");
        div.className = "mensaje agente";
        div.textContent = response.data;
        chatBox.appendChild(div);
    }
    // Si hay error
    else if (response.type === "error" || response.error) {
        const div = document.createElement("div");
        div.className = "mensaje agente error";
        div.textContent = `⚠️ Error: ${response.data || response.error}`;
        chatBox.appendChild(div);
    }
    // Cualquier otro caso
    else {
        const div = document.createElement("div");
        div.className = "mensaje agente";
        div.textContent = JSON.stringify(response, null, 2);
        chatBox.appendChild(div);
    }

    chatBox.scrollTop = chatBox.scrollHeight;
}

// =====================
// FUNCIÓN PARA ENVIAR MENSAJE
// =====================
async function enviarMensaje() {
    const mensaje = mensajeInput.value.trim();
    if (!mensaje) return;

    // Mostrar mensaje del usuario
    const divUsuario = document.createElement("div");
    divUsuario.className = "mensaje usuario";
    divUsuario.textContent = mensaje;
    chatBox.appendChild(divUsuario);

    mensajeInput.value = "";
    chatBox.scrollTop = chatBox.scrollHeight;

    try {
        const response = await fetch("http://127.0.0.1:9000/chat", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                message: mensaje,
                preferencias: preferencias
            })
        });

        const data = await response.json();
        mostrarRespuesta(data);
    } catch (error) {
        console.error("❌ Error al conectar con el servidor:", error);
        mostrarRespuesta({ type: "error", data: "Error al conectar con el servidor" });
    }
}

// =====================
// EVENTOS
// =====================
enviarBtn.addEventListener("click", enviarMensaje);
mensajeInput.addEventListener("keydown", (e) => {
    if (e.key === "Enter") enviarMensaje();
});

// =====================
// BOTONES RÁPIDOS
// =====================
document.querySelectorAll(".quick-btn").forEach(btn => {
    btn.addEventListener("click", () => {
        mensajeInput.value = btn.textContent;
        enviarMensaje();
    });
});

// =====================
// BÚSQUEDAS RECIENTES
// =====================
document.querySelectorAll(".recent-searches button").forEach(btn => {
    btn.addEventListener("click", () => {
        mensajeInput.value = btn.textContent;
        enviarMensaje();
    });
});

// =====================
// ESTADO DE MAYA
// =====================
async function actualizarEstadoMaya() {
    try {
        const res = await fetch("http://127.0.0.1:9000/estado");
        const estado = await res.json();

        document.querySelector(".estado-maya").innerHTML = `
            <p>Conocimiento actualizado: <span>${estado.conocimiento || 0}%</span></p>
            <p>Lugares en base de datos: <span>${estado.lugares?.toLocaleString() || 0}</span></p>
            <p>Precisión recomendaciones: <span>${estado.precision || 0}%</span></p>
        `;
    } catch (error) {
        document.querySelector(".estado-maya").innerHTML = `<p>⚠️ No se pudo conectar al servidor</p>`;
    }
}

setInterval(actualizarEstadoMaya, 10000);
actualizarEstadoMaya();
