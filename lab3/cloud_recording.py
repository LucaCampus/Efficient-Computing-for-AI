import os
import sounddevice as sd
from scipy.io.wavfile import write
import base64
import numpy as np
from scipy.io.wavfile import read
from scipy.signal import resample_poly
import requests
from statistics import median, stdev
from time import sleep, time

store_audio = False
API_URL = "https://e584b0e3-c476-4447-b234-29cccdd31031.sandbox-prod1-ef1.deepnoteproject.com/predict"

def stream_callback(indata, frames, callback_time, status):
    global store_audio

    sample_rate = 48000
    audio_mono = indata.reshape(-1)
    audio_float32 = audio_mono.astype(np.float32) / (2**31)
    audio_16k = resample_poly(audio_float32, up=16000, down=sample_rate)
    encoded = base64.b64encode(audio_16k.tobytes()).decode('ascii')
    sampling_rate = 16000

    start = time()

    try:
        response = requests.post(
            API_URL,
            json={'input': encoded, 'sampling_rate': sampling_rate},
        )
        response.raise_for_status()
        prediction = response.json()['output']
        print(f'Prediction: {prediction}')
        elapsed_ms = (time() - start) * 1000
        # print(elapsed_ms)
        # print(f'Round-trip time: {elapsed_ms:.1f} ms')
    except requests.exceptions.ConnectionError as e:
        print(f'Connection failed: {e}')
    except requests.exceptions.HTTPError as e:
        print(f'HTTP error occurred: {e}')
    except requests.exceptions.RequestException as e:
        print(f'An error occurred: {e}')



with sd.InputStream(
    device=1,  # replace with the USB microphone's device index
    channels=1,
    dtype='int32',
    samplerate=48000,
    blocksize=48000,
    callback=stream_callback,
):
    while True:
        key = input('Press Q to stop or P to pause/resume saving: ')
        if key in ('q', 'Q'):
            print('Stop recording.')
            break
        if key in ('p', 'P'):
            store_audio = not store_audio
            if store_audio:
                print("Stai registrando")
            else:
                print("Hai interrotto registrazione")