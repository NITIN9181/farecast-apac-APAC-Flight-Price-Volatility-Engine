from api.constants import CONFIDENCE_THRESHOLD


def map_to_recommendation(predicted_class: str, confidence: float) -> str:
    if confidence < CONFIDENCE_THRESHOLD:
        return "WATCH"
    if predicted_class == "FLAT":
        return "WATCH"
    if predicted_class == "DOWN":
        return "WAIT"
    if predicted_class == "UP":
        return "BUY_NOW"
    return "WATCH"
