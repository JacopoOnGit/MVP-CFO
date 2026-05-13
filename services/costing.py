"""Job costing engine for CNC manufacturing.

Computes the full cost and recommended selling price for a job order (commessa).
Flow:
  1. Material cost (including waste)
  2. External processing cost
  3. Machine hour cost
  4. Direct labour cost
  5. Prime cost = 1 + 2 + 3 + 4
  6. Indirect cost allocation
  7. Full cost = Prime cost + Overhead
  8. Markup
  9. Final price
"""

from typing import Optional

from database.models import Commessa, CommessaRiga, CommessaMacchinario, CommessaManodopera
from config import ENERGY_COST_PER_KWH, DEFAULT_OVERHEAD_COEFFICIENT, DEFAULT_MARKUP_PERCENT


def calcola_costo_materiali(righe: list[CommessaRiga]) -> float:
    """Sum of material lines: qty * unit_cost. Waste is already baked into unit_cost."""
    return sum(
        r.costo_totale
        for r in righe
        if r.tipo_riga == "materiale" and r.costo_totale
    )


def calcola_costo_lavorazioni_esterne(righe: list[CommessaRiga]) -> float:
    """Sum of external processing lines."""
    return sum(
        r.costo_totale
        for r in righe
        if r.tipo_riga == "lavorazione_esterna" and r.costo_totale
    )


def calcola_costo_macchinari(macchinari: list[CommessaMacchinario]) -> float:
    """Sum of machine costs: estimated hours * machine hourly rate."""
    totale = 0.0
    for cm in macchinari:
        tariffa = cm.macchinario.tariffa_oraria_calcolata
        if tariffa == 0.0:
            tariffa = cm.macchinario.calcola_tariffa_oraria(ENERGY_COST_PER_KWH)
        totale += (cm.ore_stimate or 0.0) * tariffa
    return round(totale, 2)


def calcola_costo_manodopera(manodopera: list[CommessaManodopera]) -> float:
    """Sum of labour costs: estimated hours * hourly company cost."""
    return round(
        sum(
            (mo.ore_stimate or 0.0) * mo.risorsa.costo_orario_azienda
            for mo in manodopera
        ),
        2,
    )


def calcola_costo_primo(
    righe: list[CommessaRiga],
    macchinari: list[CommessaMacchinario],
    manodopera: list[CommessaManodopera],
) -> dict:
    """Compute prime (direct) cost breakdown."""
    mat = calcola_costo_materiali(righe)
    lav = calcola_costo_lavorazioni_esterne(righe)
    mac = calcola_costo_macchinari(macchinari)
    man = calcola_costo_manodopera(manodopera)
    totale = round(mat + lav + mac + man, 2)
    return {
        "materiali": mat,
        "lavorazioni_esterne": lav,
        "macchinari": mac,
        "manodopera": man,
        "totale_costo_primo": totale,
    }


def calcola_costo_pieno(
    costo_primo: float,
    overhead_coefficient: Optional[float] = None,
) -> dict:
    """Apply overhead allocation to get full cost."""
    coeff = overhead_coefficient if overhead_coefficient is not None else DEFAULT_OVERHEAD_COEFFICIENT
    quota_overhead = round(costo_primo * coeff, 2)
    return {
        "costo_primo": costo_primo,
        "coefficiente_overhead": coeff,
        "quota_overhead": quota_overhead,
        "costo_pieno": round(costo_primo + quota_overhead, 2),
    }


def calcola_prezzo_finale(
    costo_pieno: float,
    markup_percentuale: Optional[float] = None,
) -> dict:
    """Apply markup to full cost to get final selling price."""
    markup = markup_percentuale if markup_percentuale is not None else DEFAULT_MARKUP_PERCENT
    margine = round(costo_pieno * markup, 2)
    prezzo = round(costo_pieno + margine, 2)
    return {
        "costo_pieno": costo_pieno,
        "markup_percentuale": markup,
        "margine": margine,
        "prezzo_finale": prezzo,
    }


