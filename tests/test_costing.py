"""Tests for the job costing engine."""

import pytest
from unittest.mock import MagicMock

from services.costing import (
    calcola_costo_materiali,
    calcola_costo_lavorazioni_esterne,
    calcola_costo_primo,
    calcola_costo_pieno,
    calcola_prezzo_finale,
    calcola_costo_consuntivo,
    confronto_preventivo_consuntivo,
    analisi_make_or_buy,
)
from config import DEFAULT_OVERHEAD_COEFFICIENT, DEFAULT_MARKUP_PERCENT


# --- Helpers ---

def _riga(tipo, costo_totale):
    r = MagicMock()
    r.tipo_riga = tipo
    r.costo_totale = costo_totale
    return r


def _macchinario_col(ore_stimate, ore_effettive, tariffa_oraria):
    cm = MagicMock()
    cm.ore_stimate = ore_stimate
    cm.ore_effettive = ore_effettive
    cm.macchinario = MagicMock()
    cm.macchinario.tariffa_oraria_calcolata = tariffa_oraria
    return cm


def _manodopera_col(ore_stimate, ore_effettive, costo_orario):
    mo = MagicMock()
    mo.ore_stimate = ore_stimate
    mo.ore_effettive = ore_effettive
    mo.risorsa = MagicMock()
    mo.risorsa.costo_orario_azienda = costo_orario
    return mo


# --- Tests ---

class TestCostoMateriali:
    def test_sum_material_lines(self):
        righe = [
            _riga("materiale", 500.0),
            _riga("materiale", 300.0),
            _riga("lavorazione_esterna", 100.0),
        ]
        assert calcola_costo_materiali(righe) == 800.0

    def test_ignores_non_material(self):
        righe = [_riga("lavorazione_esterna", 200.0)]
        assert calcola_costo_materiali(righe) == 0.0

    def test_empty(self):
        assert calcola_costo_materiali([]) == 0.0


class TestCostoLavorazioniEsterne:
    def test_sum_external_lines(self):
        righe = [
            _riga("lavorazione_esterna", 150.0),
            _riga("lavorazione_esterna", 250.0),
            _riga("materiale", 100.0),
        ]
        assert calcola_costo_lavorazioni_esterne(righe) == 400.0


class TestCostoPrimo:
    def test_full_breakdown(self):
        righe = [
            _riga("materiale", 2000.0),
            _riga("lavorazione_esterna", 500.0),
        ]
        macchinari = [
            _macchinario_col(10.0, None, 35.0),
            _macchinario_col(5.0, None, 50.0),
        ]
        manodopera = [
            _manodopera_col(20.0, None, 25.0),
            _manodopera_col(8.0, None, 38.0),
        ]

        result = calcola_costo_primo(righe, macchinari, manodopera)
        assert result["materiali"] == 2000.0
        assert result["lavorazioni_esterne"] == 500.0
        assert result["macchinari"] == 10 * 35.0 + 5 * 50.0  # 350 + 250 = 600
        assert result["manodopera"] == 20 * 25.0 + 8 * 38.0  # 500 + 304 = 804
        assert result["totale_costo_primo"] == 2000.0 + 500.0 + 600.0 + 804.0


class TestCostoPieno:
    def test_with_default_overhead(self):
        result = calcola_costo_pieno(1000.0)
        assert result["costo_primo"] == 1000.0
        assert result["coefficiente_overhead"] == DEFAULT_OVERHEAD_COEFFICIENT
        assert result["quota_overhead"] == 250.0
        assert result["costo_pieno"] == 1250.0

    def test_with_custom_overhead(self):
        result = calcola_costo_pieno(2000.0, overhead_coefficient=0.30)
        assert result["quota_overhead"] == 600.0
        assert result["costo_pieno"] == 2600.0


class TestPrezzoFinale:
    def test_with_default_markup(self):
        result = calcola_prezzo_finale(1000.0)
        assert result["costo_pieno"] == 1000.0
        assert result["markup_percentuale"] == DEFAULT_MARKUP_PERCENT
        assert result["margine"] == 250.0
        assert result["prezzo_finale"] == 1250.0

    def test_with_custom_markup(self):
        result = calcola_prezzo_finale(1500.0, markup_percentuale=0.35)
        assert result["margine"] == 525.0
        assert result["prezzo_finale"] == 2025.0


class TestCostoConsuntivo:
    def test_uses_effettive_when_present(self):
        righe = [_riga("materiale", 1000.0)]
        macchinari = [_macchinario_col(10.0, 12.0, 40.0)]
        manodopera = [_manodopera_col(8.0, 9.0, 30.0)]

        result = calcola_costo_consuntivo(righe, macchinari, manodopera)
        assert result["macchinari_consuntivo"] == 12.0 * 40.0  # 480
        assert result["manodopera_consuntivo"] == 9.0 * 30.0  # 270
        assert result["totale_consuntivo"] == 1000.0 + 480.0 + 270.0

    def test_falls_back_to_stimate_when_no_effettive(self):
        macchinari = [_macchinario_col(10.0, 0.0, 40.0)]
        manodopera = [_manodopera_col(8.0, 0.0, 30.0)]

        result = calcola_costo_consuntivo([], macchinari, manodopera)
        assert result["macchinari_consuntivo"] == 10.0 * 40.0  # falls back to stimate
        assert result["manodopera_consuntivo"] == 8.0 * 30.0


class TestMakeOrBuy:
    def test_buy_when_cheaper(self):
        result = analisi_make_or_buy(costo_interno=1000.0, prezzo_fornitore=800.0)
        assert "BUY" in result["decisione"]
        assert result["differenza"] == -200.0

    def test_make_when_cheaper(self):
        result = analisi_make_or_buy(costo_interno=1000.0, prezzo_fornitore=1200.0)
        assert "MAKE" in result["decisione"]
        assert result["differenza"] == 200.0

    def test_with_avoidable_costs(self):
        result = analisi_make_or_buy(costo_interno=1000.0, prezzo_fornitore=1100.0, costi_evitabili=200.0)
        assert result["costo_interno_netto"] == 800.0
        assert result["differenza"] == 300.0
        assert "MAKE" in result["decisione"]
