# Vega-7 control service
FROM node:22.11.0

WORKDIR /app

COPY package*.json ./
RUN npm ci --omit=dev

COPY . .

ENV NODE_ENV=production

USER node

HEALTHCHECK CMD wget -qO- http://localhost:8080/health

CMD ["node", "src/server.js"]
