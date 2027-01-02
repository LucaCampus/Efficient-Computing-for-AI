# HW2 Group 8 - Voice Monitor

## Setup on Raspberry Pi 4

Connect the DHT11 (data on GPIO4) and a microphone. From the repository root, activate the existing Python environment:

```bash
cd /home/Efficient-Computing-for-AI
source hw3/.venv/bin/activate
```

If needed, install the runtime dependencies:

```bash
sudo apt install libportaudio2 portaudio19-dev
python -m pip install numpy onnxruntime tokenizers moonshine-voice redis python-dotenv adafruit-circuitpython-dht adafruit-blinka
```

The `hw2/results/` directory must contain `gatekeeper_opt.onnx`, `intent_classifier_opt.onnx`, `tokenizer.json` and `labels.json`, generated or exported by the HW2 workflow. Set the Redis Cloud credentials in `.env.local` at the repository root:

```dotenv
REDIS_HOST=your-redis-host
REDIS_PORT=your-redis-port
REDIS_USERNAME=default
REDIS_PASSWORD=your-redis-password
```

## Run the monitor

From the repository root, launch the standalone script required by the assignment:

```bash
python hw2/delivery/voice_monitor.py
```

This prints every valid sensor sample in the required timestamped format, along with transcripts, actions and device diagnostics.

For the optional live terminal table, launch the same monitor through:

```bash
python hw2/delivery/monitor_output.py
```

The table updates sensor readings, Redis status, the current cloud-enabled flag and sampling interval, transcripts and the latest action in place. Press `Ctrl+C` to stop. If the output is redirected or the terminal is non-interactive, the launcher prints regular logs.

Both commands accept the same arguments:

| Argument | Default | Description |
| --- | --- | --- |
| `--threshold` | `0.5` | Gatekeeper confidence threshold |
| `--interval` | `2.0` | Initial sampling interval in seconds (clamped to 1-5) |
| `--model-dir` | `hw2/results` | Directory containing the four model assets |

Optional dashboard switches are at the top of `monitor_output.py`, including `COMPACT_OUTPUT`, `SHOW_SENSOR_SAMPLES`, `SHOW_TRANSCRIPTS`, `SHOW_COMMAND_RESULTS`, `SHOW_CLOUD_PAUSED` and `SHOW_MIC_OVERFLOW`.

Try saying "enable cloud", "disable cloud", "increase the sampling interval" or "decrease the sampling interval".
