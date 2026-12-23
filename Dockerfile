FROM python:3.11-slim-bookworm

RUN apt-get update && apt-get install -y --no-install-recommends wkhtmltopdf libglib2.0-0 && apt-get clean && rm -rf /var/lib/apt/lists/*
COPY requirements.txt .
RUN pip3 install --upgrade pip -r requirements.txt
COPY . .
ENV FLASK_APP=converter_api.py
EXPOSE 8080

CMD ["flask", "run", "--host=0.0.0.0", "--port=8080"]