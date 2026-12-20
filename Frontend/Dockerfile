# 1. Lightweight Python 3.11 base image
FROM python:3.11-slim

# 2. Prevent .pyc files and flush logs immediately
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# 3. Working directory inside the container
WORKDIR /app

# 4. Install Python dependencies (cached unless requirements.txt changes)
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt

# 5. Copy the Streamlit frontend source code
COPY . .

# 6. Document the port Streamlit listens on
EXPOSE 8501

# 7. Run Streamlit on 0.0.0.0 in headless mode (required inside Docker)
CMD ["streamlit", "run", "app.py", "--server.address=0.0.0.0", "--server.port=8501", "--server.headless=true"]