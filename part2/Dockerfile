FROM python:3.12-slim
WORKDIR /app
LABEL org.opencontainers.image.title="lab-queue"
COPY app/ ./app/
EXPOSE 8000
CMD ["python", "-m", "app.server"]
