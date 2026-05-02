import aiohttp
from brain.memory import Memory
from config import GEMINI_API_KEY, BOT_PERSONALITY, MAX_MEMORY_MESSAGES


class AIBrain:
    def __init__(self):
        self.memory = Memory(max_messages=MAX_MEMORY_MESSAGES)
        self.api_url = (
            "https://generativelanguage.googleapis.com/v1beta/models/"
            f"gemini-1.5-flash:generateContent?key={GEMINI_API_KEY}"
        )

    async def think(self, user_text: str, user_name: str, user_id: int) -> str:
        self.memory.remember_user(user_id, user_name)
        user_info = self.memory.get_user_info(user_id)
        self.memory.add_message("user", user_text, user_name)

        system_text = BOT_PERSONALITY
        if user_info:
            system_text += f"\n\nКонтекст: {user_info}"

        history = self.memory.get_history_for_ai()
        contents = []
        for msg in history:
            role = "model" if msg["role"] == "assistant" else "user"
            contents.append({"role": role, "parts": [{"text": msg["content"]}]})

        # Gemini требует user первым и не допускает два подряд одинаковых role
        contents = self._fix_contents(contents, user_text)

        payload = {
            "system_instruction": {"parts": [{"text": system_text}]},
            "contents": contents,
            "generationConfig": {"maxOutputTokens": 200, "temperature": 0.95}
        }

        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    self.api_url,
                    headers={"Content-Type": "application/json"},
                    json=payload
                ) as resp:
                    if resp.status != 200:
                        err = await resp.text()
                        print(f"[AI ERROR] {resp.status}: {err}")
                        return "Чёт я завислa, попробуй ещё раз."
                    data = await resp.json()

            reply = (
                data.get("candidates", [{}])[0]
                    .get("content", {})
                    .get("parts", [{}])[0]
                    .get("text", "")
                    .strip()
            )
            if not reply:
                return "Хм, не знаю что сказать."

            self.memory.add_message("assistant", reply)
            self._extract_facts(user_text, user_id, user_name)
            return reply

        except Exception as e:
            print(f"[AI EXCEPTION] {e}")
            return "Что-то сломалось, попробуй позже."

    def _fix_contents(self, contents: list, fallback: str) -> list:
        """Убрать дубли ролей подряд, гарантировать user первым."""
        if not contents:
            return [{"role": "user", "parts": [{"text": fallback}]}]
        while contents and contents[0]["role"] != "user":
            contents.pop(0)
        # Убрать дубли подряд (Gemini не любит user-user или model-model)
        fixed = [contents[0]]
        for item in contents[1:]:
            if item["role"] != fixed[-1]["role"]:
                fixed.append(item)
        return fixed if fixed else [{"role": "user", "parts": [{"text": fallback}]}]

    def _extract_facts(self, text: str, user_id: int, user_name: str):
        text_lower = text.lower()
        triggers = [
            ("меня зовут ", "имя: "),
            ("я работаю ", "работа: "),
            ("я люблю ", "любит: "),
            ("мне нравится ", "нравится: "),
            ("я живу в ", "живёт в: "),
            ("я из ", "откуда: "),
        ]
        for trigger, label in triggers:
            if trigger in text_lower:
                idx = text_lower.index(trigger) + len(trigger)
                fact = text[idx:idx+40].split(".")[0].split(",")[0].strip()
                if fact:
                    self.memory.remember_user(user_id, user_name, f"{label}{fact}")
                break

    def clear_memory(self):
        self.memory.clear()

    def get_stats(self) -> dict:
        return self.memory.get_stats()
