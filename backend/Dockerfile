FROM python:3.13-slim-bookworm AS deps
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PYTHONUTF8=1 PIP_DISABLE_PIP_VERSION_CHECK=1
WORKDIR /app
COPY backend/requirements-linux.txt /tmp/requirements.txt
RUN --mount=type=cache,target=/root/.cache/pip \
    pip install --only-binary=:all: --index-url https://download.pytorch.org/whl/cpu torch==2.15.0+cpu && \
    pip install --only-binary=:all: -r /tmp/requirements.txt && pip check
FROM deps
RUN useradd -m -u 10001 app && mkdir /model /embedding /state && chown app:app /model /embedding /state
ENV PLAGIARISM_PROFILE=h0 PLAGIARISM_E5_PATH=/model/e5 PLAGIARISM_PROFILE_CACHE=/embedding \
    HF_HOME=/model/hub HF_HUB_DISABLE_IMPLICIT_TOKEN=1 TOKENIZERS_PARALLELISM=false \
    OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1
COPY backend/src backend/src
COPY backend/main.py backend/main.py
COPY backend/scripts/bootstrap_admin.py backend/scripts/
COPY database/schema.sql database/
COPY datasets datasets
COPY experiments/results experiments/results
COPY scripts scripts
USER 10001:10001
HEALTHCHECK --interval=20s --timeout=8s --start-period=180s CMD ["python","-c","import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/health',timeout=6)"]
CMD ["python","scripts/container.py","serve"]
