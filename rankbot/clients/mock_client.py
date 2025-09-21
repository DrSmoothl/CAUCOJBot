from __future__ import annotations

import time
from typing import Iterable, List

from .base import ChatClient, Message


class MockClient(ChatClient):
    """简单的内存消息队列模拟聊天客户端。"""

    def __init__(self, watch_groups: List[str] | None = None, watch_friends: List[str] | None = None):
        self.watch_groups = set([w.strip() for w in (watch_groups or []) if w.strip()])
        self.watch_friends = set([w.strip() for w in (watch_friends or []) if w.strip()])
        self._queue: list[Message] = []

    def seed(self, msg: Message) -> None:
        name = (msg.chat_name or msg.sender)
        if msg.chat_is_group:
            if self.watch_groups and name not in self.watch_groups:
                return
        else:
            if self.watch_friends and name not in self.watch_friends:
                return
        self._queue.append(msg)

    def get_new_messages(self) -> Iterable[Message]:
        # 模拟从外部拉取：这里一次性吐出队列中所有消息
        q, self._queue = self._queue, []
        return q

    def send_text(self, target: str, text: str) -> None:
        # 打印到控制台，模拟发送
        now = time.strftime("%H:%M:%S")
        print(f"[{now}] -> {target}: {text}")
