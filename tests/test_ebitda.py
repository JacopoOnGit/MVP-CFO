"""Tests for the EBITDA engine."""

import pytest
from unittest.mock import MagicMock, patch

from services.ebitda import ebitda_commessa, margine_contribuzione_commessa
from services.costing import calcola_costo_materiali


def _riga(tipo, costo_totale):
    r = MagicMock()
    r.tipo_riga = tipo
    r.costo_totale = costo_totale
    return r


def _macchinario_col(ore_stimate, ore_effettive, potenza_kw):
    cm = MagicMock()
    cm.ore_stimate = ore_stimate
    cm.ore_effettive = ore_effettive
    cm.macchinario = MagicMock()
    cm.macchinario.potenza_kw = potenza_kw
    return cm


def _manodopera_col(ore_stimate, ore_effettive, costo_orario):
    mo = MagicMock()
    mo.ore_stimate = ore_stimate
    mo.ore_effettive = ore_effettive
    mo.risorsa = MagicMock()
    mo.risorsa.costo_orario_azienda = costo_orario
    return mo


def _commessa(ricavo, righe, macchinari, manodopera, codice="TEST-001"):
    c = MagicMock()
    c.codice = codice
    c.ricavo_effettivo = ricavo
    c.righe = righe
    c.macchinari = macchinari
    c.manodopera = manodopera
    return c


class TestEbitdaCommessa:
    def test_profitable_job(self):
        righe = [_riga("materiale", 2000.0), _riga("lavorazione_esterna", 500.0)]
        macchinari = [_macchinario_col(10.0, 10.0, 15.0)]
        manodopera = [_manodopera_col(20.0, 20.0, 25.0)]
        c = _commessa(ricavo=10000.0, righe=righe, macchinari=macchinari, manodopera=manodopera)

        result = ebitda_commessa(c)
        # CV = 2000 + 500 + 500 + (10 * 15 * 0.25) = 2000 + 500 + 500 + 37.5 = 3037.5
        expected_cv = 2000.0 + 500.0 + 500.0 + (10.0 * 15.0 * 0.25)
        assert result["ricavo"] == 10000.0
        assert result["costi_variabili"] == round(expected_cv, 2)
        assert result["ebitda"] == round(10000.0 - expected_cv, 2)
        assert result["ebitda_margin_pct"] > 60.0

    def test_unprofitable_job(self):
        righe = [_riga("materiale", 8000.0)]
        macchinari = []
        manodopera = [_manodopera_col(80.0, 80.0, 30.0)]
        c = _commessa(ricavo=5000.0, righe=righe, macchinari=macchinari, manodopera=manodopera)

        result = ebitda_commessa(c)
        assert result["ebitda"] < 0
        assert result["ebitda_margin_pct"] < 0

    def test_no_revenue(self):
        c = _commessa(ricavo=0.0, righe=[], macchinari=[], manodopera=[])
        result = ebitda_commessa(c)
        assert result["ebitda"] == 0.0
        assert result["ebitda_margin_pct"] == 0.0


class TestMargineContribuzione:
    def test_positive_margin(self):
        righe = [_riga("materiale", 1000.0)]
        macchinari = [_macchinario_col(5.0, 5.0, 10.0)]
        manodopera = [_manodopera_col(10.0, 10.0, 20.0)]
        c = _commessa(ricavo=5000.0, righe=righe, macchinari=macchinari, manodopera=manodopera)

        result = margine_contribuzione_commessa(c)
        assert result["margine_contribuzione"] > 0
        assert result["margine_contribuzione_pct"] > 0

    def test_equals_ebitda_before_fixed_costs(self):
        """Contribution margin = EBITDA + fixed costs (which are zero here)."""
        righe = [_riga("materiale", 500.0)]
        macchinari = []
        manodopera = [_manodopera_col(10.0, 10.0, 30.0)]
        c = _commessa(ricavo=2000.0, righe=righe, macchinari=macchinari, manodopera=manodopera)

        mc = margine_contribuzione_commessa(c)
        ebitda_res = ebitda_commessa(c)
        assert mc["margine_contribuzione"] == ebitda_res["ebitda"]  # no fixed costs in ebitda_commessa
