FROM python:3.13.18-slim@sha256:8ecf205d1da0963036b80808e1d91b2a92c6eb305ecf9e663b5b4934e33d0f1f
WORKDIR /srv
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
RUN groupadd -g 1000 render-secrets && useradd --system --home /srv -G render-secrets dsa && install -d -o dsa -m 700 /data/ledger /data/artifacts
COPY backend/requirements.lock .
RUN pip install --no-cache-dir --require-hashes -r requirements.lock && python -m pip uninstall --yes pip
COPY api/openapi.json api/openapi.json
COPY backend/app backend/app
USER dsa
EXPOSE 10000
ENTRYPOINT ["python","-m","backend.app.hosted_entrypoint"]
CMD ["python","-m","uvicorn","backend.app.main:app","--host","0.0.0.0","--port","10000","--no-access-log"]
