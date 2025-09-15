import json
import os
from typing import List, Dict


class JsonMemoryStore:
	def __init__(self, base_path: str = ".memory") -> None:
		self.base_path = base_path
		os.makedirs(self.base_path, exist_ok=True)

	def _path(self, session: str) -> str:
		return os.path.join(self.base_path, f"{session}.json")

	def load(self, session: str) -> List[Dict]:
		path = self._path(session)
		if not os.path.exists(path):
			return []
		try:
			with open(path, "r", encoding="utf-8") as f:
				return json.load(f)
		except Exception:
			return []

	def append(self, session: str, role: str, content: str) -> None:
		history = self.load(session)
		history.append({"role": role, "content": content})
		with open(self._path(session), "w", encoding="utf-8") as f:
			json.dump(history, f, ensure_ascii=False, indent=2)
