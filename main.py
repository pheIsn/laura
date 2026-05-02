import asyncio
import sys
import os
from bot import AIBot, setup_commands
from config import DISCORD_TOKEN, BOT_NAME


def main():
    print(f"""
╔══════════════════════════════════════════╗
║   🌸  {BOT_NAME} — Discord AI Voice Bot      ║
║   Whisper STT  |  edge-tts TTS           ║
║   Gemini AI    |  Smart Memory           ║
║   Deploy: Railway                        ║
╚══════════════════════════════════════════╝
""")
    bot = AIBot()
    setup_commands(bot)
    try:
        bot.run(DISCORD_TOKEN, log_handler=None)
    except KeyboardInterrupt:
        print("\n[BOOT] Выключение.")
    except Exception as e:
        print(f"[BOOT ERROR] {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
