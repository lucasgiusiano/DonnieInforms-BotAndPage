#!/bin/sh
set -e

echo "[entrypoint] Iniciando DonnieInforms frontend..."

# Generar páginas estáticas pre-renderizadas
# Si falla (ej: backend no disponible aún), nginx igual arranca
echo "[entrypoint] Ejecutando prerender..."
node /usr/share/nginx/scripts/prerender.mjs || echo "[entrypoint] Prerender falló, continuando sin páginas estáticas"

# Procesar templates de nginx (reemplaza variables de entorno)
echo "[entrypoint] Configurando nginx..."
envsubst '${BACKEND_URL}' < /etc/nginx/templates/default.conf.template > /etc/nginx/conf.d/default.conf

# Arrancar nginx
echo "[entrypoint] Arrancando nginx..."
exec nginx -g "daemon off;"
