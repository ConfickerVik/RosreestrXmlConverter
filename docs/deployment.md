# Развертывание (Docker)

## Сборка образа

В корне проекта находится готовый `Dockerfile`. Для сборки образа выполните:

```bash
docker build -t rosreestr-xml-converter .
```

## Запуск контейнера

Сервис внутри контейнера слушает порт `8080`. Для запуска:

```bash
docker run -d \
  --name rosreestr-xml-converter \
  -p 8080:8080 \
  rosreestr-xml-converter
```

После запуска сервис доступен по адресу `http://127.0.0.1:8080`.

## Проверка работы в контейнере

```bash
curl -X POST http://127.0.0.1:8080/convert_xml_to_pdf \
  --data-binary @38_00_000000_1.xml \
  -o result.pdf
```

## Содержимое Dockerfile

```dockerfile
FROM python:3.11-slim-bookworm

RUN apt-get update && apt-get install -y --no-install-recommends wkhtmltopdf libglib2.0-0 && apt-get clean && rm -rf /var/lib/apt/lists/*
COPY requirements.txt .
RUN pip3 install --upgrade pip -r requirements.txt
COPY . .
ENV FLASK_APP=converter_api.py
EXPOSE 8080

CMD ["flask", "run", "--host=0.0.0.0", "--port=8080"]
```

Пояснения:

- **`wkhtmltopdf`** — утилита для конвертации HTML в PDF (используется `pdfkit`).
- **`libglib2.0-0`** — системная библиотека, необходимая для `opencv-python`.
- **`ENV FLASK_APP=converter_api.py`** — указывает Flask точку входа.
- **`EXPOSE 8080`** — порт, на котором работает сервис.

## Примечания для продакшена

- Контейнер хранит временные файлы (`file.xml`, `captcha.png`, `file_*.xml`) в
  рабочей директории. Для изоляции состояния рассмотрите использование томов или
  временного хранилища.
- Сессии двухшагового сценария (`sessions`) хранятся в памяти процесса и не
  переживают перезапуск контейнера.
- Для запуска нескольких реплик потребуется внешнее хранилище сессий и временных файлов.
- Сертификат `_.rosreestr.ru.crt` копируется в образ через `COPY . .`; при работе
  с Росреестром используется `httpx` с отключённой проверкой сертификата
  (`verify=False`).
