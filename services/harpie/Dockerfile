FROM node:20-slim

WORKDIR /app

RUN npm install -g pnpm@10.17.1

COPY package.json pnpm-lock.yaml pnpm-workspace.yaml ./

RUN pnpm install --frozen-lockfile

COPY . .

RUN mkdir -p logs

EXPOSE 8081

ENV NODE_ENV=production

CMD ["pnpm", "start"]
