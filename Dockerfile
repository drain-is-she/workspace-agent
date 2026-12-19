FROM node:22-alpine AS ui
WORKDIR /app/frontend
COPY frontend/package*.json ./
RUN npm install
COPY frontend/ ./
RUN npm run build
FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY backend backend
COPY agent agent
COPY tools tools
COPY security security
COPY --from=ui /app/frontend/dist frontend/dist
RUN useradd --create-home appuser && mkdir -p /data && chown -R appuser /app /data
USER appuser
EXPOSE 8000
CMD ["uvicorn","backend.main:app","--host","0.0.0.0","--port","8000"]
