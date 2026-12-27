FROM node:22-alpine AS frontend-build
WORKDIR /web
COPY frontend/package*.json ./
RUN npm ci
COPY frontend ./
RUN npm run build

FROM python:3.13-slim
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 && apt-get clean
WORKDIR /app
COPY backend/requirements.txt ./backend/requirements.txt
RUN pip install --no-cache-dir -r backend/requirements.txt
RUN pip install --no-cache-dir 'https://github.com/abetlen/llama-cpp-python/releases/download/v0.3.38/llama_cpp_python-0.3.38-py3-none-manylinux2014_x86_64.manylinux_2_17_x86_64.whl#sha256=9a27213ff2b65614f3a25d87cf1721829588ed475650e84ded16a8dedb033426'
ENV SITECLAUSE_MODEL=/app/model.gguf
COPY backend/app/install_model.py /tmp/install_model.py
RUN python /tmp/install_model.py "$SITECLAUSE_MODEL"
COPY backend ./backend
RUN echo '{"options":["Which revision applies?","Which scope applies?"],"context":{}}' | python backend/app/worker.py "$SITECLAUSE_MODEL"
COPY --from=frontend-build /web/dist ./frontend/dist
ENV PYTHONPATH=/app/backend
ENV SITECLAUSE_DEMO_MODE=true SITECLAUSE_HOSTED=1
EXPOSE 10000
CMD ["sh","-c","uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-10000}"]
