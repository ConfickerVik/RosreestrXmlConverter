# RosreestrXmlConverter

Сервис конвертации XML-документов Росреестра в PDF с автоматическим распознаванием капчи.

`RosreestrXmlConverter` — HTTP-сервис на Flask, который автоматизирует проверку XML-документов
(выписок, межевых и технических планов и т. д.) через официальный сервис Росреестра и возвращает
готовый PDF-документ. Капча распознаётся нейросетью на Keras/TensorFlow.

## Возможности

- Одношаговый сценарий: `POST /convert_xml_to_pdf` (капча распознаётся автоматически).
- Двухшаговый сценарий: `POST /get_captcha` + `POST /convert_continue` (для ручного или внешнего решения капчи).
- Распознавание капчи нейросетью (CTC + OCR, `pred.keras`).
- Развертывание в Docker.

## Установка

Требования: Python 3.11 и установленный `wkhtmltopdf`.

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Запуск

```bash
flask --app converter_api.py run --host=0.0.0.0 --port=5000
```

Сервис будет доступен по адресу `http://127.0.0.1:5000`.

## Использование

### Одношаговый сценарий

```bash
curl -X POST http://127.0.0.1:5000/convert_xml_to_pdf \
  --data-binary @38_00_000000_1.xml \
  -o result.pdf
```

### Двухшаговый сценарий

```bash
GUID=$(python -c "import uuid; print(uuid.uuid4())")

curl -X POST "http://127.0.0.1:5000/get_captcha" \
  -H "statementGuid: $GUID" \
  --data-binary @38_00_000000_1.xml \
  -o captcha.png

curl -X POST "http://127.0.0.1:5000/convert_continue" \
  -H "statementGuid: $GUID" \
  --data-binary "РАСПОЗНАННЫЙ_ТЕКСТ" \
  -o result.pdf
```

## Docker

```bash
docker build -t rosreestr-xml-converter .
docker run -d --name rosreestr-xml-converter -p 8080:8080 rosreestr-xml-converter
```

## API

| Метод | Эндпоинт | Описание |
| --- | --- | --- |
| `POST` | `/convert_xml_to_pdf` | Принимает XML, возвращает PDF (капча распознаётся автоматически). |
| `POST` | `/get_captcha` | Принимает XML, возвращает изображение капчи. |
| `POST` | `/convert_continue` | Принимает текст капчи, возвращает PDF. |

## Документация

Полная документация собрана на [MkDocs](https://www.mkdocs.org/) и находится в каталоге [`docs/`](docs/index.md):

- [Обзор проекта](docs/overview.md)
- [Установка и запуск](docs/installation.md)
- [Справочник API](docs/api.md)
- [Примеры использования](docs/usage.md)
- [Модель распознавания капчи](docs/captcha-model.md)
- [Развертывание (Docker)](docs/deployment.md)

### Сборка документации

```bash
pip install mkdocs mkdocs-material
mkdocs serve      # локальный просмотр: http://127.0.0.1:8000
mkdocs build      # сборка статического сайта в каталог site/
```

## Структура проекта

```
.
├── converter_api.py        # Flask-сервис (основной модуль)
├── example.py              # пример клиента
├── model.keras             # модель обучения (артефакт)
├── pred.keras              # обученная модель распознавания капчи
├── requirements.txt        # зависимости Python
├── Dockerfile              # сборка Docker-образа
├── _.rosreestr.ru.crt      # сертификат Росреестра
├── mkdocs.yml              # конфигурация документации
└── docs/                   # документация (MkDocs)
```

## Технологии

Python · Flask · httpx · TensorFlow / Keras · pdfkit (wkhtmltopdf) · Docker
