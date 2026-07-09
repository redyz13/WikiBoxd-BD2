def parse_positive_int(value, default: int, maximum: int | None = None) -> int:
    try:
        parsed_value = int(value)
    except (TypeError, ValueError):
        return default

    if parsed_value < 1:
        return default

    if maximum is not None:
        return min(parsed_value, maximum)

    return parsed_value