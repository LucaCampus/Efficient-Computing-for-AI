# Efficient Computing for AI

Group 8 repository for the [ECAI27 course](https://valentinopeluso.github.io/ECAI27/). The labs cover C kernels on Raspberry Pi 4, sensor data collection, speech recognition, and ONNX inference. HW1 compares sparse GEMM implementations. HW2 uses two quantized models to control a temperature and humidity monitor with voice commands.

## Labs

| Directory | Contents |
| --- | --- |
| [Lab 1](lab1/) | C kernels for vector addition, reduction, GEMV, and GEMM. Includes scalar and NEON implementations, tiled GEMM, and batched GEMM with and without OpenMP. |
| [Lab 2](lab2/) | Reads a DHT11 on GPIO 4 and uploads temperature and humidity to Redis Cloud as time series. The main script is [temp_humidity_check.py](lab2/temp_humidity_check.py). |
| [Lab 3](lab3/) | Microphone capture, WAV recording, local transcription with Moonshine, and audio upload to a remote endpoint. Separate scripts exercise local and cloud modes. |
| [Lab 4](lab4/) | Intent classification with the exported ONNX model. [predict_intent.py](lab4/predict_intent.py) takes text input. [predict_audio_intent.py](lab4/predict_audio_intent.py) adds microphone capture and local and cloud audio modes. |
| [Lab 5](lab5/) | ONNX Runtime profiling. [results/](lab5/results/) contains the FP32 model and dynamic INT8, static INT8 QDQ, and weight-only INT4 variants. The profiler reports latency, per-node timings, and arena memory usage when available in the trace. |

Run these examples from the repository root on the Pi. The C targets use an AArch64 GCC toolchain.

```bash
make -B -C lab1 test OPT=-O3
make -B -C lab1 batched_gemm_bench batched_gemm_bench_omp OPT=-O3
python3 lab4/predict_intent.py "Disable cloud uploads" --model-dir lab4/results
python3 lab5/profile_onnx_runtime.py "Disable cloud uploads" \
  --model-dir lab5/results --onnx-path lab5/results/w_int4.onnx --repeat 10
```

## HW1 · Sparse GEMM

The benchmark compares a dense reference with scalar, NEON, tiled, OpenMP, and tiled OpenMP plus NEON sparse implementations. See the [raw benchmark results](hw1/results_raw.csv), [PDF report](HW1_Group8/HW1_Group8.pdf), and [HW1 ZIP archive](HW1_Group8.zip).

```bash
make -B -C hw1 test OPT=-O3
make -B -C hw1 sparse_gemm OPT=-O3
./hw1/src/sparse_gemm/benchmark --output /tmp/hw1-results.csv
```

## HW2 · Cascaded Intent Classification

| File | Contents |
| --- | --- |
| [HW2-Gatekeeper-Training.ipynb](hw2/delivery/HW2-Gatekeeper-Training.ipynb) | Gatekeeper implementation using a 1D CNN with frozen TinyBERT embeddings. The FP32 and quantized models are in [models/gatekeeper/](hw2/models/gatekeeper/). |
| [HW2-Intent-Quantization.ipynb](hw2/HW2-Intent-Quantization.ipynb) | Searches per-operator quantization configurations and exports the optimized classifier. |
| [HW2-Intent-Comparison.ipynb](hw2/HW2-Intent-Comparison.ipynb) | Compares classifier variants using measurements collected on the Pi. |
| [HW2-E2E.ipynb](hw2/HW2-E2E.ipynb) | Evaluates the cascade at eight thresholds and compares it with an always-on classifier. |
| [HW2_Group8.tex](hw2/HW2_Group8.tex) | LaTeX report covering training, quantization, and cascade evaluation. |

The selected threshold is **0.50**. On the test dataset, the cascade achieved **90.5% accuracy**, **88% recall on supported commands**, and a **3% false action rate on out-of-domain utterances**. Estimated ONNX classification latency was **19.07 ms** for the cascade and **39.89 ms** for the always-on classifier. These figures cover text classification. See the [threshold sweep](hw2/results/threshold_sweep.csv) and [Pareto plot](hw2/figures/pareto_curve.pdf).

To repeat profiling on the Pi, use [profile_onnx_runtime.py](hw2/profile_onnx_runtime.py) for a single model or [profile_intent_grid.py](hw2/profile_intent_grid.py) for a grid exported by the quantization notebook. The grid measurements are in [models/intent_classifier/testing/](hw2/models/intent_classifier/testing/). [hw2-deepnote.zip](hw2-deepnote.zip) contains the Deepnote quantization workspace files.

### Run the voice monitor on Raspberry Pi

Use a USB microphone, a DHT11 with its data line connected to **GPIO 4**, and a Redis Cloud database that supports TimeSeries. The Linux account running the monitor needs access to the microphone and GPIO. The group used the `ecai` account on its Pi.

Install the dependencies in the Python environment you plan to use. If Raspberry Pi OS reports `externally-managed-environment`, install the packages with `pip` inside a virtual environment. The monitor uses the `tokenizers` 0.x API, so the command pins the version used during testing.

```bash
python3 -m pip install -r requirements.txt
python3 -m pip install numpy onnxruntime 'tokenizers==0.22.1' moonshine-voice \
  sounddevice adafruit-circuitpython-dht 'gpiod>=2.2.2,<3'
```

Copy [`.env.local.example`](.env.local.example) to `hw2/.env.local` and enter the database host, port, username, and password. Run the launcher and Redis check from `hw2` so they load that file. If you run `voice_monitor.py` directly, export the Redis settings in your shell or put `.env.local` in the repository root. Lab 2 also reads the root file. Keep credentials out of Git.

```bash
cd hw2
python3 check_microphone.py                   # List audio inputs
python3 check_microphone.py 1                 # Replace 1 with the USB input index
python3 check_dht11.py
python3 check_redis_cloud.py
python3 monitor_output.py --threshold 0.5 --interval 2
```

The microphone check saves three seconds of audio to `microphone_test.wav`. The Redis check sends a `PING`. In the monitor, **Both sensor series accepted the sample** confirms a write to both series. Moonshine may download the speech model on its first run. With the default paths, the monitor loads `results/intent_classifier_opt.onnx` and looks for `results/gatekeeper_opt.onnx`. If the gatekeeper file is missing, it uses `models/gatekeeper/gatekeeper_int4.onnx`.

| Example voice command | Effect |
| --- | --- |
| “Stop saving the measurements to my cloud account.” | Pauses uploads and continues local readings. |
| “Resume cloud uploads from the monitor.” | Resumes uploads. |
| “Make the indoor sensor sample at a slower pace, please.” | Increases the sampling interval by one second, up to 5 seconds. |
| “Make the humidity sensor sample at a faster pace, please.” | Decreases the sampling interval by one second, down to 1 second. |

Set the output switches in [monitor_output.py](hw2/monitor_output.py) to `True` or `False`. `COMPACT_OUTPUT` enables the table that updates in place. Set it to `False` for line-by-line logs. Enable `SHOW_MIC_OVERFLOW` to see warnings about dropped audio samples while troubleshooting.

### View samples in Redis Insight

In **Workbench**, replace the example MAC address with the Pi's address and run the queries below. Select the Time Series visualization if it is available. During a live test, rerun `TS.GET` on either key to see the latest sample.

```redis
TS.RANGE aa:bb:cc:dd:ee:ff:temperature - +
TS.RANGE aa:bb:cc:dd:ee:ff:humidity - +
```
