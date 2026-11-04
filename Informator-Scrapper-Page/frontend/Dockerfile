FROM node:20-alpine AS builder
WORKDIR /app
COPY package.json .
RUN npm install
COPY . .
RUN chmod -R 755 node_modules/.bin
RUN npm run build

FROM nginx:alpine

# Instalar Node.js para el script de prerender en runtime
RUN apk add --no-cache nodejs

# Copiar build de React
COPY --from=builder /app/dist /usr/share/nginx/html

# Copiar script de prerender
COPY --from=builder /app/scripts/prerender.mjs /usr/share/nginx/scripts/prerender.mjs

# Copiar configuración de nginx
COPY nginx.conf /etc/nginx/templates/default.conf.template

# Copiar entrypoint
COPY docker-entrypoint.sh /docker-entrypoint.sh
RUN chmod +x /docker-entrypoint.sh

EXPOSE 80
CMD ["/docker-entrypoint.sh"]
