FROM python:3.12-slim
WORKDIR /app

# The CPU build of PyTorch is much smaller than the default one.
RUN pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu
COPY requirements.txt requirements-models.txt ./
RUN pip install --no-cache-dir -r requirements.txt -r requirements-models.txt

COPY data ./data
COPY zakonrag ./zakonrag
COPY evaluation ./evaluation

RUN useradd --create-home app && mkdir /models && chown -R app /models evaluation
USER app
ENV HF_HOME=/models
EXPOSE 8000
CMD ["sh", "-c", "python -m zakonrag.index && exec uvicorn zakonrag.api:app --host 0.0.0.0 --port 8000"]
