# 1. Lightweight Python 3.11 base image (matches your local .venv)
FROM python:3.11-slim

# 2. Prevent .pyc files and flush logs immediately to `docker logs`
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# 3. Working directory inside the container
WORKDIR /app

# 4. Install CPU-only PyTorch in its own cached layer first
#    (keeps the image much smaller than CUDA PyTorch and avoids re-downloading on code/req changes)
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu

# 5. Copy and install remaining Python dependencies (cached unless requirements.txt changes)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 6. Copy backend app and custom GPT model code
COPY app ./app
COPY model ./model

# 7. Create directory for the SQLite database volume mount
RUN mkdir -p /app/data

# 8. Document the port Uvicorn listens on
EXPOSE 8000

# 9. Bind to 0.0.0.0 (not 127.0.0.1) so Docker port forwarding & other containers can reach it
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]