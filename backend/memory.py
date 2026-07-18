from collections import defaultdict, deque
from .config import settings


class MemoryStore:
    def __init__(self, max_turns: int = None):
        self.max_turns = max_turns or settings.MAX_HISTORY_TURNS
        self.sessions = defaultdict(lambda: deque(maxlen=self.max_turns))

    def add_turn(self, session_id: str, role: str, content: str):
        self.sessions[session_id].append({"role": role, "content": content})

    def get_history(self, session_id: str):
        return list(self.sessions[session_id])

    def clear(self, session_id: str):
        self.sessions.pop(session_id, None)


memory_store = MemoryStore()
