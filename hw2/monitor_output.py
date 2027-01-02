"""Display live voice-monitor status in an interactive terminal."""

import os
import re
import shutil
import subprocess
import sys
from pathlib import Path


COMPACT_OUTPUT = True
SHOW_SENSOR_SAMPLES = True
SHOW_TRANSCRIPTS = True
SHOW_COMMAND_RESULTS = True
SHOW_CLOUD_PAUSED = True
SHOW_MIC_OVERFLOW = False


def format_row(label, message):
    width = max(1, shutil.get_terminal_size().columns - 1)
    message = "".join(char for char in message if char.isprintable())
    return f"{label:<18} | {message}"[:width]


def draw_table(rows):
    width = max(1, shutil.get_terminal_size().columns - 1)
    lines = ["VOICE MONITOR  |  Ctrl+C to stop", "-" * width]
    lines.extend(format_row(label, message) for label, message in rows.items())
    print("\033[H\033[J" + "\r\n".join(lines), end="", flush=True)


def update_row(rows, label, message):
    if rows.get(label) == message:
        return
    rows[label] = message
    line = list(rows).index(label) + 3
    print(f"\033[{line};1H\033[2K{format_row(label, message)}", end="", flush=True)


def main():
    monitor = Path(__file__).with_name("voice_monitor.py")
    command = [sys.executable, "-u", str(monitor), *sys.argv[1:]]
    if "--help" in sys.argv or "-h" in sys.argv:
        return subprocess.call(command)

    compact = COMPACT_OUTPUT and sys.stdout.isatty() and os.environ.get("TERM") != "dumb"
    env = os.environ.copy()
    if compact:
        env["VOICE_MONITOR_TABLE"] = "1"
    else:
        env.pop("VOICE_MONITOR_TABLE", None)

    rows = {"ONNX": "Starting...", "Microphone": "Waiting...", "DHT11": "Waiting...",
            "Redis": "Waiting...", "Cloud enabled": "-", "Sampling interval": "-",
            "Sample": "-", "Transcript": "-", "Last action": "-"}
    visible = {"Sample": SHOW_SENSOR_SAMPLES, "Transcript": SHOW_TRANSCRIPTS,
               "Last action": SHOW_COMMAND_RESULTS}
    rows = {label: message for label, message in rows.items() if visible.get(label, True)}
    if compact:
        print("\033[?1049h", end="", flush=True)
        draw_table(rows)
    try:
        with subprocess.Popen(command, stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT if compact else None,
                              text=True, errors="replace", env=env) as process:
            try:
                for line in process.stdout:
                    message = re.sub(r"\x1b\[[0-?]*[ -/]*[@-~]", "", line.rstrip("\r\n"))
                    if compact and "MoonshineStreamingModel" in message and "GPU device discovery failed" in message:
                        continue
                    if not message or (not SHOW_MIC_OVERFLOW and message == "MicTranscriber: input overflow"):
                        continue
                    if compact:
                        label, separator, value = message.partition("\t")
                        if not visible.get(label, True):
                            continue
                        if label == "Redis" and value == "Cloud telemetry is off." and not SHOW_CLOUD_PAUSED:
                            continue
                        update_row(rows, label if separator else "Diagnostics",
                                   value if separator else message)
                    else:
                        print(message, flush=True)
            except KeyboardInterrupt:
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.terminate()
            result = process.wait()
    finally:
        if compact:
            print("\033[?1049l", end="", flush=True)
    if compact and result and "Diagnostics" in rows:
        print(rows["Diagnostics"], file=sys.stderr)
    return result


if __name__ == "__main__":
    sys.exit(main())
