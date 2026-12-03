import time
from moonshine_voice import MicTranscriber, ModelArch


def show_partial(text):
      a=0
#     print(f'\r{text}', end='', flush=True)


def show_line(line):
    print(f'\r{line.text}')
    # print(f'Finalization latency: {line.last_transcription_latency_ms} ms')


mic = (
    MicTranscriber()
    .language('en')
    .model_arch(ModelArch.TINY_STREAMING)
    .on_text(show_partial)
    .on_line(show_line)
)

mic.load()
with mic:
    mic.start()
    try:
        while True:
            time.sleep(0.5)
    except KeyboardInterrupt:
        mic.stop()