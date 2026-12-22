"""Console switches and launcher for voice_monitor.py."""

import os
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


def draw_table(rows):
    width = max(1, shutil.get_terminal_size().columns - 1)
    lines = ["VOICE MONITOR  |  Ctrl+C to stop", "-" * width]
    for label, message in rows.items():
        message = "".join(char for char in message if char.isprintable())
        lines.append(f"{label:<14} | {message}")
    print("\033[H\033[J" + "\r\n".join(line[:width] for line in lines), end="", flush=True)


def main():
    from dotenv import load_dotenv

    load_dotenv(Path.cwd() / ".env.local", override=True)
    monitor = Path(__file__).with_name("voice_monitor.py")
    command = [sys.executable, "-u", str(monitor), *sys.argv[1:]]
    compact = COMPACT_OUTPUT and sys.stdout.isatty() and os.environ.get("TERM") != "dumb"
    if SHOW_MIC_OVERFLOW and not compact:
        return subprocess.call(command)

    env = os.environ.copy()
    if compact:
        env["VOICE_MONITOR_TABLE"] = "1"
        print("\033[?1049h", end="", flush=True)
    rows = {}
    try:
        with subprocess.Popen(
            command, stdout=subprocess.PIPE, text=True, errors="replace", env=env,
            stderr=subprocess.STDOUT if compact else None,
        ) as process:
            try:
                for line in process.stdout:
                    message = line.rstrip("\r\n")
                    if not SHOW_MIC_OVERFLOW and message == "MicTranscriber: input overflow":
                        continue
                    if compact:
                        label, separator, value = message.partition("\t")
                        if message:
                            rows[label if separator else "Diagnostics"] = value if separator else message
                            draw_table(rows)
                    else:
                        print(line, end="", flush=True)
            except KeyboardInterrupt:
                # The terminal also interrupts the child so it can release the devices.
                pass
            result = process.wait()
    finally:
        if compact:
            print("\033[?1049l", end="", flush=True)
    if compact and result and "Diagnostics" in rows:
        print(rows["Diagnostics"], file=sys.stderr)
    return result


if __name__ == "__main__":
    sys.exit(main())
