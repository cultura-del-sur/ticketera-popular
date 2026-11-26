FROM node:24-alpine AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
RUN npm run build

FROM node:24-alpine
ENV NODE_ENV=production \
    PORT=3000 \
    HOSTNAME=0.0.0.0
WORKDIR /app
RUN addgroup -S ticketera && adduser -S -G ticketera ticketera
COPY --from=build --chown=ticketera:ticketera /app/.next/standalone ./
COPY --from=build --chown=ticketera:ticketera /app/.next/static ./.next/static
USER ticketera
EXPOSE 3000
CMD ["node", "server.js"]
