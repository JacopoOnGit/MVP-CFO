"""Budget engine — annual planning, budget vs actual comparison, rolling forecast."""

from datetime import date, timedelta
from typing import Optional

from sqlalchemy.orm import Session, selectinload

from database.models import (
    Budget, Commessa, CostoFisso, CommessaRiga,
    CommessaMacchinario, CommessaManodopera,
)
from services.costing import (
    calcola_costo_materiali, calcola_costo_lavorazioni_esterne,
    calcola_costo_consuntivo,
)


# --- Budget creation from historical data ---

def crea_budget_da_storico(session: Session, anno: int) -> list[Budget]:
    """Generate budget entries for a year based on historical data.

    Strategy:
    - Ricavi: average of last 2 years' actual revenue, distributed monthly
    - Costi fissi: copy current recurring fixed costs
    - Materiali/Macchinari/Manodopera: average proportion from historical jobs
    """
    # Remove existing budget for this year
    session.query(Budget).filter(Budget.anno == anno).delete()

    entries = []

    # --- Ricavi ---
    oggi = date.today()
    anni_passati = [anno - 1, anno - 2]
    commesse_passate = (
        session.query(Commessa)
        .filter(Commessa.ricavo_effettivo > 0)
        .all()
    )
    ricavi_per_anno = {}
    for c in commesse_passate:
        if c.data_consegna_effettiva and c.data_consegna_effettiva.year in anni_passati:
            y = c.data_consegna_effettiva.year
            ricavi_per_anno[y] = ricavi_per_anno.get(y, 0.0) + (c.ricavo_effettivo or 0.0)

    if ricavi_per_anno:
        ricavo_medio_anno = sum(ricavi_per_anno.values()) / len(ricavi_per_anno)
    else:
        # Fallback: sum of all commesse with revenue
        ricavi_totali = sum(c.ricavo_effettivo or 0.0 for c in commesse_passate)
        ricavo_medio_anno = ricavi_totali / max(1, len(anni_passati))

    # Distribute evenly across 12 months
    for mese in range(1, 13):
        entries.append(Budget(
            anno=anno, mese=mese,
            voce="Ricavi da commesse",
            categoria="ricavi",
            importo_budget=round(ricavo_medio_anno / 12, 2),
            nota="Generato automaticamente da media storica",
        ))

    # --- Costi fissi ---
    costi_fissi = session.query(CostoFisso).filter(CostoFisso.recurring == True).all()
    for cf in costi_fissi:
        for mese in range(1, 13):
            entries.append(Budget(
                anno=anno, mese=mese,
                voce=cf.descrizione,
                categoria="costi_fissi",
                importo_budget=cf.importo_mensile,
                nota=f"Categoria: {cf.categoria}",
            ))

    session.add_all(entries)
    session.commit()
    return entries


# --- Budget vs Actual ---

