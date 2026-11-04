FROM python:3.12.7-slim

WORKDIR /app
COPY repo/ /app/
COPY requirements.lock /tmp/requirements.lock
RUN pip install --no-cache-dir -r /tmp/requirements.lock
