# Use Red Hat Universal Base Image (UBI) with Python 3.9
FROM registry.access.redhat.com/ubi8/python-39

# Set working directory
WORKDIR /app

# Upgrade pip to latest version
RUN pip install --upgrade pip

# Copy requirements file first to leverage Docker cache
COPY requirements.txt .

# Install dependencies
RUN pip install -r requirements.txt

# Copy the rest of the application code
COPY src/ src/

# Set Python path to include src
ENV PYTHONPATH=/app

# Default command to run the monitor
CMD ["python", "src/monitor.py"]

