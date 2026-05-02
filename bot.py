import discord
from discord.ext import commands
import asyncio
import os
from brain.ai import AIBrain
from brain.tts import TTSEngine
from brain.stt import STTEngine
from config import PREFIX, BOT_NAME, SILENCE_TIMEOUT, MIN_AUDIO_BYTES, MAX_AUDIO_BYTES


# ================== AUDIO SINK ==================
class VoiceSink(discord.AudioSink):
    def __init__(self):
        self.buffers: dict[int, bytearray] = {}
        self.last_heard: dict[int, float] = {}

    def write(self, user, data: discord.AudioFrame):
        if user is None:
            return
        uid = user.id
        if uid not in self.buffers:
            self.buffers[uid] = bytearray()
        if len(self.buffers[uid]) < MAX_AUDIO_BYTES:
            self.buffers[uid].extend(data.data)
        self.last_heard[uid] = asyncio.get_event_loop().time()

    def cleanup(self):
        self.buffers.clear()
        self.last_heard.clear()

    def pop_user_audio(self, uid: int) -> bytes:
        audio = bytes(self.buffers.pop(uid, b""))
        self.last_heard.pop(uid, None)
        return audio


# ================== БОТ ==================
class AIBot(commands.Bot):

    def __init__(self):
        intents = discord.Intents.all()
        super().__init__(
            command_prefix=PREFIX,
            intents=intents,
            help_command=None,
            case_insensitive=True
        )
        print("[BOOT] Загрузка AI модулей...")
        self.brain = AIBrain()
        self.tts = TTSEngine()
        self.stt = STTEngine()
        self.voice_client: discord.VoiceClient = None
        self.sink: VoiceSink = None
        self.listening = False
        self._silence_task: asyncio.Task = None
        self._speaking_lock = asyncio.Lock()

    # ── СОБЫТИЯ ──────────────────────────────────────────────
    async def on_ready(self):
        print(f"\n{'='*45}")
        print(f"  ✅  {BOT_NAME} запущена как {self.user}")
        print(f"  📡  Серверов: {len(self.guilds)}")
        print(f"{'='*45}\n")
        await self.change_presence(
            activity=discord.Activity(
                type=discord.ActivityType.listening,
                name="голосовой чат"
            )
        )

    async def on_command_error(self, ctx, error):
        if isinstance(error, commands.CommandNotFound):
            return
        if isinstance(error, commands.MissingRequiredArgument):
            await ctx.send("❌ Не хватает аргументов. `!help`", delete_after=5)
            return
        print(f"[CMD ERROR] {error}")

    # ── ГОЛОС ─────────────────────────────────────────────────
    async def join_voice(self, channel: discord.VoiceChannel):
        if self.voice_client and self.voice_client.is_connected():
            await self.voice_client.disconnect()
        self.voice_client = await channel.connect()
        print(f"[VOICE] Подключился → {channel.name}")
        await self._start_listening()

    async def leave_voice(self):
        self.listening = False
        if self._silence_task:
            self._silence_task.cancel()
            self._silence_task = None
        if self.sink:
            self.sink.cleanup()
            self.sink = None
        if self.voice_client and self.voice_client.is_connected():
            self.voice_client.stop_listening()
            await self.voice_client.disconnect()
            self.voice_client = None
        print("[VOICE] Отключился.")

    async def _start_listening(self):
        self.sink = VoiceSink()
        self.voice_client.listen(self.sink)
        self.listening = True
        self._silence_task = asyncio.create_task(self._silence_watcher())
        print("[VOICE] Слушаю участников...")

    async def _silence_watcher(self):
        while self.listening:
            await asyncio.sleep(0.25)
            if not self.sink:
                continue
            now = asyncio.get_event_loop().time()
            ready = [
                uid for uid, t in list(self.sink.last_heard.items())
                if now - t >= SILENCE_TIMEOUT and uid in self.sink.buffers
            ]
            for uid in ready:
                audio = self.sink.pop_user_audio(uid)
                if len(audio) >= MIN_AUDIO_BYTES:
                    user = self.get_user(uid)
                    if user and not user.bot:
                        asyncio.create_task(self._process_speech(user, audio))

    async def _process_speech(self, user: discord.User, pcm: bytes):
        print(f"[STT] Обрабатываю {user.name} ({len(pcm)//2000}кб)...")
        loop = asyncio.get_event_loop()
        text = await loop.run_in_executor(None, self.stt.transcribe_pcm, pcm)
        if not text or len(text.strip()) < 3:
            return
        print(f"[STT] {user.name}: {text}")
        reply = await self.brain.think(text, user.name, user.id)
        print(f"[AI ] {BOT_NAME}: {reply}")
        await self.speak(reply)

    async def speak(self, text: str):
        if not self.voice_client or not self.voice_client.is_connected():
            return
        async with self._speaking_lock:
            while self.voice_client.is_playing():
                await asyncio.sleep(0.1)

            # edge-tts — async синтез
            wav_path = await self.tts.synthesize(text)
            if not wav_path or not os.path.exists(wav_path):
                print("[TTS] Файл не создан.")
                return

            def after_play(err):
                if err:
                    print(f"[TTS PLAY ERROR] {err}")
                try:
                    os.remove(wav_path)
                except Exception:
                    pass

            source = discord.FFmpegPCMAudio(wav_path)
            self.voice_client.play(source, after=after_play)
            print(f"[TTS] Говорю: {text[:60]}...")


