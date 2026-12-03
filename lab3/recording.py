import os
import sounddevice as sd
from time import time
from scipy.io.wavfile import write


store_audio = False

def stream_callback(indata, frames, callback_time, status):
    global store_audio

    if status:
        # a=0
        print(f'Audio status: {status}')

    if store_audio:
        timestamp = time()
        filename = f'{timestamp}.wav'
        write(filename, 48000, indata)
        filesize_in_kb = os.path.getsize(filename) / 1024
        # print(f'Size: {filesize_in_kb:.2f} KB')

    print(indata)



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