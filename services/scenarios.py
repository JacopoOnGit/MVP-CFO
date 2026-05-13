"""Scenario planning / what-if analysis for job orders."""

from copy import deepcopy
from typing import Optional


def scenario_variazione_ricavi(
    ricavo_base: float,
    variazione_pct: float,  # e.g. +0.10 = +10%
    costi_variabili_totali: float,
    costi_fissi_totali: float,
) -> dict:
    """What if revenue changes by X%?"""
    nuovo_ricavo = round(ricavo_base * (1 + variazione_pct), 2)
    ebitda_originale = round(ricavo_base - costi_variabili_totali - costi_fissi_totali, 2)
    ebitda_nuovo = round(nuovo_ricavo - costi_variabili_totali - costi_fissi_totali, 2)

    return {
        "scenario": f"Ricavi {'+' if variazione_pct >= 0 else ''}{variazione_pct * 100:.0f}%",
        "ricavo_originale": ricavo_base,
        "ricavo_nuovo": nuovo_ricavo,
        "ebitda_originale": ebitda_originale,
        "ebitda_nuovo": ebitda_nuovo,
        "variazione_ebitda": round(ebitda_nuovo - ebitda_originale, 2),
    }


def scenario_variazione_costi_materie(
    costo_materiali_base: float,
    variazione_pct: float,
    ricavo: float,
    altri_costi_variabili: float,
    costi_fissi_totali: float,
) -> dict:
    """What if raw material costs change by X%?"""
    nuovo_costo_mat = round(costo_materiali_base * (1 + variazione_pct), 2)
    nuovi_cv = round(nuovo_costo_mat + altri_costi_variabili, 2)
    ebitda_originale = round(ricavo - costo_materiali_base - altri_costi_variabili - costi_fissi_totali, 2)
    ebitda_nuovo = round(ricavo - nuovi_cv - costi_fissi_totali, 2)

    return {
        "scenario": f"Materiali {'+' if variazione_pct >= 0 else ''}{variazione_pct * 100:.0f}%",
        "costo_materiali_originale": costo_materiali_base,
        "costo_materiali_nuovo": nuovo_costo_mat,
        "ebitda_originale": ebitda_originale,
        "ebitda_nuovo": ebitda_nuovo,
        "variazione_ebitda": round(ebitda_nuovo - ebitda_originale, 2),
    }


def scenario_variazione_volume_commesse(
    numero_commesse_base: int,
    variazione_pct: float,
    ricavo_medio_commessa: float,
    costo_variabile_medio_commessa: float,
    costi_fissi_totali: float,
) -> dict:
    """What if the number of jobs increases/decreases by X%?"""
    nuove_commesse = round(numero_commesse_base * (1 + variazione_pct))
    ricavo_base = numero_commesse_base * ricavo_medio_commessa
    nuovo_ricavo = nuove_commesse * ricavo_medio_commessa
    cv_base = numero_commesse_base * costo_variabile_medio_commessa
    nuovi_cv = nuove_commesse * costo_variabile_medio_commessa

    ebitda_base = round(ricavo_base - cv_base - costi_fissi_totali, 2)
    ebitda_nuovo = round(nuovo_ricavo - nuovi_cv - costi_fissi_totali, 2)

    return {
        "scenario": f"Volume {'+' if variazione_pct >= 0 else ''}{variazione_pct * 100:.0f}%",
        "commesse_originali": numero_commesse_base,
        "commesse_nuove": nuove_commesse,
        "ricavo_originale": ricavo_base,
        "ricavo_nuovo": nuovo_ricavo,
        "ebitda_originale": ebitda_base,
        "ebitda_nuovo": ebitda_nuovo,
        "variazione_ebitda": round(ebitda_nuovo - ebitda_base, 2),
    }


def scenario_combinato(
    ricavo_base: float,
    costi_variabili_base: float,
    costi_fissi_base: float,
    var_ricavi_pct: float = 0.0,
    var_cv_pct: float = 0.0,
    var_cf_pct: float = 0.0,
) -> dict:
    """Combined scenario: change all three levers simultaneously."""
    nuovo_ricavo = round(ricavo_base * (1 + var_ricavi_pct), 2)
    nuovi_cv = round(costi_variabili_base * (1 + var_cv_pct), 2)
    nuovi_cf = round(costi_fissi_base * (1 + var_cf_pct), 2)

    ebitda_base = round(ricavo_base - costi_variabili_base - costi_fissi_base, 2)
    ebitda_nuovo = round(nuovo_ricavo - nuovi_cv - nuovi_cf, 2)

    var_ricavi_label = f"{'+' if var_ricavi_pct >= 0 else ''}{var_ricavi_pct * 100:.0f}%"
    var_cv_label = f"{'+' if var_cv_pct >= 0 else ''}{var_cv_pct * 100:.0f}%"
    var_cf_label = f"{'+' if var_cf_pct >= 0 else ''}{var_cf_pct * 100:.0f}%"

    return {
        "scenario": "Combinato",
        "variazioni": f"Ricavi: {var_ricavi_label} | CV: {var_cv_label} | CF: {var_cf_label}",
        "ricavo": nuovo_ricavo,
        "costi_variabili": nuovi_cv,
        "costi_fissi": nuovi_cf,
        "ebitda_originale": ebitda_base,
        "ebitda_nuovo": ebitda_nuovo,
        "variazione_ebitda": round(ebitda_nuovo - ebitda_base, 2),
    }


def leva_operativa(
    ebitda_base: float,
    ebitda_nuovo: float,
    ricavo_base: float,
    ricavo_nuovo: float,
) -> float:
    """Degree of Operating Leverage (DOL).

    DOL = %ΔEBITDA / %ΔRevenue
    Measures how sensitive EBITDA is to revenue changes.
    """
    delta_ebitda_pct = (ebitda_nuovo - ebitda_base) / abs(ebitda_base) if ebitda_base else 0
    delta_ricavo_pct = (ricavo_nuovo - ricavo_base) / abs(ricavo_base) if ricavo_base else 0
    if delta_ricavo_pct == 0:
        return 0.0
    return round(delta_ebitda_pct / delta_ricavo_pct, 2)
