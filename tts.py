import edge_tts
import asyncio
import tempfile
import os

# Женский русский голос Microsoft
RU_FEMALE_VOICE = "ru-RU-SvetlanaNeural"

class TTSEngine:
    def __init__(self):
        print(f"[TTS] edge-tts | Голос: {RU_FEMALE_VOICE}")

    async def synthesize(self, text: str) -> str | None:
        """Синтезировать текст → вернуть путь к MP3 файлу."""
        try:
            tmp = tempfile.NamedTemporaryFile(suffix=".mp3", delete=False)
            path = tmp.name
            tmp.close()

            communicate = edge_tts.Communicate(text=text, voice=RU_FEMALE_VOICE)
            await communicate.save(path)
            return path
        except Exception as e:
            print(f"[TTS ERROR] {e}")
            return None

    def synthesize_to_file(self, text: str) -> str | None:
        """Синхронная обёртка для run_in_executor."""
        try:
            loop = asyncio.new_event_loop()
            result = loop.run_until_complete(self.synthesize(text))
            loop.close()
            return result
        except Exception as e:
            print(f"[TTS ERROR] {e}")
            return None

    def list_voices(self):
        print(f"[TTS] Текущий голос: {RU_FEMALE_VOICE}")
        print("[TTS] Другие русские голоса:")
        print("  ru-RU-SvetlanaNeural  (женский, используется)")
        print("  ru-RU-DariyaNeural    (женский, мягкий)")
        print("  ru-RU-DmitryNeural    (мужской)")
