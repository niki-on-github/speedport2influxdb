FROM python:3.15.3-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY speedport_status.py .

CMD ["python", "-u", "speedport_status.py"]
