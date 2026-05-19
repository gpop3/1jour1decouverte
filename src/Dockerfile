FROM python:3.11-slim AS builder

WORKDIR /app

# hadolint ignore=DL3008
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir --user -r requirements.txt

FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PATH=/home/pythonuser/.local/bin:$PATH

WORKDIR /app

RUN useradd -m -u 1000 pythonuser && \
    mkdir -p /data && \
    chown pythonuser:pythonuser /data

COPY --from=builder /root/.local /home/pythonuser/.local
COPY --chown=pythonuser:pythonuser decouverte.py .

USER pythonuser

VOLUME /data

CMD ["python", "decouverte.py"]