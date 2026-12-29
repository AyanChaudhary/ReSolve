ARG BACKEND_IMAGE=dsa-backend:local
FROM ${BACKEND_IMAGE}
USER root
RUN apt-get update && apt-get install -y --no-install-recommends postgresql-client-17 age && rm -rf /var/lib/apt/lists/*
COPY backup.py /srv/backup.py
USER dsa
CMD ["python","/srv/backup.py"]
