FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application files
COPY autoscout_scraper.py .
COPY notifier.py .
COPY search_config.csv .

# Create results directory
RUN mkdir -p results

# Set environment variables
ENV PYTHONUNBUFFERED=1

# Run the scraper
CMD ["python", "autoscout_scraper.py"]
