# Примеры использования

## Одношаговый сценарий на Python

```python
import requests

BASE_URL = "http://127.0.0.1:5000"


def convert_xml_to_pdf(xml_path: str, pdf_path: str):
    """Отправляет XML и сохраняет полученный PDF."""
    with open(xml_path, "rb") as file:
        response = requests.post(
            f"{BASE_URL}/convert_xml_to_pdf",
            data=file.read(),
        )

    if response.status_code == 200:
        with open(pdf_path, "wb") as file:
            file.write(response.content)
    else:
        print(response.status_code, response.text)


if __name__ == "__main__":
    convert_xml_to_pdf("38_00_000000_1.xml", "result.pdf")
```

## Двухшаговый сценарий на Python

Полезен, когда капчу нужно решить вручную или передать во внешний сервис.

```python
import uuid

import requests

BASE_URL = "http://127.0.0.1:5000"


def convert_with_manual_captcha(xml_path: str, solve_captcha, pdf_path: str):
    """
    solve_captcha: callable(png_bytes) -> str — возвращает текст капчи
    (например, показывает картинку пользователю и получает ввод).
    """
    statement_guid = str(uuid.uuid4())

    # Шаг 1: получаем капчу
    with open(xml_path, "rb") as file:
        response = requests.post(
            f"{BASE_URL}/get_captcha",
            headers={"statementGuid": statement_guid},
            data=file.read(),
        )

    if response.status_code != 200:
        print(response.status_code, response.text)
        return

    captcha_text = solve_captcha(response.content)

    # Шаг 2: отправляем распознанный текст капчи
    response = requests.post(
        f"{BASE_URL}/convert_continue",
        headers={"statementGuid": statement_guid},
        data=captcha_text.encode("utf-8"),
    )

    if response.status_code == 200:
        with open(pdf_path, "wb") as file:
            file.write(response.content)
    else:
        print(response.status_code, response.text)
```

## Примеры с curl

### Одношаговый сценарий

```bash
curl -X POST http://127.0.0.1:5000/convert_xml_to_pdf \
  --data-binary @38_00_000000_1.xml \
  -o result.pdf
```

### Двухшаговый сценарий

```bash
GUID=$(python -c "import uuid; print(uuid.uuid4())")

# 1. Получить капчу
curl -X POST "http://127.0.0.1:5000/get_captcha" \
  -H "statementGuid: $GUID" \
  --data-binary @38_00_000000_1.xml \
  -o captcha.png

# 2. Открыть captcha.png, распознать текст и отправить его
curl -X POST "http://127.0.0.1:5000/convert_continue" \
  -H "statementGuid: $GUID" \
  --data-binary "РАСПОЗНАННЫЙ_ТЕКСТ" \
  -o result.pdf
```

## Массовая конвертация

```python
from pathlib import Path

import requests

BASE_URL = "http://127.0.0.1:5000"
INPUT_DIR = Path("xml_files")
OUTPUT_DIR = Path("pdf_results")

OUTPUT_DIR.mkdir(exist_ok=True)

for xml_file in INPUT_DIR.glob("*.xml"):
    with open(xml_file, "rb") as file:
        response = requests.post(
            f"{BASE_URL}/convert_xml_to_pdf",
            data=file.read(),
        )

    if response.status_code == 200:
        output = OUTPUT_DIR / f"{xml_file.stem}.pdf"
        output.write_bytes(response.content)
        print(f"OK: {xml_file.name} -> {output.name}")
    else:
        print(f"ERROR: {xml_file.name}: {response.status_code} {response.text}")
```
