FROM python:3.11-slim

WORKDIR /app

# Install OS packages if needed
RUN apt-get update && apt-get install -y \
    build-essential \
    libjpeg-dev libfreetype6-dev libpng-dev \
    libopenjp2-7-dev \
    tesseract-ocr \
 && rm -rf /var/lib/apt/lists/*

# Copy requirements (context is already /project/backend)
COPY requirements.txt ./requirements.txt

RUN pip install --no-cache-dir -r requirements.txt

# Copy backend source
COPY . .

# Create vectorstore directory
RUN mkdir -p /app/vectorstore

EXPOSE 8000

CMD ["uvicorn", "server:app", "--host", "0.0.0.0", "--port", "8000"]

