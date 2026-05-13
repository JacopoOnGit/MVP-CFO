"""Break-even analysis for job orders and company-wide planning."""

from sqlalchemy.orm import Session

from database.models import CostoFisso


def breakeven_numero_commesse(
    costi_fissi_totali: float,
    margine_contribuzione_medio: float,
) -> dict:
    """Break-even in number of jobs.

    BEP (units) = Total Fixed Costs / Average Contribution Margin per job
    """
    if margine_contribuzione_medio <= 0:
        return {
            "costi_fissi_totali": costi_fissi_totali,
            "margine_contribuzione_medio": margine_contribuzione_medio,
            "bep_commesse": None,
            "warning": "Il margine di contribuzione medio è ≤ 0: non si raggiunge il pareggio.",
        }

    bep_unita = round(costi_fissi_totali / margine_contribuzione_medio, 1)
    return {
        "costi_fissi_totali": costi_fissi_totali,
        "margine_contribuzione_medio": margine_contribuzione_medio,
        "bep_commesse": int(bep_unita) if bep_unita.is_integer() else bep_unita,
    }


def breakeven_fatturato(
    costi_fissi_totali: float,
    margine_contribuzione_pct: float,  # e.g. 0.35 = 35%
) -> dict:
    """Break-even in revenue (EUR).

    BEP (€) = Total Fixed Costs / Contribution Margin Ratio
    """
    if margine_contribuzione_pct <= 0:
        return {
            "costi_fissi_totali": costi_fissi_totali,
            "margine_contribuzione_pct": margine_contribuzione_pct,
            "bep_fatturato": None,
            "warning": "Il rapporto margine di contribuzione è ≤ 0: non si raggiunge il pareggio.",
        }

    bep_eur = round(costi_fissi_totali / margine_contribuzione_pct, 2)
    return {
        "costi_fissi_totali": costi_fissi_totali,
        "margine_contribuzione_pct": margine_contribuzione_pct,
        "bep_fatturato": bep_eur,
    }


def breakeven_analisi_completa(
    session: Session,
    margine_contribuzione_medio: float,
    margine_contribuzione_pct: float,
) -> dict:
    """Full break-even analysis combining units and revenue BEP."""
    costi_fissi = session.query(CostoFisso).filter(
        CostoFisso.categoria != "Ammortamenti"
    ).all()

    totale_cf_mensile = sum(cf.importo_mensile for cf in costi_fissi if cf.recurring)
    totale_cf_annuale = totale_cf_mensile * 12

    bep_unita = breakeven_numero_commesse(totale_cf_annuale, margine_contribuzione_medio)
    bep_eur = breakeven_fatturato(totale_cf_annuale, margine_contribuzione_pct)

    return {
        "costi_fissi_mensili": totale_cf_mensile,
        "costi_fissi_annuali": totale_cf_annuale,
        "margine_contribuzione_medio_unitario": margine_contribuzione_medio,
        "margine_contribuzione_pct": margine_contribuzione_pct,
        "bep_commesse_anno": bep_unita.get("bep_commesse"),
        "bep_fatturato_anno": bep_eur.get("bep_fatturato"),
        "bep_fatturato_mese": round(bep_eur.get("bep_fatturato", 0) / 12, 2) if bep_eur.get("bep_fatturato") else None,
    }


def margine_sicurezza(
    fatturato_attuale: float,
    bep_fatturato: float,
) -> dict:
    """Margin of safety: how much revenue can drop before reaching break-even."""
    if bep_fatturato is None or bep_fatturato <= 0:
        return {"margine_sicurezza_eur": None, "margine_sicurezza_pct": None, "giudizio": "N/D"}

    ms_eur = round(fatturato_attuale - bep_fatturato, 2)
    ms_pct = round((ms_eur / fatturato_attuale * 100), 2) if fatturato_attuale else 0.0
    return {
        "fatturato_attuale": fatturato_attuale,
        "bep_fatturato": bep_fatturato,
        "margine_sicurezza_eur": ms_eur,
        "margine_sicurezza_pct": ms_pct,
        "giudizio": (
            "Ampio margine" if ms_pct > 25
            else "Margine adeguato" if ms_pct > 15
            else "Margine ridotto" if ms_pct > 5
            else "⚠ Zona di rischio"
        ),
    }
