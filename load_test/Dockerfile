FROM python:3.11-slim-bookworm
WORKDIR /load
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY locustfile.py .
USER 10001:10001
EXPOSE 8089
ENTRYPOINT ["locust", "-f", "locustfile.py"]
