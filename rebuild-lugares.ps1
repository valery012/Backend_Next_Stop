# Script para reconstruir el microservicio de Lugares con el campo category agregado

Write-Host "🔄 Reconstruyendo microservicio de Lugares..." -ForegroundColor Cyan

# Detener el servicio actual
Write-Host "`n📦 Deteniendo contenedor de Lugares..." -ForegroundColor Yellow
docker-compose stop lugares

# Eliminar el contenedor viejo
Write-Host "🗑️ Eliminando contenedor antiguo..." -ForegroundColor Yellow
docker-compose rm -f lugares

# Reconstruir la imagen
Write-Host "🏗️ Reconstruyendo imagen de Lugares..." -ForegroundColor Yellow
docker-compose build --no-cache lugares

# Iniciar el servicio
Write-Host "🚀 Iniciando servicio de Lugares..." -ForegroundColor Green
docker-compose up -d lugares

# Esperar a que inicie
Write-Host "`n⏳ Esperando a que Lugares inicie..." -ForegroundColor Yellow
Start-Sleep -Seconds 15

# Mostrar logs
Write-Host "`n📋 Mostrando logs recientes de Lugares:" -ForegroundColor Cyan
docker-compose logs --tail=50 lugares

Write-Host "`n✅ Reconstrucción completa. El campo 'category' ha sido agregado a la tabla 'lugar'." -ForegroundColor Green
Write-Host "   Revisa los logs arriba para confirmar que Hibernate ejecutó el ALTER TABLE." -ForegroundColor Gray
