import whisper
import numpy as np
import tempfile
import os
import wave
from config import WHISPER_MODEL, WHISPER_LANGUAGE


class STTEngine:
    def __init__(self):
        print(f"[STT] Загрузка Whisper '{WHISPER_MODEL}'...")
        self.model = whisper.load_model(WHISPER_MODEL)
        print("[STT] Готово.")

    def transcribe_file(self, file_path: str) -> str:
        try:
            result = self.model.transcribe(
                file_path,
                language=WHISPER_LANGUAGE,
                fp16=False,
                condition_on_previous_text=False
            )
            return result["text"].strip()
        except Exception as e:
            print(f"[STT ERROR] {e}")
            return ""

    def transcribe_pcm(self, pcm_data: bytes, src_rate: int = 48000) -> str:
        """Принять сырой PCM (48k stereo 16bit) → текст."""
        try:
            audio = np.frombuffer(pcm_data, dtype=np.int16).astype(np.float32) / 32768.0
            # Stereo → mono
            if len(audio) % 2 == 0:
                audio = audio[::2]
            # Ресемплинг 48000 → 16000
            target = 16000
            new_len = int(len(audio) * target / src_rate)
            if new_len < 200:
                return ""
            indices = np.round(np.linspace(0, len(audio) - 1, new_len)).astype(int)
            audio_16k = audio[indices]

            tmp = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
            path = tmp.name
            tmp.close()
            with wave.open(path, "wb") as wf:
                wf.setnchannels(1)
                wf.setsampwidth(2)
                wf.setframerate(target)
                wf.writeframes((audio_16k * 32767).astype(np.int16).tobytes())

            text = self.transcribe_file(path)
            os.remove(path)
            return text
        except Exception as e:
            print(f"[STT ERROR] {e}")
            return ""
