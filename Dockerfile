FROM python:3.11-alpine

WORKDIR /app
COPY bridge/ ./bridge/
RUN adduser -D appuser
USER appuser

EXPOSE 5500
CMD ["python3", "-m", "bridge.server", "--host", "0.0.0.0", "--port", "5500"]
