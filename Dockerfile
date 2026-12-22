FROM python:3.12-slim
WORKDIR /app
COPY atlas ./atlas
RUN mkdir -p /app/data && chown -R 10001:10001 /app
USER 10001
EXPOSE 8000
CMD ["python", "-m", "atlas"]
