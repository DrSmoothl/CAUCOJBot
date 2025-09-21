from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol, Iterable, Optional


@dataclass
class Message:
    sender: str
    text: str
    chat_name: Optional[str] = None  # 群聊名或联系人名
    chat_is_group: bool = False


class ChatClient(Protocol):
    """抽象聊天客户端。"""

    def get_new_messages(self) -> Iterable[Message]:
        """返回自上次调用以来的新消息迭代器。"""
        ...

    def send_text(self, target: str, text: str) -> None:
        """向目标（群聊或联系人）发送文本消息。"""
        ...
