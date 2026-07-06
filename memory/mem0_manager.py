import os
from dotenv import load_dotenv
from mem0 import MemoryClient

load_dotenv()


class Mem0Manager:
    def __init__(self):
        api_key = os.getenv("MEM0_API_KEY")
        if not api_key:
            raise ValueError("缺少 MEM0_API_KEY，请到 https://app.mem0.ai 免费注册获取，写入 .env 文件")
        self.client = MemoryClient(api_key=api_key)

    def add(self, content: str, user_id: str, metadata: dict = None):
        try:
            messages = [{"role": "user", "content": content}]
            return self.client.add(messages, user_id=user_id, metadata=metadata)
        except Exception as e:
            print(f"[Mem0] add 失败: {e}")
            return None

    def search(self, query: str, user_id: str, top_k: int = 5):
        try:
            results = self.client.search(query, filters={"user_id": user_id}, top_k=top_k)
            return results.get("results", [])
        except Exception as e:
            print(f"[Mem0] search 失败: {e}")
            return []

    def get_all(self, user_id: str):
        try:
            return self.client.get_all(filters={"user_id": user_id})
        except Exception as e:
            print(f"[Mem0] get_all 失败: {e}")
            return []

    def delete(self, memory_id: str):
        try:
            self.client.delete(memory_id)
            return True
        except Exception as e:
            print(f"[Mem0] delete 失败: {e}")
            return False
