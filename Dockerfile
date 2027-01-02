FROM python:3.13-slim
WORKDIR /app
COPY pyproject.toml README.md LICENSE ./
COPY onboardflow onboardflow
# Editable install keeps the files where the code expects them.
RUN pip install --no-cache-dir -e . && useradd --create-home app && mkdir /data && chown app /data
USER app
EXPOSE 8000
HEALTHCHECK --interval=5s --timeout=3s --retries=10 CMD python -c "import urllib.request;urllib.request.urlopen('http://localhost:8000/health')"
CMD ["uvicorn", "onboardflow.main:app", "--host", "0.0.0.0", "--port", "8000"]
