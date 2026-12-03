import sounddevice as sd

print(sd.query_devices())

for rate in [8000, 16000, 22050, 32000, 44100, 48000]:
    try:
        sd.check_input_settings(
            device=1,
            channels=1,
            samplerate=rate
        )
        print(f"{rate} Hz: OK")

    except Exception:
        print(f"{rate} Hz: NOT SUPPORTED")