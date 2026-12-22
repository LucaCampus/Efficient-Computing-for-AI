"""List audio devices or record three seconds from a selected microphone."""

import argparse
import wave
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("device", type=int, nargs="?", help="Input device index")
    parser.add_argument("--output", type=Path, default=Path("microphone_test.wav"))
    args = parser.parse_args()

    import sounddevice as sd

    if args.device is None:
        print(sd.query_devices())
        return

    device = sd.query_devices(args.device, "input")
    rate = int(device["default_samplerate"])
    print(f"Speak into {device['name']} for three seconds.", flush=True)
    recording = sd.rec(
        3 * rate, samplerate=rate, channels=1, dtype="int16",
        device=args.device, blocking=True,
    )
    with args.output.open("xb") as file, wave.open(file, "wb") as wav:
        wav.setparams((1, 2, rate, 0, "NONE", "not compressed"))
        wav.writeframes(recording.tobytes())
    print(f"Recording saved to {args.output}")


if __name__ == "__main__":
    main()
