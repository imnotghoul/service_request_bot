def validate_min_length(value: str | None, min_length: int) -> bool:
    return bool(value and len(value.strip()) >= min_length)


def normalize_text(value: str) -> str:
    return " ".join(value.strip().split())


def is_enabled(value: str | None) -> bool:
    return str(value).lower() in {"1", "true", "yes", "on", "да", "включено"}
