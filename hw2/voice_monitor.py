#!/usr/bin/env python3
"""Monitor temperature and humidity on a Raspberry Pi with local voice commands."""

import argparse
import json
import math
import os
import runpy
import sys
import time
import uuid
from datetime import datetime
from pathlib import Path


HW2_DIR = Path(__file__).resolve().parent
RESULTS_DIR = HW2_DIR / "results"
MIN_INTERVAL = 1.0
MAX_INTERVAL = 5.0
cloud_enabled = True
sampling_interval = 2.0
output_path = HW2_DIR / "monitor_output.py"
output_options = runpy.run_path(str(output_path)) if output_path.is_file() else {}
table_output = os.getenv("VOICE_MONITOR_TABLE") == "1"


def report(label, message, *, file=None):
    if table_output:
        message = f"{label}\t{message}"
    print(message, file=file)


def clamp_interval(seconds):
    return max(MIN_INTERVAL, min(MAX_INTERVAL, seconds))


class IntentClassifier:
    def __init__(self, model_dir, threshold):
        import numpy as np
        import onnxruntime as ort
        from tokenizers import Tokenizer

        model_dir = model_dir.resolve()
        tokenizer_path = model_dir / "tokenizer.json"
        labels_path = model_dir / "labels.json"
        gate_path = model_dir / "gatekeeper_opt.onnx"
        classifier_path = model_dir / "intent_classifier_opt.onnx"
        if model_dir == RESULTS_DIR:
            # Support the artifact locations used by HW2-E2E.ipynb.
            if not tokenizer_path.is_file():
                tokenizer_path = HW2_DIR / "models" / "tokenizer.json"
            if not labels_path.is_file():
                labels_path = HW2_DIR / "models" / "labels.json"
            if not gate_path.is_file():
                gate_path = HW2_DIR / "models" / "gatekeeper" / "gatekeeper_int4.onnx"

        self.np = np
        self.threshold = threshold
        self.labels = json.loads(labels_path.read_text(encoding="utf-8-sig"))
        self.gate_tokenizer = Tokenizer.from_file(str(tokenizer_path))
        self.intent_tokenizer = Tokenizer.from_file(str(tokenizer_path))
        for tokenizer, length in (
            (self.gate_tokenizer, 32),
            (self.intent_tokenizer, 64),
        ):
            tokenizer.enable_truncation(max_length=length)
            tokenizer.enable_padding(
                length=length, pad_id=tokenizer.token_to_id("[PAD]")
            )

        options = ort.SessionOptions()
        options.intra_op_num_threads = 2
        providers = ["CPUExecutionProvider"]
        self.gate = ort.InferenceSession(str(gate_path), options, providers=providers)
        self.classifier = ort.InferenceSession(
            str(classifier_path), options, providers=providers
        )

    def logits(self, text, tokenizer, session):
        encoded = tokenizer.encode(text)
        inputs = {
            "input_ids": self.np.asarray([encoded.ids], dtype=self.np.int64),
            "attention_mask": self.np.asarray(
                [encoded.attention_mask], dtype=self.np.int64
            ),
        }
        return session.run(["logits"], inputs)[0][0]

    def predict(self, text):
        gate_logits = self.logits(text, self.gate_tokenizer, self.gate)
        weights = self.np.exp(gate_logits - gate_logits.max())
        if weights[1] / weights.sum() < self.threshold:
            return "unknown"
        intent_logits = self.logits(text, self.intent_tokenizer, self.classifier)
        return self.labels[int(intent_logits.argmax())]

    def check_models(self):
        for tokenizer, session, classes in (
            (self.gate_tokenizer, self.gate, 2),
            (self.intent_tokenizer, self.classifier, len(self.labels)),
        ):
            logits = self.logits("device check", tokenizer, session)
            if logits.shape != (classes,) or not self.np.isfinite(logits).all():
                raise RuntimeError(
                    f"Invalid ONNX output for the model with {classes} classes."
                )


def apply_intent(intent):
    global cloud_enabled, sampling_interval

    if intent in ("enable_cloud", "disable_cloud"):
        cloud_enabled = intent == "enable_cloud"
        message = f"Cloud telemetry {'enabled' if cloud_enabled else 'disabled'}."
    elif intent in ("increase_interval", "decrease_interval"):
        step = 1.0 if intent == "increase_interval" else -1.0
        interval = clamp_interval(sampling_interval + step)
        if interval == sampling_interval:
            limit = "maximum" if step > 0 else "minimum"
            message = f"Sampling interval is already at the {limit} ({interval:.1f} s)."
        else:
            sampling_interval = interval
            message = f"Sampling interval: {sampling_interval:.1f} s."
    else:
        message = "No device action was executed."

    if output_options.get("SHOW_COMMAND_RESULTS", True):
        report("Last action", message)


def create_redis_client():
    import redis
    from dotenv import load_dotenv

    load_dotenv(HW2_DIR.parent / ".env.local")
    required = ("REDIS_HOST", "REDIS_PORT", "REDIS_USERNAME", "REDIS_PASSWORD")
    missing = [name for name in required if not os.getenv(name)]
    if missing:
        raise RuntimeError(f"Missing Redis settings: {', '.join(missing)}")
    return redis.Redis(
        host=os.environ["REDIS_HOST"],
        port=int(os.environ["REDIS_PORT"]),
        username=os.environ["REDIS_USERNAME"],
        password=os.environ["REDIS_PASSWORD"],
        decode_responses=True,
        socket_connect_timeout=5,
        socket_timeout=5,
    )


