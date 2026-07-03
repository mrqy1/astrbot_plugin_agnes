import re


def extract_prompt(message: str, prefixes: list[str]) -> str:
    for prefix in prefixes:
        if message.startswith(prefix):
            return message[len(prefix) :].strip()
    return message.strip()


def is_chinese(text: str) -> bool:
    return bool(re.search(r"[\u4e00-\u9fff]", text))


def format_size_in_mb(bytes_: int) -> str:
    return f"{bytes_ / 1024 / 1024:.1f}MB"
