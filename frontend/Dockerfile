FROM node:22-bookworm-slim
WORKDIR /app
RUN npm install --global pnpm@10.30.3
COPY package.json pnpm-lock.yaml ./
RUN pnpm install --frozen-lockfile
COPY index.html vite.config.js jsconfig.json ./
COPY src ./src

CMD ["pnpm", "dev", "--host", "0.0.0.0"]
