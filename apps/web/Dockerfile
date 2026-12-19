# NEXUS web (Next.js 14) — production image.
# Stage 1: deps + build. Stage 2: minimal runner (next start).
FROM node:20-alpine AS builder

WORKDIR /app

COPY apps/web/package.json apps/web/package-lock.json* ./
RUN npm ci --no-audit --no-fund

COPY apps/web ./
# Transpile-packages reference (@nexus/ui) may not exist as a workspace pkg;
# strip it if the package is absent so the orphan build never fails.
RUN if [ ! -d "../ui" ] && [ ! -d "packages/ui" ]; then \
      node -e "const fs=require('fs');const p='next.config.js';let s=fs.readFileSync(p,'utf8');s=s.replace(/transpilePackages:\s*\[[^\]]*\],?/,'');fs.writeFileSync(p,s);console.log('stripped transpilePackages');" ; \
    fi
ENV NEXT_TELEMETRY_DISABLED=1
RUN npm run build

FROM node:20-alpine AS runner
WORKDIR /app
ENV NODE_ENV=production \
    NEXT_TELEMETRY_DISABLED=1 \
    PORT=3000

RUN apk add --no-cache curl

COPY --from=builder /app/package.json ./package.json
COPY --from=builder /app/node_modules ./node_modules
COPY --from=builder /app/.next ./.next
COPY --from=builder /app/public ./public
COPY --from=builder /app/next.config.js ./next.config.js

EXPOSE 3000

HEALTHCHECK --interval=15s --timeout=5s --start-period=20s --retries=3 \
    CMD curl -fsS http://localhost:3000/ || exit 1

CMD ["npm", "run", "start", "--", "-p", "3000"]
