"""Payment cycle analysis — DSO, DPO, Cash Conversion Cycle, Working Capital."""

from datetime import date, timedelta
from typing import Optional

from sqlalchemy.orm import Session

from database.models import Cliente, Fornitore, Commessa, CommessaRiga, CostoFisso


def calcola_dso(session: Session) -> dict:
    """Days Sales Outstanding — average days clients take to pay.

    Uses clienti.giorni_dilazione weighted by ricavo_effettivo.
    For completed/fatturate commesse, estimates actual collection time.
    """
    clienti = session.query(Cliente).all()
    commesse = (
        session.query(Commessa)
        .filter(Commessa.ricavo_effettivo > 0)
        .all()
    )

    if not commesse:
        return {"dso_medio_giorni": 0, "warning": "Nessuna commessa con ricavi."}

    # Weighted average DSO by revenue
    dso_totale = 0.0
    ricavi_tot = 0.0
    dettaglio_clienti = []

    for c in commesse:
        if c.cliente:
            giorni = c.cliente.giorni_dilazione or 60
            ricavo = c.ricavo_effettivo or 0.0
            dso_totale += giorni * ricavo
            ricavi_tot += ricavo

    dso_medio = round(dso_totale / ricavi_tot, 1) if ricavi_tot else 0.0

    # Per-client breakdown
    by_cliente = {}
    for c in commesse:
        if c.cliente:
            nome = c.cliente.nome
            if nome not in by_cliente:
                by_cliente[nome] = {"ricavi": 0.0, "giorni": c.cliente.giorni_dilazione or 60}
            by_cliente[nome]["ricavi"] += c.ricavo_effettivo or 0.0

    for nome, data in sorted(by_cliente.items(), key=lambda x: x[1]["ricavi"], reverse=True):
        dettaglio_clienti.append({
            "cliente": nome,
            "ricavi": round(data["ricavi"], 2),
            "giorni_dilazione": data["giorni"],
            "pct_ricavi": round(data["ricavi"] / ricavi_tot * 100, 1) if ricavi_tot else 0,
        })

    # Risk assessment
    if dso_medio > 90:
        livello_rischio = "🔴"
        raccomandazione = f"DSO molto alto ({dso_medio}gg). Negozia termini di pagamento più brevi o offri sconto per pagamento anticipato."
    elif dso_medio > 60:
        livello_rischio = "🟡"
        raccomandazione = f"DSO elevato ({dso_medio}gg). Monitora incassi e valuta factoring per i clienti più lenti."
    else:
        livello_rischio = "🟢"
        raccomandazione = f"DSO nella norma ({dso_medio}gg). Continua così."

    return {
        "dso_medio_giorni": dso_medio,
        "livello_rischio": livello_rischio,
        "raccomandazione": raccomandazione,
        "fatturato_totale": round(ricavi_tot, 2),
        "dettaglio_clienti": dettaglio_clienti[:5],
    }


