"""Tests for the break-even analysis engine."""

import pytest
from unittest.mock import MagicMock

from services.breakeven import (
    breakeven_numero_commesse,
    breakeven_fatturato,
    margine_sicurezza,
)


class TestBreakevenNumeroCommesse:
    def test_standard_case(self):
        result = breakeven_numero_commesse(
            costi_fissi_totali=120000.0,
            margine_contribuzione_medio=3000.0,
        )
        assert result["bep_commesse"] == 40.0  # 120k / 3k = 40

    def test_exact_integer(self):
        result = breakeven_numero_commesse(
            costi_fissi_totali=100000.0,
            margine_contribuzione_medio=2500.0,
        )
        assert result["bep_commesse"] == 40  # integer

    def test_zero_or_negative_margin(self):
        result = breakeven_numero_commesse(
            costi_fissi_totali=100000.0,
            margine_contribuzione_medio=0.0,
        )
        assert result["bep_commesse"] is None
        assert "warning" in result

    def test_negative_margin(self):
        result = breakeven_numero_commesse(
            costi_fissi_totali=100000.0,
            margine_contribuzione_medio=-500.0,
        )
        assert result["bep_commesse"] is None


class TestBreakevenFatturato:
    def test_standard_case(self):
        result = breakeven_fatturato(
            costi_fissi_totali=120000.0,
            margine_contribuzione_pct=0.30,
        )
        assert result["bep_fatturato"] == 400000.0  # 120k / 0.30

    def test_zero_margin_ratio(self):
        result = breakeven_fatturato(
            costi_fissi_totali=100000.0,
            margine_contribuzione_pct=0.0,
        )
        assert result["bep_fatturato"] is None
        assert "warning" in result


class TestMargineSicurezza:
    def test_ample_margin(self):
        result = margine_sicurezza(
            fatturato_attuale=500000.0,
            bep_fatturato=300000.0,
        )
        assert result["margine_sicurezza_eur"] == 200000.0
        assert result["margine_sicurezza_pct"] == 40.0
        assert "Ampio" in result["giudizio"]

    def test_risk_zone(self):
        result = margine_sicurezza(
            fatturato_attuale=310000.0,
            bep_fatturato=300000.0,
        )
        assert result["margine_sicurezza_pct"] < 5.0
        assert "rischio" in result["giudizio"].lower()

    def test_below_bep(self):
        result = margine_sicurezza(
            fatturato_attuale=250000.0,
            bep_fatturato=300000.0,
        )
        assert result["margine_sicurezza_eur"] < 0
        assert result["margine_sicurezza_pct"] < 0
