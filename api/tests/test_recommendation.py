from api.recommendation import map_to_recommendation


class TestMapToRecommendation:
    def test_low_confidence_returns_watch(self):
        assert map_to_recommendation("UP", 0.5) == "WATCH"
        assert map_to_recommendation("DOWN", 0.3) == "WATCH"
        assert map_to_recommendation("FLAT", 0.0) == "WATCH"

    def test_flat_always_watch(self):
        assert map_to_recommendation("FLAT", 0.9) == "WATCH"
        assert map_to_recommendation("FLAT", 0.65) == "WATCH"
        assert map_to_recommendation("FLAT", 0.7) == "WATCH"

    def test_down_with_high_confidence_returns_wait(self):
        assert map_to_recommendation("DOWN", 0.65) == "WAIT"
        assert map_to_recommendation("DOWN", 0.8) == "WAIT"
        assert map_to_recommendation("DOWN", 1.0) == "WAIT"

    def test_up_with_high_confidence_returns_buy_now(self):
        assert map_to_recommendation("UP", 0.65) == "BUY_NOW"
        assert map_to_recommendation("UP", 0.8) == "BUY_NOW"
        assert map_to_recommendation("UP", 1.0) == "BUY_NOW"

    def test_exact_threshold_boundary(self):
        assert map_to_recommendation("UP", 0.649) == "WATCH"
        assert map_to_recommendation("UP", 0.65) == "BUY_NOW"
        assert map_to_recommendation("DOWN", 0.649) == "WATCH"
        assert map_to_recommendation("DOWN", 0.65) == "WAIT"

    def test_unknown_class_returns_watch(self):
        assert map_to_recommendation("UNKNOWN", 0.9) == "WATCH"
        assert map_to_recommendation("", 0.7) == "WATCH"
