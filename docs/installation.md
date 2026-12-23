# Установка и запуск

## Требования

- Python 3.11 (рекомендуется, соответствует образу Docker).
- Установленный `wkhtmltopdf` (нужен для `pdfkit`).
- Свободный порт для HTTP-сервера (по умолчанию 5000 локально, 8080 в Docker).

!!! note "wkhtmltopdf"
    `pdfkit` — это Python-обёртка над утилитой `wkhtmltopdf`, которую необходимо
    установить отдельно на уровне операционной системы.

## Установка зависимостей

Создайте и активируйте виртуальное окружение, затем установите зависимости:

```bash
python -m venv .venv

# Windows
.venv\Scripts\activate

# Linux / macOS
source .venv/bin/activate

pip install --upgrade pip
pip install -r requirements.txt
```

Установка `wkhtmltopdf`:

=== "Debian / Ubuntu"
    ```bash
    sudo apt-get update
    sudo apt-get install -y wkhtmltopdf
    ```

=== "macOS"
    ```bash
    brew install wkhtmltopdf
    ```

=== "Windows"
    Скачайте установщик с [официального сайта](https://wkhtmltopdf.org/downloads.html)
    и добавьте исполняемый файл в `PATH`.

## Модель распознавания капчи

В корне проекта должен находиться файл обученной модели `pred.keras` — он загружается
при старте сервиса. Подробнее о модели — в разделе
[Модель распознавания капчи](captcha-model.md).

## Запуск сервиса

### Через Flask CLI

```bash
flask --app converter_api.py run --host=0.0.0.0 --port=5000
```

### Через Python

```bash
python -m flask --app converter_api.py run --host=0.0.0.0 --port=5000
```

После запуска сервис доступен по адресу `http://127.0.0.1:5000`.

## Проверка работоспособности

Отправьте XML-файл на одношаговый эндпоинт:

```bash
curl -X POST http://127.0.0.1:5000/convert_xml_to_pdf \
  --data-binary @38_00_000000_1.xml \
  -o result.pdf
```

В случае успеха в файле `result.pdf` появится сконвертированный документ.

## Возможные проблемы

| Проблема | Причина / решение |
| --- | --- |
| `OSError` при импорте `pdfkit` | Не установлен `wkhtmltopdf` или он не в `PATH`. |
| Ошибка загрузки модели | Отсутствует файл `pred.keras` в рабочей директории сервиса. |
| `captcha error` | Превышено число попыток (`MAX_TRYES = 20`) при загрузке файла на Росреестр. |
| `check error` | Превышено число попыток на этапе проверки документа. |
| `Transform error on Rosreestr side` | Росреестр вернул ошибку трансформации; проверьте документ вручную на [checking-ed](https://lk.rosreestr.ru/checking-ed). |