def calcola_preventivo_completo(
    commessa: Commessa,
    overhead_coefficient: Optional[float] = None,
    markup_percentuale: Optional[float] = None,
) -> dict:
    """Full pricing pipeline for a job order.

    Returns a dictionary with every cost component and the recommended price.
    """
    primo = calcola_costo_primo(commessa.righe, commessa.macchinari, commessa.manodopera)
    pieno = calcola_costo_pieno(primo["totale_costo_primo"], overhead_coefficient)
    prezzo = calcola_prezzo_finale(pieno["costo_pieno"], markup_percentuale)

    return {
        "codice_commessa": commessa.codice,
        **primo,
        **pieno,
        **prezzo,
    }


def calcola_costo_consuntivo(
    righe: list[CommessaRiga],
    macchinari: list[CommessaMacchinario],
    manodopera: list[CommessaManodopera],
) -> dict:
    """Compute actual costs (using effective hours, not estimates)."""
    mat = calcola_costo_materiali(
        [r for r in righe if r.tipo_riga == "materiale"]
    )
    lav = calcola_costo_lavorazioni_esterne(righe)

    mac_tot = 0.0
    for cm in macchinari:
        ore = cm.ore_effettive if cm.ore_effettive else cm.ore_stimate or 0.0
        tariffa = cm.macchinario.tariffa_oraria_calcolata
        if tariffa == 0.0:
            tariffa = cm.macchinario.calcola_tariffa_oraria(ENERGY_COST_PER_KWH)
        mac_tot += ore * tariffa

    man_tot = 0.0
    for mo in manodopera:
        ore = mo.ore_effettive if mo.ore_effettive else mo.ore_stimate or 0.0
        man_tot += ore * mo.risorsa.costo_orario_azienda

    totale = round(mat + lav + mac_tot + man_tot, 2)
    return {
        "materiali_consuntivo": mat,
        "lavorazioni_esterne_consuntivo": lav,
        "macchinari_consuntivo": round(mac_tot, 2),
        "manodopera_consuntivo": round(man_tot, 2),
        "totale_consuntivo": totale,
    }


def confronto_preventivo_consuntivo(commessa: Commessa) -> dict:
    """Compare estimated vs actual costs for a job order (variance analysis)."""
    preventivo = calcola_costo_primo(commessa.righe, commessa.macchinari, commessa.manodopera)
    consuntivo = calcola_costo_consuntivo(commessa.righe, commessa.macchinari, commessa.manodopera)

    scostamenti = {}
    for key_pre, key_con, label in [
        ("materiali", "materiali_consuntivo", "Materiali"),
        ("lavorazioni_esterne", "lavorazioni_esterne_consuntivo", "Lav. esterne"),
        ("macchinari", "macchinari_consuntivo", "Macchinari"),
        ("manodopera", "manodopera_consuntivo", "Manodopera"),
    ]:
        prev = preventivo.get(key_pre, 0)
        cons = consuntivo.get(key_con, 0)
        delta = round(cons - prev, 2)
        delta_pct = round((delta / prev * 100), 2) if prev else 0.0
        scostamenti[label] = {
            "preventivo": prev,
            "consuntivo": cons,
            "delta": delta,
            "delta_percentuale": delta_pct,
        }

    return {
        "codice_commessa": commessa.codice,
        "totale_preventivo": preventivo["totale_costo_primo"],
        "totale_consuntivo": consuntivo["totale_consuntivo"],
        "delta_totale": round(consuntivo["totale_consuntivo"] - preventivo["totale_costo_primo"], 2),
        **scostamenti,
    }


def analisi_make_or_buy(
    costo_interno: float,
    prezzo_fornitore: float,
    costi_evitabili: float = 0.0,
) -> dict:
    """Make-or-buy analysis: compare in-house production cost vs external purchase.

    costi_evitabili: fixed costs that can be eliminated if production is outsourced.
    """
    costo_netto_interno = costo_interno - costi_evitabili
    differenza = round(prezzo_fornitore - costo_netto_interno, 2)

    if differenza < 0:
        decisione = "BUY — il fornitore è più economico"
    elif differenza == 0:
        decisione = "INDIFFERENTE — stesso costo"
    else:
        decisione = "MAKE — produzione interna più economica"

    return {
        "costo_interno_lordo": costo_interno,
        "costi_evitabili": costi_evitabili,
        "costo_interno_netto": costo_netto_interno,
        "prezzo_fornitore": prezzo_fornitore,
        "differenza": differenza,
        "decisione": decisione,
    }
