FROM python:3.11-slim

# Install system dependencies
RUN apt-get update && apt-get install -y \
    ffmpeg \
    git \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
WORKDIR /project
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy scripts
COPY scripts/ ./scripts/
COPY config.yaml .

# Create directories
RUN mkdir -p audio video output thumbnails temp logs credentials

# Set environment
ENV PYTHONPATH=/project

CMD ["python", "-c", "from scripts import Orchestrator; o = Orchestrator(); o.run()"]
