FROM python:3.14-slim
WORKDIR /srv/biodessert
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY app/ app/
COPY recursos/pof/publicacao.json recursos/pof/publicacao.json
COPY deploy/publico.py deploy/publico.py
USER 65534:65534
CMD ["python", "-m", "deploy.publico"]
