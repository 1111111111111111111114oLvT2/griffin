FROM node:20-slim

WORKDIR /app

RUN npm install -g pnpm@10.17.1

COPY . .

WORKDIR /app/services/harpie

RUN pnpm install --frozen-lockfile

RUN mkdir -p logs

EXPOSE 8081

ENV NODE_ENV=production
ENV GATEWAY_URL=http://gateway.railway.internal:3000/proxy

CMD ["pnpm", "start"]
