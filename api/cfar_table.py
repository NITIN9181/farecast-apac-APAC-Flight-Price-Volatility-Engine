_TABLE: dict[tuple[str, str], float] = {
    ("high", "far"): 0.04,
    ("high", "near"): 0.05,
    ("medium", "far"): 0.06,
    ("medium", "near"): 0.07,
    ("low", "far"): 0.08,
    ("low", "near"): 0.09,
}


def _confidence_band(confidence: float) -> str:
    if confidence >= 0.75:
        return "high"
    if confidence >= 0.65:
        return "medium"
    return "low"


def _dtd_band(days_to_departure: int) -> str:
    return "near" if days_to_departure < 30 else "far"


def cfar_risk_multiplier(confidence: float, days_to_departure: int) -> float:
    return _TABLE[(_confidence_band(confidence), _dtd_band(days_to_departure))]
