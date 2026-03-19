# ---------------------------------------------------------------------------
# Live Translator — Frontend (multi-stage build)
# Build-arg VITE_WS_URL controls which backend the UI connects to.
# Default: connects to the backend service inside docker-compose.
# ---------------------------------------------------------------------------
ARG VITE_WS_URL=ws://localhost:8000/ws/translate

# ---------- build stage ----------
FROM node:20-slim AS builder

ARG VITE_WS_URL
ENV VITE_WS_URL=${VITE_WS_URL}

WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci

COPY . .
RUN npm run build

# ---------- serve stage ----------
FROM nginx:alpine

COPY --from=builder /app/dist /usr/share/nginx/html

# Simple nginx config that routes everything to index.html (SPA)
RUN printf 'server {\n\
    listen 80;\n\
    root /usr/share/nginx/html;\n\
    index index.html;\n\
    location / { try_files $uri $uri/ /index.html; }\n\
}\n' > /etc/nginx/conf.d/default.conf

EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