def budget_vs_actual_mensile(session: Session, anno: int, mese: int) -> dict:
    """Compare budget vs actual for a specific month.

    Returns a dictionary with each category's budget, actual, variance.
    """
    budget_rows = (
        session.query(Budget)
        .filter(Budget.anno == anno, Budget.mese == mese)
        .all()
    )

    if not budget_rows:
        return {"anno": anno, "mese": mese, "righe": [], "warning": "Nessun budget definito per questo mese."}

    # Aggregate budget by category
    budget_by_cat = {}
    for b in budget_rows:
        budget_by_cat[b.categoria] = budget_by_cat.get(b.categoria, 0.0) + b.importo_budget

    # Get actuals for the month
    data_inizio = date(anno, mese, 1)
    if mese == 12:
        data_fine = date(anno, 12, 31)
    else:
        data_fine = date(anno, mese + 1, 1) - timedelta(days=1)

    commesse_mese = (
        session.query(Commessa)
        .options(
            selectinload(Commessa.righe),
            selectinload(Commessa.macchinari).selectinload(CommessaMacchinario.macchinario),
            selectinload(Commessa.manodopera).selectinload(CommessaManodopera.risorsa),
        )
        .filter(
            Commessa.data_consegna_effettiva >= data_inizio,
            Commessa.data_consegna_effettiva <= data_fine,
        )
        .all()
    )

    # Actuals — use consuntivo (ore effettive, non stimate) for machine and labour
    actuals = {
        "ricavi": sum(c.ricavo_effettivo or 0.0 for c in commesse_mese),
        "materiali": sum(calcola_costo_materiali(c.righe) for c in commesse_mese),
        "lavorazioni_esterne": sum(calcola_costo_lavorazioni_esterne(c.righe) for c in commesse_mese),
    }
    consuntivo_tot = sum(
        calcola_costo_consuntivo(c.righe, c.macchinari, c.manodopera)
        for c in commesse_mese
    )
    # extract machine and labour from consuntivo totals
    mac_tot = 0.0
    man_tot = 0.0
    for c in commesse_mese:
        cons = calcola_costo_consuntivo(c.righe, c.macchinari, c.manodopera)
        mac_tot += cons.get("macchinari_consuntivo", 0)
        man_tot += cons.get("manodopera_consuntivo", 0)
    actuals["macchinari"] = round(mac_tot, 2)
    actuals["manodopera"] = round(man_tot, 2)
    actuals["costi_fissi"] = (
        session.query(CostoFisso)
        .filter(CostoFisso.recurring == True)
        .all()
    )
    actuals["costi_fissi"] = sum(cf.importo_mensile for cf in actuals["costi_fissi"])

    # Build comparison rows
    righe = []
    categorie_label = {
        "ricavi": "Ricavi",
        "materiali": "Materiali",
        "lavorazioni_esterne": "Lav. esterne",
        "macchinari": "Macchinari",
        "manodopera": "Manodopera",
        "costi_fissi": "Costi fissi",
    }

    totale_budget = 0.0
    totale_actual = 0.0

    for cat, label in categorie_label.items():
        b = budget_by_cat.get(cat, 0.0)
        a = actuals.get(cat, 0.0)
        delta = round(a - b, 2)
        if b != 0:
            pct = round((delta / b) * 100, 1)
        else:
            pct = 0.0

        righe.append({
            "categoria": label,
            "budget": b,
            "actual": a,
            "delta": delta,
            "delta_pct": pct,
        })
        totale_budget += b
        totale_actual += a

    # EBITDA
    ebitda_budget = budget_by_cat.get("ricavi", 0.0) - sum(
        budget_by_cat.get(c, 0.0) for c in ["materiali", "lavorazioni_esterne", "macchinari", "manodopera", "costi_fissi"]
    )
    ebitda_actual = actuals["ricavi"] - sum(
        actuals[c] for c in ["materiali", "lavorazioni_esterne", "macchinari", "manodopera", "costi_fissi"]
    )

    return {
        "anno": anno,
        "mese": mese,
        "righe": righe,
        "totale_budget": totale_budget,
        "totale_actual": totale_actual,
        "ebitda_budget": round(ebitda_budget, 2),
        "ebitda_actual": round(ebitda_actual, 2),
        "ebitda_delta": round(ebitda_actual - ebitda_budget, 2),
    }


def conto_economico_previsionale(session: Session, anno: int) -> dict:
    """Build a full-year projected P&L from the budget table."""
    budget_rows = (
        session.query(Budget)
        .filter(Budget.anno == anno, Budget.mese.isnot(None))
        .all()
    )

    if not budget_rows:
        return {"anno": anno, "warning": "Nessun budget definito per quest'anno."}

    annual_by_cat = {}
    for b in budget_rows:
        annual_by_cat[b.categoria] = annual_by_cat.get(b.categoria, 0.0) + b.importo_budget

    ricavi = annual_by_cat.get("ricavi", 0.0)
    costi_diretti = sum(annual_by_cat.get(c, 0.0) for c in ["materiali", "lavorazioni_esterne", "macchinari", "manodopera"])
    costi_fissi = annual_by_cat.get("costi_fissi", 0.0)
    costo_pieno = costi_diretti + costi_fissi
    ebitda = round(ricavi - costo_pieno, 2)
    ebitda_margin = round((ebitda / ricavi * 100), 1) if ricavi else 0.0

    return {
        "anno": anno,
        "ricavi": round(ricavi, 2),
        "costi_diretti": round(costi_diretti, 2),
        "costi_fissi": round(costi_fissi, 2),
        "costo_pieno": round(costo_pieno, 2),
        "ebitda": ebitda,
        "ebitda_margin": ebitda_margin,
    }
