# AXON Gateway — öffentliches Agent-Verzeichnis
#
# Liest die Registry über die gRPC-Discovery des axond-Daemons und stellt sie
# als HTML-Seite und JSON-API bereit. Läuft im selben Docker-Netz wie axond.
#
# Build aus dem Repository-Wurzelverzeichnis:
#   docker build -f gateway/Dockerfile -t axon-gateway:latest .

FROM python:3.12-slim-bookworm

WORKDIR /app

COPY gateway/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Proto-Stubs beim Build aus der EINEN Quelle im Repository erzeugen —
# bewusst keine Kopie im Gateway-Verzeichnis, damit die Schemata nicht
# auseinanderlaufen koennen.
COPY proto/ /app/proto/
RUN python -m grpc_tools.protoc \
      -I /app/proto \
      --python_out=/app \
      --grpc_python_out=/app \
      /app/proto/axon_manifest.proto

COPY gateway/app.py /app/app.py

# Nicht als root laufen — die Anwendung braucht keine Schreibrechte.
RUN useradd --create-home --uid 10001 gateway && chown -R gateway:gateway /app
USER gateway

ENV AXON_GRPC_ADDR=axond:50051

EXPOSE 8100

HEALTHCHECK --interval=30s --timeout=5s --retries=3 \
  CMD python3 -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8100/health',timeout=3).status==200 else 1)"

CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8100", "--log-level", "info"]
