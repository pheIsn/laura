# 🌸 Арина — Discord AI Voice Bot

Голосовой AI бот для Discord. Слышит людей, думает, отвечает голосом.

## 📁 Структура
```
discord-ai-bot/
├── main.py              ← Запуск
├── bot.py               ← Команды и голосовая логика
├── config.py            ← Настройки (токены через env)
├── brain/
│   ├── ai.py            ← Мозг (Gemini API)
│   ├── memory.py        ← Память диалогов
│   ├── stt.py           ← Распознавание речи (Whisper)
│   └── tts.py           ← Голос (edge-tts, женский русский)
├── Procfile             ← Railway
├── railway.toml         ← Railway конфиг
├── nixpacks.toml        ← FFmpeg на Railway
└── requirements.txt
```

---

## 🚀 Деплой на Railway

### 1. Загрузи проект на GitHub

### 2. Зайди на railway.app
- New Project → Deploy from GitHub → выбери репозиторий

### 3. Добавь переменные окружения
В Railway → Variables добавь:
```
DISCORD_TOKEN = твой_токен
GEMINI_API_KEY = твой_ключ
WHISPER_MODEL = small
```

### 4. Deploy!
Railway сам установит FFmpeg и все зависимости.

---

## ⚙️ Локальный запуск

### Установка
```bash
pip install -r requirements.txt
```

### Заполни config.py
```python
DISCORD_TOKEN = "твой_токен"
GEMINI_API_KEY = "твой_ключ"
```

### Запуск
```bash
python main.py
```

---

## 🔑 Где взять ключи

**Discord Token:**
1. discord.com/developers/applications
2. New Application → Bot → Reset Token
3. Включи все Privileged Gateway Intents

**Gemini API Key (бесплатно):**
1. aistudio.google.com
2. Get API Key → Create API Key
3. 1500 запросов/день бесплатно

---

## 💬 Команды

| Команда | Действие |
|---------|----------|
| `!join` | Войти в твой голосовой канал |
| `!join <ID>` | Войти по ID канала |
| `!leave` | Выйти |
| `!say <текст>` | Произнести голосом |
| `!ask <вопрос>` | Задать вопрос текстом |
| `!stats` | Статистика памяти |
| `!forget` | Очистить память |
| `!help` | Помощь |

---

## 🔧 Голоса edge-tts

| Голос | Описание |
|-------|----------|
| `ru-RU-SvetlanaNeural` | Женский, чёткий (по умолчанию) |
| `ru-RU-DariyaNeural` | Женский, мягкий |
| `ru-RU-DmitryNeural` | Мужской |

Изменить в `brain/tts.py` → `RU_FEMALE_VOICE`
