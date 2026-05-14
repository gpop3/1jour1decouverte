FROM python:3.11-slim AS builder

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc=4:12.2.0-3 \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir --user -r requirements.txt


# --- ÉTAPE 2 : Image Finale ---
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