def calcola_dpo(session: Session) -> dict:
    """Days Payable Outstanding — average days the company takes to pay suppliers.

    Uses fornitori.giorni_pagamento weighted by cost of materials/external processing.
    """
    fornitori = session.query(Fornitore).all()
    righe = (
        session.query(CommessaRiga)
        .filter(CommessaRiga.fornitore_id.isnot(None), CommessaRiga.costo_totale > 0)
        .all()
    )

    if not fornitori:
        return {"dpo_medio_giorni": 0, "warning": "Nessun fornitore registrato."}

    fornitore_map = {f.id: f for f in fornitori}

    dpo_totale = 0.0
    costi_tot = 0.0
    dettaglio_fornitori = {}

    for r in righe:
        if r.fornitore_id and r.fornitore_id in fornitore_map:
            f = fornitore_map[r.fornitore_id]
            giorni = f.giorni_pagamento or 60
            costo = r.costo_totale or 0.0
            dpo_totale += giorni * costo
            costi_tot += costo

            nome = f.nome
            if nome not in dettaglio_fornitori:
                dettaglio_fornitori[nome] = {"costi": 0.0, "giorni": giorni}
            dettaglio_fornitori[nome]["costi"] += costo

    dpo_medio = round(dpo_totale / costi_tot, 1) if costi_tot else 0.0

    dettaglio = []
    for nome, data in sorted(dettaglio_fornitori.items(), key=lambda x: x[1]["costi"], reverse=True):
        dettaglio.append({
            "fornitore": nome,
            "costi": round(data["costi"], 2),
            "giorni_pagamento": data["giorni"],
            "pct_costi": round(data["costi"] / costi_tot * 100, 1) if costi_tot else 0,
        })

    # Risk assessment
    if dpo_medio < 30:
        livello_rischio = "🟡"
        raccomandazione = f"DPO basso ({dpo_medio}gg). Stai pagando i fornitori molto velocemente. Valuta di allungare a 60gg per migliorare la cassa."
    elif dpo_medio > 90:
        livello_rischio = "🟡"
        raccomandazione = f"DPO alto ({dpo_medio}gg). Buono per la cassa ma rischi di deteriorare rapporti coi fornitori."
    else:
        livello_rischio = "🟢"
        raccomandazione = f"DPO bilanciato ({dpo_medio}gg). Buon equilibrio cassa-fornitori."

    return {
        "dpo_medio_giorni": dpo_medio,
        "livello_rischio": livello_rischio,
        "raccomandazione": raccomandazione,
        "costi_fornitori_totali": round(costi_tot, 2),
        "dettaglio_fornitori": dettaglio[:5],
    }


def calcola_cash_conversion_cycle(session: Session) -> dict:
    """Cash Conversion Cycle = DSO - DPO.

    CCC positivo = l'azienda finanzia i clienti (capitale circolante bloccato)
    CCC negativo = i fornitori finanziano l'azienda (situazione ideale)
    """
    dso_data = calcola_dso(session)
    dpo_data = calcola_dpo(session)

    dso = dso_data.get("dso_medio_giorni", 0)
    dpo = dpo_data.get("dpo_medio_giorni", 0)
    ccc = dso - dpo

    # Working capital = daily revenue * CCC
    ricavi_annuali = sum(c.ricavo_effettivo or 0.0 for c in
                         session.query(Commessa).filter(Commessa.ricavo_effettivo > 0).all())
    ricavo_giornaliero = ricavi_annuali / 365 if ricavi_annuali else 0
    fabbisogno_circolante = round(ricavo_giornaliero * ccc, 2) if ccc > 0 else 0.0

    if ccc > 60:
        livello = "🔴"
        giudizio = f"Ciclo di cassa molto lungo ({ccc}gg). L'azienda finanzia i clienti per oltre 2 mesi. Servono €{fabbisogno_circolante:,.0f} di capitale circolante."
    elif ccc > 30:
        livello = "🟡"
        giudizio = f"Ciclo di cassa lungo ({ccc}gg). Capitale circolante stimato: €{fabbisogno_circolante:,.0f}."
    elif ccc > 0:
        livello = "🟡"
        giudizio = f"Ciclo di cassa moderato ({ccc}gg). Gestibile."
    else:
        livello = "🟢"
        giudizio = f"Ciclo di cassa negativo ({ccc}gg). Ottimo: i fornitori finanziano l'operatività."

    return {
        "dso_giorni": dso,
        "dpo_giorni": dpo,
        "ccc_giorni": ccc,
        "ricavo_giornaliero": round(ricavo_giornaliero, 2),
        "fabbisogno_circolante": fabbisogno_circolante,
        "livello_rischio": livello,
        "giudizio": giudizio,
        "dso_rischio": dso_data.get("livello_rischio", ""),
        "dpo_rischio": dpo_data.get("livello_rischio", ""),
        "raccomandazioni": [
            dso_data.get("raccomandazione", ""),
            dpo_data.get("raccomandazione", ""),
        ],
    }
