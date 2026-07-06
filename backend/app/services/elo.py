import math


def calculate_elo_delta(rating_a: int, rating_b: int, score: float, k: int = 32) -> tuple[int, int]:
    """Return (delta_for_a, delta_for_b) using standard Elo formula."""
    expected_a = 1 / (1 + 10 ** ((rating_b - rating_a) / 400))
    expected_b = 1 - expected_a
    delta_a = round(k * (score - expected_a))
    delta_b = round(k * ((1 - score) - expected_b))
    return delta_a, delta_b


def result_to_score(result: str, for_white: bool) -> float:
    if result == "1-0":
        return 1.0 if for_white else 0.0
    if result == "0-1":
        return 0.0 if for_white else 1.0
    return 0.5
