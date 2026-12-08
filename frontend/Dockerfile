# WanderForge frontend (Phase 3): builds the React app, then serves it with nginx.
# nginx also forwards /api and /admin to the Django container, like Vite's proxy does in development.

# 1. Build: the same `npm ci` + `npm run build` as CI
FROM node:26-alpine AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
RUN npm run build

# 2. Serve: only the built files and nginx end up in the final image (no Node, no source code)
FROM nginx:1.30-alpine
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 80
