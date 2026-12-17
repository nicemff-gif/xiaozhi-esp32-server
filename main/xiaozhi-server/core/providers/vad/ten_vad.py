import time

import numpy as np
from ten_vad import TenVad

from core.providers.vad.base import VADProviderBase


class VADProvider(VADProviderBase):
    HOP_SIZE = 256
    HOP_BYTES = HOP_SIZE * 2
    MIN_VOICE_FRAMES = 3

    def __init__(self, config):
        self.threshold = float(config.get("threshold", 0.5))
        self.min_silence_ms = int(config.get("min_silence_duration_ms", 700))

    def release_conn_resources(self, conn):
        if hasattr(conn, "_ten_vad"):
            del conn._ten_vad

    def is_vad(self, conn, pcm_frame):
        if conn.client_listen_mode == "manual":
            return True

        if not hasattr(conn, "_ten_vad"):
            conn._ten_vad = TenVad(self.HOP_SIZE, self.threshold)

        buffer = conn.client_audio_buffer
        buffer.extend(pcm_frame)
        window = conn.client_voice_window
        have_voice = window.count(True) >= self.MIN_VOICE_FRAMES

        while len(buffer) >= self.HOP_BYTES:
            chunk = bytes(buffer[:self.HOP_BYTES])
            del buffer[:self.HOP_BYTES]

            samples = np.frombuffer(chunk, dtype=np.int16)
            _, speech_flag = conn._ten_vad.process(samples)

            window.append(bool(speech_flag))
            have_voice = window.count(True) >= self.MIN_VOICE_FRAMES
            now_ms = time.time() * 1000

            if have_voice:
                conn.client_have_voice = True
                conn.vad_last_voice_time = now_ms
            elif conn.client_have_voice:
                silence_ms = now_ms - conn.vad_last_voice_time
                if silence_ms >= self.min_silence_ms:
                    conn.client_voice_stop = True

        return have_voice