# ================== КОМАНДЫ ==================
def setup_commands(bot: AIBot):

    @bot.command(name="join", aliases=["j"])
    async def join(ctx, channel_id: int = None):
        if channel_id:
            ch = ctx.guild.get_channel(channel_id)
        elif ctx.author.voice:
            ch = ctx.author.voice.channel
        else:
            await ctx.send("❌ Зайди в голосовой канал или укажи его ID.", delete_after=5)
            return
        if not isinstance(ch, discord.VoiceChannel):
            await ctx.send("❌ Это не голосовой канал.", delete_after=5)
            return
        await bot.join_voice(ch)
        embed = discord.Embed(
            description=f"🎙️ **{BOT_NAME}** вошла в **{ch.name}**\nТеперь говори — я слушаю!",
            color=0x2ecc71
        )
        await ctx.send(embed=embed, delete_after=10)

    @bot.command(name="leave", aliases=["l", "stop"])
    async def leave(ctx):
        await bot.leave_voice()
        await ctx.send(f"👋 {BOT_NAME} вышла.", delete_after=5)

    @bot.command(name="say", aliases=["s"])
    async def say(ctx, *, text: str):
        await ctx.message.delete()
        if not bot.voice_client or not bot.voice_client.is_connected():
            await ctx.send("❌ Сначала `!join`", delete_after=5)
            return
        await bot.speak(text)

    @bot.command(name="ask", aliases=["a"])
    async def ask(ctx, *, text: str):
        async with ctx.typing():
            reply = await bot.brain.think(text, ctx.author.name, ctx.author.id)
        await ctx.reply(f"**{BOT_NAME}:** {reply}")
        if bot.voice_client and bot.voice_client.is_connected():
            await bot.speak(reply)

    @bot.command(name="stats")
    async def stats(ctx):
        data = bot.brain.get_stats()
        users_str = "\n".join(
            [f"• {name}: {cnt} сообщ." for name, cnt in data["users"].items()]
        ) or "Пока никого"
        embed = discord.Embed(title=f"📊 Статистика {BOT_NAME}", color=0x3498db)
        embed.add_field(name="Пользователей", value=str(data["total_users"]), inline=True)
        embed.add_field(name="Сообщений в памяти", value=str(data["history_size"]), inline=True)
        embed.add_field(name="Активность", value=users_str, inline=False)
        await ctx.send(embed=embed)

    @bot.command(name="forget", aliases=["cm", "clear_memory"])
    async def forget(ctx):
        bot.brain.clear_memory()
        await ctx.send("🧹 Память очищена.", delete_after=5)

    @bot.command(name="voices")
    async def voices(ctx):
        await ctx.send("🔊 Список голосов выведен в консоль.", delete_after=5)
        bot.tts.list_voices()

    @bot.command(name="help", aliases=["h", "menu"])
    async def help_cmd(ctx):
        embed = discord.Embed(
            title=f"🌸 {BOT_NAME} — Голосовой AI Бот",
            description="Живой собеседник в голосовом канале Discord",
            color=0x9b59b6
        )
        embed.add_field(
            name="🎤 Голос",
            value="`!join` — войти в твой канал\n`!join <ID>` — по ID\n`!leave` — выйти",
            inline=False
        )
        embed.add_field(
            name="💬 Общение",
            value="`!say <текст>` — произнести голосом\n`!ask <вопрос>` — задать вопрос текстом",
            inline=False
        )
        embed.add_field(
            name="🧠 Память",
            value="`!stats` — статистика\n`!forget` — очистить память",
            inline=False
        )
        embed.set_footer(text=f"{BOT_NAME} слышит, помнит и отвечает ♥")
        await ctx.send(embed=embed)
