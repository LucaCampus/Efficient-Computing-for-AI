# HW2 Group 8 · Voice Monitor

## Configure the terminal output

Edit the switches near the top of [`monitor_output.py`](monitor_output.py) and restart the launcher.

| Switch | Default | What it controls |
| --- | --- | --- |
| `COMPACT_OUTPUT` | `True` | Updates the table in place in an interactive terminal. Use `False` for line-by-line logs. |
| `SHOW_SENSOR_SAMPLES` | `True` | Temperature and humidity readings. |
| `SHOW_TRANSCRIPTS` | `True` | Recognized speech and its predicted intent. |
| `SHOW_COMMAND_RESULTS` | `True` | Command feedback, including changes to the sampling interval. |
| `SHOW_CLOUD_PAUSED` | `True` | Reminders that Redis uploads are paused. |
| `SHOW_MIC_OVERFLOW` | `False` | Warnings when the microphone stream drops audio samples. Enable this when diagnosing audio. |

These switches control what appears in the terminal. Voice commands still control sampling and cloud uploads.


## Run the monitor

```bash
python3 monitor_output.py --threshold 0.5 --interval 2
```

`--threshold` sets the gatekeeper's confidence threshold. `--interval` sets the initial delay between sensor readings in seconds. 
