#!/usr/bin/env python3
"""Classify audio transcripts with the exported ONNX intent model."""

import base64
import json
import time
from pathlib import Path

import numpy as np
import onnxruntime as ort
import requests
import sounddevice as sd
from scipy.signal import resample_poly
from tokenizers import Tokenizer
from moonshine_voice import MicTranscriber, ModelArch

API_URL = "https://e584b0e3-c476-4447-b234-29cccdd31031.sandbox-prod1-ef1.deepnoteproject.com/predict"
INTERVAL = 0.5
CLOUD = False
DEVICE = 1
SAMPLE_RATE = 48000

# Load the intent classifier only once.
model_dir = Path(__file__).resolve().parent / "results"
labels = json.loads((model_dir / "labels.json").read_text(encoding="utf-8"))
tokenizer = Tokenizer.from_file(str(model_dir / "tokenizer.json"))
options = ort.SessionOptions()
options.intra_op_num_threads = 1
options.inter_op_num_threads = 1
session = ort.InferenceSession(
    str(model_dir / "intent_classifier.onnx"),
    sess_options=options,
    providers=["CPUExecutionProvider"],
)


def act(class_id):
    global CLOUD, INTERVAL

    match class_id:
        case 0:
            CLOUD = True
        case 1:
            CLOUD = False
        case 2:
            INTERVAL = max(0.1, INTERVAL - 0.1)
        case 3:
            INTERVAL += 0.1
        case 4:
            print("Pollo\n")
        case _:
            print("FAIL!!!\n")


def stream_callback(indata, frames, callback_time, status):
    if status:
        print(f"Cloud audio: {status}")

    if not CLOUD:
        return

    audio_mono = indata.reshape(-1)
    audio_float32 = audio_mono.astype(np.float32) / np.float32(2**31)
    audio_16k = resample_poly(audio_float32, up=1, down=3).astype(np.float32)
    encoded = base64.b64encode(audio_16k.tobytes()).decode("ascii")

    try:
        response = requests.post(
            API_URL,
            json={"input": encoded, "sampling_rate": 16000},
            timeout=5,
        )
        response.raise_for_status()
        prediction = response.json()["output"]
        if CLOUD and isinstance(prediction, str) and prediction.strip():
            predict_intent(prediction)
    except requests.exceptions.RequestException as e:
        print(f"Cloud request failed: {e}")
    except (ValueError, KeyError) as e:
        print(f"Invalid cloud response: {e}")


def predict_intent(text):
    encoded = tokenizer.encode(text)
    input_ids = np.asarray([encoded.ids], dtype=np.int64)
    attention_mask = np.asarray([encoded.attention_mask], dtype=np.int64)
    logits = session.run(
        ["logits"], {"input_ids": input_ids, "attention_mask": attention_mask}
    )[0][0]
    probabilities = np.exp(logits - np.max(logits))
    probabilities /= probabilities.sum()
    class_id = int(np.argmax(probabilities))
    act(class_id)


def show_partial(text):
    pass


def show_line(line):
    if not CLOUD and line.text.strip():
        predict_intent(line.text)


def main():
    try:
        while True:
            if not CLOUD:
                print("Entering LOCAL mode")
                mic = (
                    MicTranscriber()
                    .language("en")
                    .model_arch(ModelArch.TINY_STREAMING)
                    .device(DEVICE)
                    .samplerate(SAMPLE_RATE)
                    .blocksize(4800)
                    .on_text(show_partial)
                    .on_line(show_line)
                )
                started = False
                try:
                    mic.load()
                    mic.start()
                    started = True
                    while not CLOUD:
                        time.sleep(INTERVAL)
                        print(f"CLOUD: {CLOUD}, Interval: {INTERVAL:.2f}")
                finally:
                    try:
                        if started:
                            mic.stop()
                    finally:
                        mic.close()
                    print("LOCAL microphone released")
            else:
                print("Entering CLOUD mode")
                with sd.InputStream(
                    device=DEVICE,
                    channels=1,
                    dtype="int32",
                    samplerate=SAMPLE_RATE,
                    blocksize=SAMPLE_RATE,
                    callback=stream_callback,
                ):
                    while CLOUD:
                        time.sleep(INTERVAL)
                        print(f"CLOUD: {CLOUD}, Interval: {INTERVAL:.2f}")
                print("CLOUD microphone released")
    except KeyboardInterrupt:
        print("Program terminated")


if __name__ == "__main__":
    main()