def main():
    global sampling_interval

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--threshold", type=float, default=0.5)
    parser.add_argument("--model-dir", type=Path, default=RESULTS_DIR)
    parser.add_argument("--interval", type=float, default=2.0)
    args = parser.parse_args()
    if not 0.0 < args.threshold < 1.0:
        parser.error("--threshold must be between 0 and 1 (exclusive)")
    if not math.isfinite(args.interval):
        parser.error("--interval must be finite")
    sampling_interval = clamp_interval(args.interval)

    import adafruit_dht
    from board import D4
    from moonshine_voice import MicTranscriber, ModelArch
    from redis.exceptions import RedisError

    try:
        engine = IntentClassifier(args.model_dir, args.threshold)
        engine.check_models()
    except Exception as error:
        raise RuntimeError(f"ONNX inference check failed: {error}") from error
    report("ONNX", "[ONNX] Gatekeeper and intent classifier passed inference checks.")

    transcript_received = False

    def on_line(line):
        nonlocal transcript_received
        transcript = line.text.strip()
        if transcript:
            if not transcript_received:
                report("Microphone", "[Microphone/ASR] First transcript received.")
                transcript_received = True
            intent = engine.predict(transcript)
            if output_options.get("SHOW_TRANSCRIPTS", True):
                report("Transcript", f"{transcript!r} -> {intent}")
            apply_intent(intent)

    mac_hex = f"{uuid.getnode():012x}"
    mac_address = ":".join(mac_hex[i : i + 2] for i in range(0, 12, 2))
    temperature_key = f"{mac_address}:temperature"
    humidity_key = f"{mac_address}:humidity"

    with create_redis_client() as redis_client:
        try:
            redis_client.ping()
        except RedisError as error:
            report(
                "Redis",
                f"[Redis Cloud] PING failed: {error}. Local sampling will continue.",
                file=sys.stderr,
            )
        else:
            report(
                "Redis",
                "[Redis Cloud] PING successful. TimeSeries writes will be checked on the first upload."
            )

        try:
            sensor = adafruit_dht.DHT11(D4)
        except Exception as error:
            raise RuntimeError(f"DHT11 initialization on D4 failed: {error}") from error

        sensor_online = None
        telemetry_online = None
        try:
            try:
                mic = (
                    MicTranscriber()
                    .language("en")
                    .model_arch(ModelArch.TINY_STREAMING)
                    .blocksize(4800)
                    .on_line(on_line)
                )
            except Exception as error:
                raise RuntimeError(
                    f"Moonshine microphone setup failed: {error}"
                ) from error
            try:
                try:
                    mic.load()
                    mic.start()
                except Exception as error:
                    raise RuntimeError(
                        f"Moonshine microphone startup failed: {error}"
                    ) from error
                try:
                    report(
                        "Microphone",
                        "[Microphone/ASR] Listener started. Say a command to verify audio capture."
                    )
                    while True:
                        try:
                            temperature = sensor.temperature
                            humidity = sensor.humidity
                            if temperature is None or humidity is None:
                                raise RuntimeError("Temperature or humidity is missing")
                        except RuntimeError as error:
                            if sensor_online is not False:
                                report(
                                    "DHT11",
                                    f"[DHT11] Read failed: {error}. Retrying on the next cycle.",
                                    file=sys.stderr,
                                )
                            sensor_online = False
                        else:
                            if sensor_online is not True:
                                report(
                                    "DHT11",
                                    "[DHT11] Valid temperature and humidity received."
                                )
                            sensor_online = True
                            now = datetime.now()
                            if output_options.get("SHOW_SENSOR_SAMPLES", True):
                                report(
                                    "Sample",
                                    f"{now:%H:%M:%S} | {temperature} °C | {humidity} %RH"
                                    if table_output
                                    else f"{now:%Y-%m-%d %H:%M:%S.%f} - {temperature_key} = {temperature} and humidity = {humidity}",
                                )
                            if cloud_enabled:
                                timestamp_ms = int(now.timestamp() * 1000)
                                try:
                                    series = redis_client.ts()
                                    series.add(
                                        temperature_key, timestamp_ms, temperature
                                    )
                                    series.add(humidity_key, timestamp_ms, humidity)
                                except RedisError as error:
                                    if telemetry_online is not False:
                                        report(
                                            "Redis",
                                            f"[Redis TimeSeries] Upload failed: {error}. Retrying on the next sample.",
                                            file=sys.stderr,
                                        )
                                    telemetry_online = False
                                else:
                                    if telemetry_online is not True:
                                        report(
                                            "Redis",
                                            "[Redis TimeSeries] Both sensor series accepted the sample."
                                        )
                                    telemetry_online = True
                            else:
                                telemetry_online = None
                                if output_options.get("SHOW_CLOUD_PAUSED", True):
                                    report("Redis", "Cloud telemetry is off.")
                        time.sleep(sampling_interval)
                finally:
                    mic.stop()
            finally:
                mic.close()
        except KeyboardInterrupt:
            pass
        finally:
            sensor.exit()


if __name__ == "__main__":
    try:
        main()
    except (ImportError, OSError, RuntimeError, ValueError) as error:
        sys.exit(f"Voice monitor: {error}")
