from flask import Flask, Response, request
import httpx
import numpy as np
from tensorflow import keras
import tensorflow as tf
from tensorflow.keras import layers
import pdfkit
import uuid
import io
import os
import threading

app = Flask(__name__)

MAX_TRYES = 20

def decode_batch_predictions(pred):
    input_len = np.ones(pred.shape[0]) * pred.shape[1]
    # Use greedy search. For complex tasks, you can use beam search
    results = keras.backend.ctc_decode(pred, input_length=input_len, greedy=True)[0][0][
        :, :5
    ]
    # Iterate over the results and get back the text
    output_text = []
    for res in results:
        res = tf.strings.reduce_join(num_to_char(res)).numpy().decode("utf-8")
        output_text.append(res)
    return output_text

def encode_single_sample(img_path, label):
    # 1. Read image
    img = tf.io.read_file(img_path)
    # 2. Decode and convert to grayscale
    img = tf.io.decode_png(img, channels=1)
    # 3. Convert to float32 in [0, 1] range
    img = tf.image.convert_image_dtype(img, tf.float32)
    # 5. Transpose the image because we want the time
    # dimension to correspond to the width of the image.
    img = tf.transpose(img, perm=[1, 0, 2])
    # 6. Map the characters in label to numbers
    # label = char_to_num(tf.strings.unicode_split(label, input_encoding="UTF-8"))
    # 7. Return a dict as our model is expecting two inputs
    return {"image": img, "label": label}

characters = ['1', '2', '3', '4', '5', '6', '7', '8', '9', 'а', 'б', 'в', 'г', 'д', 'е', 'и', 'к', 'л', 'м', 'н', 'п', 'р', 'с', 'т', 'у', 'ф', 'х', 'ч', 'э', 'я']
char_to_num = layers.StringLookup(
        vocabulary=list(characters), mask_token=None
    )
num_to_char = layers.StringLookup(
    vocabulary=char_to_num.get_vocabulary(), mask_token=None, invert=True
)

model = keras.models.load_model(r'./models/pred.keras')

# Хранилище сессий между /get_captcha и /convert_continue.
# Ключ - statementGuid, который /get_captcha возвращает клиенту,
# а клиент присылает обратно в заголовке X-Statement-Guid.
sessions = {}
sessions_lock = threading.Lock()


def _save_session(statement_guid, client, xml_path):
    with sessions_lock:
        sessions[statement_guid] = {"session": client, "xml_path": xml_path}


def _pop_session(statement_guid):
    with sessions_lock:
        return sessions.pop(statement_guid, None)


def _cleanup_session(statement_guid):
    state = _pop_session(statement_guid)
    if state is None:
        return
    state["session"].close()
    try:
        os.remove(state["xml_path"])
    except OSError as e:
        print(f"Failed to remove {state['xml_path']}: {e}")

@app.post("/convert_xml_to_pdf")
def convert_xml_to_pdf():
    print("request to /convert_xml_to_pdf has been received")

    if not len(request.get_data()):
        return "Empty data"

    session = httpx.Client(verify=False)

    with open("file.xml", "wb") as file:
        file.write(request.get_data())

    statementGuid = str(uuid.uuid4())

    code = 0
    counter = 0
    while code != 200:
        try:
            captcha = session.get("https://lk.rosreestr.ru/account-back/captcha.png")
        except:
            continue

        with open("captcha.png", "wb") as file:
            file.write(captcha.content)

        validation_dataset = tf.data.Dataset.from_tensor_slices((["captcha.png"], ["test"]))

        validation_dataset = (
            validation_dataset.map(
                encode_single_sample, num_parallel_calls=tf.data.AUTOTUNE
            )
            .batch(1)
            .prefetch(buffer_size=tf.data.AUTOTUNE)
        )

        for batch in validation_dataset.take(1):
            batch_images = batch["image"]
            batch_labels = batch["label"]

            preds = model.predict(batch_images, verbose=0)
            pred_texts = decode_batch_predictions(preds)


        captcha = pred_texts[0]
        payload = {
            "statementGuid": statementGuid,
            "captcha": captcha,
        }

        # file = {io.BufferedReader(io.BytesIO(request.get_data()))}
        # # file.__setattr__("name", "38_01_000000_3320.xml")
        # print(file.name)

        files = {'file': open("file.xml", 'rb')}
        try:
            upload_file = session.post("https://lk.rosreestr.ru/account-back/check-doc/uploadFile", data=payload, files = files)
            code = upload_file.status_code
        except:
            code = 0

        counter += 1

        if counter > MAX_TRYES:
            return "captcha error"

    payload = {
        "statementGuid": statementGuid,
        "captcha": captcha,
        "xmlFile": "file.xml",
        "sigFile":"",
        "justSignatureCheck": False,
    }

    code = 0
    counter = 0
    while code != 200:
        try:
            check = session.post("https://lk.rosreestr.ru/account-back/check-doc/check", json=payload)
            code = check.status_code

            if check.json().get("transformStatus") in "ERROR":
                return "Transform error on Rosreestr side. Pease check document on https://lk.rosreestr.ru/checking-ed", 400
        except:
            code = 0

        counter += 1

        if counter > MAX_TRYES:
            return "check error"

    code = 0
    counter = 0
    while code != 200:
        try:
            html = session.get(f"https://lk.rosreestr.ru/account-back/check-doc/view/{statementGuid}")
            code = check.status_code
        except:
            code = 0

        counter += 1

        if counter > MAX_TRYES:
            return "html error"

    # with open(results + "html/" + document.split(".")[0] + ".html", "w") as file:
    #     file.write(html.text)

    try:
        delete_1 = session.delete(f"https://lk.rosreestr.ru/account-back/check-doc/delete/{statementGuid}")
        delete_2 = session.delete(f"https://lk.rosreestr.ru/account-back/check-doc/delete-sig/{statementGuid}")
    except:
        pass

    pdf = pdfkit.from_string(html.text, False)

    response = Response(pdf, content_type='application/pdf')
    response.headers['Content-Disposition'] = 'inline; filename="converted.pdf"'

    return response


