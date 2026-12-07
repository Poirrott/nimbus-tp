# Faux service d'IA. Image MINIMALE (bon exemple à opposer à l'image de l'API).
FROM python:3.12-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app.py .

EXPOSE 9000
CMD ["python", "app.py"]
