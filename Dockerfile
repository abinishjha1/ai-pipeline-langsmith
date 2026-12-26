FROM node:22-bookworm-slim AS web
WORKDIR /app
ENV NEXT_TELEMETRY_DISABLED=1 API_ORIGIN=http://api:8000
COPY package*.json ./
RUN npm ci
COPY *.mjs ./
COPY pages ./pages
ARG NEXT_PUBLIC_SUPABASE_URL
ARG NEXT_PUBLIC_SUPABASE_ANON_KEY
RUN npm run build
USER node
CMD ["npm","start"]

FROM python:3.12-slim AS api
WORKDIR /app
COPY packages.txt requirements*.txt ./
RUN apt-get update && xargs -a packages.txt apt-get install -y --no-install-recommends libgomp1 && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu && pip install --no-cache-dir -r requirements-private.txt
COPY src ./src
COPY api.py storage.py drive_sync.py rag_engine.py ./
RUN useradd -m worker
USER worker
ENV PYTHONDONTWRITEBYTECODE=1
CMD ["uvicorn","api:app","--host","0.0.0.0","--port","8000"]
