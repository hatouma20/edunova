# Production : compile l'application puis la sert avec Nginx, qui relaie aussi l'API.
FROM node:24-alpine AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
RUN npm run build

FROM nginx:1.30-alpine
RUN apk add --no-cache openssl
COPY nginx/default.conf.template /etc/nginx/templates/
COPY nginx/app.conf /etc/nginx/snippets/app.conf
COPY nginx/proxy.conf.template /etc/nginx/templates-proxy/default.conf.template
COPY nginx/40-certificates.sh nginx/50-reload.sh /docker-entrypoint.d/
RUN chmod +x /docker-entrypoint.d/40-certificates.sh /docker-entrypoint.d/50-reload.sh
COPY --from=build /app/dist /usr/share/nginx/html
