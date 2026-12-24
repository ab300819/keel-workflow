"""用户对普通项目用不用 keel 的选择：记在用户自己的配置目录，不写进项目，也不写进 git 配置。"""
from __future__ import annotations

import json
import os
import tempfile
from contextlib import suppress

from . import store
from .store import KeelError, Project

CHOICES = ("yes", "no")


def path() -> str:
    base = os.environ.get("XDG_CONFIG_HOME") or os.path.join("~", ".config")
    return os.path.join(os.path.expanduser(base), "keel", "projects.json")


def _load() -> dict[str, str]:
    try:
        with open(path(), encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError:
        return {}
    except (OSError, ValueError) as e:
        raise KeelError(f"{path()} 读不出：{e}；改好或删掉它再试", 3) from None
    if not isinstance(data, dict):
        raise KeelError(f"{path()} 应为 JSON 对象；改好或删掉它再试", 3)
    return data


def read(project: Project) -> str | None:
    """yes / no，没记过为 None。同一项目的所有工作树共用主检出那一条。"""
    choice = _load().get(store.main_checkout(project))
    return choice if choice in CHOICES else None


def write(project: Project, choice: str) -> None:
    # shortcut: 两个会话同时写会丢一条，丢了只是再问一次；有人碰到再加锁
    data = {**_load(), store.main_checkout(project): choice}
    target = os.path.realpath(path())  # 用户可能把它链接到 dotfiles 仓库，不能把链接换成文件
    try:
        os.makedirs(os.path.dirname(target), exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=os.path.dirname(target))
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                f.write(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n")
            os.replace(tmp, target)
        except BaseException:
            with suppress(OSError):
                os.remove(tmp)
            raise
    except OSError as e:
        raise KeelError(f"写不了 {path()}：{e.strerror}", 3) from None
