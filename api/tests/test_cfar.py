from api.cfar_table import cfar_risk_multiplier, _confidence_band, _dtd_band


class TestConfidenceBand:
    def test_high(self):
        assert _confidence_band(0.75) == "high"
        assert _confidence_band(0.80) == "high"
        assert _confidence_band(1.0) == "high"

    def test_medium(self):
        assert _confidence_band(0.65) == "medium"
        assert _confidence_band(0.70) == "medium"
        assert _confidence_band(0.74) == "medium"

    def test_low(self):
        assert _confidence_band(0.0) == "low"
        assert _confidence_band(0.5) == "low"
        assert _confidence_band(0.64) == "low"


class TestDtdBand:
    def test_near(self):
        assert _dtd_band(1) == "near"
        assert _dtd_band(15) == "near"
        assert _dtd_band(29) == "near"

    def test_far(self):
        assert _dtd_band(30) == "far"
        assert _dtd_band(45) == "far"
        assert _dtd_band(60) == "far"
        assert _dtd_band(0) == "near"


class TestCfarRiskMultiplier:
    def test_high_far(self):
        assert cfar_risk_multiplier(0.75, 30) == 0.04

    def test_high_near(self):
        assert cfar_risk_multiplier(0.75, 1) == 0.05
        assert cfar_risk_multiplier(0.80, 15) == 0.05

    def test_medium_far(self):
        assert cfar_risk_multiplier(0.65, 30) == 0.06
        assert cfar_risk_multiplier(0.70, 45) == 0.06

    def test_medium_near(self):
        assert cfar_risk_multiplier(0.68, 15) == 0.07
        assert cfar_risk_multiplier(0.65, 1) == 0.07

    def test_low_far(self):
        assert cfar_risk_multiplier(0.50, 30) == 0.08
        assert cfar_risk_multiplier(0.0, 60) == 0.08

    def test_low_near(self):
        assert cfar_risk_multiplier(0.50, 15) == 0.09
        assert cfar_risk_multiplier(0.64, 1) == 0.09

    def test_boundary_at_threshold(self):
        assert cfar_risk_multiplier(0.65, 29) == 0.07
        assert cfar_risk_multiplier(0.65, 30) == 0.06
        assert cfar_risk_multiplier(0.75, 29) == 0.05
        assert cfar_risk_multiplier(0.75, 30) == 0.04