@app.post("/get_captcha")
def get_captcha():
    print("request to /get_captcha has been received")

    if not len(request.get_data()):
        return "Empty data"

    statement_guid = request.headers.get("statementGuid")
    if not statement_guid:
        return "Missing statementGuid query parameter", 400

    xml_path = f"file_{statement_guid}.xml"

    with open(xml_path, "wb") as file:
        file.write(request.get_data())

    client = httpx.Client(verify=False)

    try:
        captcha = client.get("https://lk.rosreestr.ru/account-back/captcha.png")
    except Exception as e:
        print(e)
        client.close()
        os.remove(xml_path)
        return "captcha error"

    _save_session(statement_guid, client, xml_path)

    return Response(captcha.content, content_type="image/png")


@app.post("/convert_continue")
def convert_continue():
    print("request to /convert_continue has been received")

    statement_guid = request.headers.get("statementGuid")
    if not statement_guid:
        return "Missing statementGuid query parameter", 400

    with sessions_lock:
        state = sessions.get(statement_guid)

    if state is None:
        return "Unknown or expired statementGuid, call /get_captcha again", 400

    session = state["session"]
    xml_path = state["xml_path"]
    captcha = request.get_data().decode("utf-8")

    code = 0
    counter = 0
    while code != 200:

        payload = {
            "statementGuid": statement_guid,
            "captcha": captcha,
        }

        try:
            with open(xml_path, 'rb') as f:
                files = {'file': f}
                upload_file = session.post("https://lk.rosreestr.ru/account-back/check-doc/uploadFile", data=payload,
                                           files=files)
            code = upload_file.status_code
        except:
            code = 0

        counter += 1

        if counter > MAX_TRYES:
            _cleanup_session(statement_guid)
            return "captcha error"

    payload = {
        "statementGuid": statement_guid,
        "captcha": captcha,
        "xmlFile": xml_path,
        "sigFile": "",
        "justSignatureCheck": False,
    }

    code = 0
    counter = 0
    while code != 200:
        try:
            check = session.post("https://lk.rosreestr.ru/account-back/check-doc/check", json=payload)
            code = check.status_code

            if check.json().get("transformStatus") in "ERROR":
                _cleanup_session(statement_guid)
                return "Transform error on Rosreestr side. Pease check document on https://lk.rosreestr.ru/checking-ed", 400
        except:
            code = 0

        counter += 1

        if counter > MAX_TRYES:
            _cleanup_session(statement_guid)
            return "check error"

    code = 0
    counter = 0
    while code != 200:
        try:
            html = session.get(f"https://lk.rosreestr.ru/account-back/check-doc/view/{statement_guid}")
            code = html.status_code
        except:
            code = 0

        counter += 1

        if counter > MAX_TRYES:
            _cleanup_session(statement_guid)
            return "html error"

    try:
        session.delete(f"https://lk.rosreestr.ru/account-back/check-doc/delete/{statement_guid}")
        session.delete(f"https://lk.rosreestr.ru/account-back/check-doc/delete-sig/{statement_guid}")
    except:
        pass

    pdf = pdfkit.from_string(html.text, False)

    _cleanup_session(statement_guid)

    response = Response(pdf, content_type='application/pdf')
    response.headers['Content-Disposition'] = 'inline; filename="converted.pdf"'

    return response
