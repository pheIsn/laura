from collections import deque
from datetime import datetime
import json, os

class Memory:
    def __init__(self, max_messages: int = 30):
        self.max_messages = max_messages
        self.channel_history: deque = deque(maxlen=max_messages)
        self.users: dict = {}
        self.save_path = "memory_data.json"
        self._load()

    def add_message(self, role: str, content: str, user_name: str = None):
        self.channel_history.append({
            "role": role,
            "content": content,
            "time": datetime.now().strftime("%H:%M"),
            "user": user_name
        })

    def remember_user(self, user_id: int, name: str, fact: str = None):
        if user_id not in self.users:
            self.users[user_id] = {"name": name, "facts": [], "messages_count": 0}
        self.users[user_id]["messages_count"] = self.users[user_id].get("messages_count", 0) + 1
        if fact and fact not in self.users[user_id]["facts"]:
            self.users[user_id]["facts"].append(fact)
            self._save()

    def get_user_info(self, user_id: int) -> str:
        if user_id not in self.users:
            return ""
        u = self.users[user_id]
        facts = u.get("facts", [])
        count = u.get("messages_count", 0)
        base = f"Пользователь {u['name']} (сообщений: {count})"
        if facts:
            base += f". Известно: {'; '.join(facts[-5:])}"
        return base

    def get_history_for_ai(self) -> list:
        messages = []
        for e in self.channel_history:
            prefix = f"[{e['user']}]: " if e.get("user") and e["role"] == "user" else ""
            messages.append({"role": e["role"], "content": prefix + e["content"]})
        return messages

    def get_stats(self) -> dict:
        return {
            "total_users": len(self.users),
            "history_size": len(self.channel_history),
            "users": {v["name"]: v.get("messages_count", 0) for v in self.users.values()}
        }

    def clear(self):
        self.channel_history.clear()

    def _save(self):
        try:
            with open(self.save_path, "w", encoding="utf-8") as f:
                json.dump(self.users, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    def _load(self):
        if os.path.exists(self.save_path):
            try:
                with open(self.save_path, "r", encoding="utf-8") as f:
                    self.users = {int(k): v for k, v in json.load(f).items()}
            except Exception:
                self.users = {}
