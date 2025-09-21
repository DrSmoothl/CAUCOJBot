from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Dict, Optional

from .clients.base import Message


Handler = Callable[[Message, list[str]], str]


@dataclass
class Command:
    name: str
    handler: Handler
    help: str


class CommandRegistry:
    def __init__(self):
        self._commands: Dict[str, Command] = {}

    def register(self, name: str, handler: Handler, help: str) -> None:
        self._commands[name] = Command(name=name, handler=handler, help=help)

    def dispatch(self, msg: Message, text: str) -> Optional[str]:
        # 命令格式：/cmd arg1 arg2 ...
        if not text.startswith("/"):
            return None
        parts = text[1:].strip().split()
        if not parts:
            return None
        cmd, *args = parts
        if cmd == "help":
            return self.help_text()
        if cmd in self._commands:
            try:
                return self._commands[cmd].handler(msg, args)
            except Exception as e:  # 保守：不让异常中断主循环
                return f"命令执行出错：{e}"
        return f"未知命令：{cmd}，发送 /help 查看可用命令。"

    def help_text(self) -> str:
        lines = ["RankBot 可用命令："]
        lines.append("/help - 显示帮助")
        for c in self._commands.values():
            lines.append(f"/{c.name} - {c.help}")
        return "\n".join(lines)
