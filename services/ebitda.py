"""EBITDA calculation engine for job orders and company-wide analysis."""

from datetime import date, timedelta
from typing import Optional

from sqlalchemy.orm import Session, selectinload

from database.models import Commessa, CostoFisso, CommessaRiga, CommessaMacchinario, CommessaManodopera
from services.costing import (
    calcola_costo_materiali,
    calcola_costo_lavorazioni_esterne,
    calcola_costo_manodopera,
)
from config import ENERGY_COST_PER_KWH


def ebitda_commessa(commessa: Commessa) -> dict:
    """Compute EBITDA for a single job order.

    EBITDA = Revenue − Variable Costs
    Variable costs include: raw materials, external processing, direct labour, variable energy.
    """
    ricavo = commessa.ricavo_effettivo or 0.0

    costi_variabili = (
        calcola_costo_materiali(commessa.righe)
        + calcola_costo_lavorazioni_esterne(commessa.righe)
        + calcola_costo_manodopera(commessa.manodopera)
    )

    # Add variable energy cost from machine hours used
    for cm in commessa.macchinari:
        ore = cm.ore_effettive if cm.ore_effettive else cm.ore_stimate or 0.0
        costi_variabili += ore * cm.macchinario.potenza_kw * ENERGY_COST_PER_KWH

    costi_variabili = round(costi_variabili, 2)
    ebitda = round(ricavo - costi_variabili, 2)
    margine_pct = round((ebitda / ricavo * 100), 2) if ricavo else 0.0

    return {
        "codice_commessa": commessa.codice,
        "ricavo": ricavo,
        "costi_variabili": costi_variabili,
        "ebitda": ebitda,
        "ebitda_margin_pct": margine_pct,
    }


def ebitda_aziendale(
    session: Session,
    data_inizio: Optional[date] = None,
    data_fine: Optional[date] = None,
) -> dict:
    """Compute company-wide EBITDA for a given period.

    EBITDA = Σ Revenue − Σ Variable Costs − Σ Fixed Operating Costs (excl. depreciation & interest)
    """
    if data_inizio is None:
        data_inizio = date.today().replace(day=1)
    if data_fine is None:
        next_month = data_inizio.replace(day=28) + timedelta(days=4)
        data_fine = next_month - timedelta(days=next_month.day)

    # Single query with eager loading of all nested relationships
    commesse = (
        session.query(Commessa)
        .options(
            selectinload(Commessa.righe),
            selectinload(Commessa.macchinari).selectinload(CommessaMacchinario.macchinario),
            selectinload(Commessa.manodopera).selectinload(CommessaManodopera.risorsa),
        )
        .filter(
            Commessa.data_consegna_effettiva >= data_inizio,
            Commessa.data_consegna_effettiva <= data_fine,
            Commessa.ricavo_effettivo > 0,
        )
        .all()
    )

    ricavi_totali = sum(c.ricavo_effettivo or 0.0 for c in commesse)

    costi_variabili_totali = 0.0
    for c in commesse:
        costi_variabili_totali += (
            calcola_costo_materiali(c.righe)
            + calcola_costo_lavorazioni_esterne(c.righe)
            + calcola_costo_manodopera(c.manodopera)
        )
        for cm in c.macchinari:
            ore = cm.ore_effettive if cm.ore_effettive else cm.ore_stimate or 0.0
            costi_variabili_totali += ore * cm.macchinario.potenza_kw * ENERGY_COST_PER_KWH

    mesi = max(1, round((data_fine - data_inizio).days / 30.0))

    costi_fissi = (
        session.query(CostoFisso)
        .filter(CostoFisso.categoria != "Ammortamenti")
        .all()
    )
    costi_fissi_periodo = 0.0
    for cf in costi_fissi:
        if cf.recurring:
            costi_fissi_periodo += cf.importo_mensile * mesi
        else:
            if cf.data_inizio and data_inizio <= cf.data_inizio <= data_fine:
                costi_fissi_periodo += cf.importo_mensile

    costi_variabili_totali = round(costi_variabili_totali, 2)
    costi_fissi_periodo = round(costi_fissi_periodo, 2)
    ebitda = round(ricavi_totali - costi_variabili_totali - costi_fissi_periodo, 2)
    margine_pct = round((ebitda / ricavi_totali * 100), 2) if ricavi_totali else 0.0

    return {
        "periodo": f"{data_inizio} → {data_fine}",
        "numero_commesse": len(commesse),
        "ricavi_totali": ricavi_totali,
        "costi_variabili_totali": costi_variabili_totali,
        "costi_fissi_periodo": costi_fissi_periodo,
        "ebitda": ebitda,
        "ebitda_margin_pct": margine_pct,
    }


def margine_contribuzione_commessa(commessa: Commessa) -> dict:
    """Contribution margin = Revenue − Variable Costs (before fixed cost allocation)."""
    ricavo = commessa.ricavo_effettivo or 0.0
    cv = (
        calcola_costo_materiali(commessa.righe)
        + calcola_costo_lavorazioni_esterne(commessa.righe)
        + calcola_costo_manodopera(commessa.manodopera)
    )
    for cm in commessa.macchinari:
        ore = cm.ore_effettive if cm.ore_effettive else cm.ore_stimate or 0.0
        cv += ore * cm.macchinario.potenza_kw * ENERGY_COST_PER_KWH

    cv = round(cv, 2)
    mc = round(ricavo - cv, 2)
    mc_pct = round((mc / ricavo * 100), 2) if ricavo else 0.0

    return {
        "codice_commessa": commessa.codice,
        "ricavo": ricavo,
        "costi_variabili": cv,
        "margine_contribuzione": mc,
        "margine_contribuzione_pct": mc_pct,
    }
