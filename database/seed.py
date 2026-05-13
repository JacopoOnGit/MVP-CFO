"""Seed the database with realistic demo data for an Italian CNC job shop.

Typical profile: a 10-person shop with 5 CNC machines doing conto-terzi work
for the automotive and industrial machinery sectors.
"""

from datetime import date

from sqlalchemy.orm import Session

from database.connection import engine, SessionLocal, get_session
from database.models import (
    Base, Cliente, Fornitore, Materiale, Macchinario, RisorsaUmana,
    CostoFisso, Commessa, CommessaRiga, CommessaMacchinario, CommessaManodopera,
)
from config import ENERGY_COST_PER_KWH


def seed_database(session: Session):
    """Populate the database with demo data."""

    # Prevent duplicate seeding
    if session.query(Cliente).count() > 0:
        return

    # -----------------------------------------------------------------------
    # Clienti
    # -----------------------------------------------------------------------
    clienti = [
        Cliente(nome="Meccanica Rossi Srl", partita_iva="IT01234567890", telefono="02 1234567", email="info@meccanicarossi.it", giorni_dilazione=90),
        Cliente(nome="Automotive Components Spa", partita_iva="IT09876543210", telefono="011 9876543", email="acquisti@autocomponents.it", giorni_dilazione=120),
        Cliente(nome="Macchine Industriali Verdi Srl", partita_iva="IT05678901234", telefono="051 4455667", email="info@miverdi.it", giorni_dilazione=60),
        Cliente(nome="Precision Parts Srl", partita_iva="IT03456789012", telefono="035 1122334", email="ordini@precisionparts.it", giorni_dilazione=30),
    ]
    session.add_all(clienti)

    # -----------------------------------------------------------------------
    # Fornitori
    # -----------------------------------------------------------------------
    fornitori = [
        Fornitore(nome="Acciai Speciali Spa", categoria="materie_prime", telefono="02 9988776", email="vendite@acciaispeciali.it", giorni_pagamento=30),
        Fornitore(nome="Alluminio Italia Srl", categoria="materie_prime", telefono="051 3322114", email="info@alluminioitalia.it", giorni_pagamento=30),
        Fornitore(nome="Trattamenti Termici Bologna", categoria="lavorazioni_esterne", telefono="051 5544332", email="info@ttbologna.it", giorni_pagamento=60),
        Fornitore(nome="Zincatura Moderna Srl", categoria="lavorazioni_esterne", telefono="030 9988776", email="info@zincaturamoderna.it", giorni_pagamento=60),
        Fornitore(nome="Utensileria Professionale", categoria="servizi", telefono="02 3344556", email="ordini@utensileriapro.it", giorni_pagamento=45),
    ]
    session.add_all(fornitori)
    session.flush()

    # -----------------------------------------------------------------------
    # Materiali
    # -----------------------------------------------------------------------
    materiali = [
        Materiale(nome="Acciaio C40 tondo Ø50", tipo="acciaio", unita_misura="kg", costo_unitario=2.80, fornitore_id=fornitori[0].id, spreco_percentuale_default=5.0),
        Materiale(nome="Acciaio 39NiCrMo3 tondo Ø80", tipo="acciaio", unita_misura="kg", costo_unitario=4.50, fornitore_id=fornitori[0].id, spreco_percentuale_default=6.0),
        Materiale(nome="Alluminio 7075 piatto 100x20", tipo="alluminio", unita_misura="kg", costo_unitario=12.00, fornitore_id=fornitori[1].id, spreco_percentuale_default=4.0),
        Materiale(nome="Alluminio 6061 tondo Ø30", tipo="alluminio", unita_misura="kg", costo_unitario=8.50, fornitore_id=fornitori[1].id, spreco_percentuale_default=4.0),
        Materiale(nome="Acciaio INOX 304 lamiera 2mm", tipo="acciaio", unita_misura="kg", costo_unitario=6.20, fornitore_id=fornitori[0].id, spreco_percentuale_default=8.0),
        Materiale(nome="Nylon PA6 piatto 50x10", tipo="plastica", unita_misura="kg", costo_unitario=7.50, fornitore_id=fornitori[1].id, spreco_percentuale_default=3.0),
    ]
    session.add_all(materiali)

    # -----------------------------------------------------------------------
    # Macchinari CNC
    # -----------------------------------------------------------------------
    macchinari = [
        Macchinario(
            nome="Tornio CNC Mori Seiki NLX2500",
            tipo_cnc="Tornio CNC",
            costo_acquisto=180000,
            anni_ammortamento=10,
            potenza_kw=18.5,
            costo_manutenzione_annuo=6000,
            costo_utensili_annuo=8000,
            ore_anno_stimate=2000,
        ),
        Macchinario(
            nome="Centro lavoro DMG DMU 50",
            tipo_cnc="Centro di lavoro",
            costo_acquisto=250000,
            anni_ammortamento=10,
            potenza_kw=25.0,
            costo_manutenzione_annuo=8000,
            costo_utensili_annuo=12000,
            ore_anno_stimate=1800,
        ),
        Macchinario(
            nome="Fresa CNC Haas VF-2",
            tipo_cnc="Fresa CNC",
            costo_acquisto=90000,
            anni_ammortamento=8,
            potenza_kw=15.0,
            costo_manutenzione_annuo=4000,
            costo_utensili_annuo=5000,
            ore_anno_stimate=1800,
        ),
        Macchinario(
            nome="Taglio laser Bystronic 3kW",
            tipo_cnc="Taglio laser",
            costo_acquisto=120000,
            anni_ammortamento=8,
            potenza_kw=12.0,
            costo_manutenzione_annuo=5000,
            costo_utensili_annuo=3000,
            ore_anno_stimate=1600,
        ),
        Macchinario(
            nome="Tornio CNC Doosan Lynx 2100",
            tipo_cnc="Tornio CNC",
            costo_acquisto=75000,
            anni_ammortamento=8,
            potenza_kw=11.0,
            costo_manutenzione_annuo=3500,
            costo_utensili_annuo=4500,
            ore_anno_stimate=1800,
        ),
    ]
    for m in macchinari:
        m.tariffa_oraria_calcolata = m.calcola_tariffa_oraria(ENERGY_COST_PER_KWH)
    session.add_all(macchinari)
    session.flush()

    # -----------------------------------------------------------------------
    # Risorse umane
    # -----------------------------------------------------------------------
    risorse = [
        RisorsaUmana(nome="Marco Bianchi", ruolo="operatore_cnc", costo_orario_azienda=28.00, ore_lavorative_anno=1760),
        RisorsaUmana(nome="Luca Verdi", ruolo="operatore_cnc", costo_orario_azienda=27.00, ore_lavorative_anno=1760),
        RisorsaUmana(nome="Andrea Neri", ruolo="operatore_cnc", costo_orario_azienda=26.00, ore_lavorative_anno=1760),
        RisorsaUmana(nome="Giuseppe Gialli", ruolo="programmatore", costo_orario_azienda=35.00, ore_lavorative_anno=1760),
        RisorsaUmana(nome="Roberto Blu", ruolo="caporeparto", costo_orario_azienda=38.00, ore_lavorative_anno=1760),
    ]
    session.add_all(risorse)
    session.flush()

    # -----------------------------------------------------------------------
    # Costi fissi mensili
    # -----------------------------------------------------------------------
    costi_fissi = [
        CostoFisso(descrizione="Affitto capannone 800mq", categoria="Affitto capannone", importo_mensile=4500.00, recurring=True),
        CostoFisso(descrizione="Stipendio impiegato amministrativo", categoria="Stipendi personale indiretto", importo_mensile=3200.00, recurring=True),
        CostoFisso(descrizione="Stipendio titolare / socio", categoria="Stipendi personale indiretto", importo_mensile=5000.00, recurring=True),
        CostoFisso(descrizione="Consulente del lavoro + commercialista", categoria="Consulenze (commercialista, legale)", importo_mensile=800.00, recurring=True),
        CostoFisso(descrizione="Assicurazione fabbricato e macchinari", categoria="Assicurazioni", importo_mensile=1200.00, recurring=True),
        CostoFisso(descrizione="Energia elettrica (utenze)", categoria="Utenze (luce, gas, acqua)", importo_mensile=2800.00, recurring=True),
        CostoFisso(descrizione="Manutenzione ordinaria macchinari", categoria="Manutenzione ordinaria", importo_mensile=1500.00, recurring=True),
        CostoFisso(descrizione="Licenze CAD/CAM (SolidCAM + SolidWorks)", categoria="Licenze software (CAD/CAM, ERP)", importo_mensile=600.00, recurring=True),
        CostoFisso(descrizione="Ammortamento macchinari CNC", categoria="Ammortamenti", importo_mensile=6200.00, recurring=True),
        CostoFisso(descrizione="Spese amministrative varie", categoria="Spese amministrative", importo_mensile=400.00, recurring=True),
        CostoFisso(descrizione="Spese commerciali / fiere", categoria="Spese commerciali / marketing", importo_mensile=500.00, recurring=True),
    ]
    session.add_all(costi_fissi)
    session.flush()

    # -----------------------------------------------------------------------
    # Commesse di esempio
    # -----------------------------------------------------------------------

    # Commessa 1: Preventivo — albero in acciaio
    c1 = Commessa(
        codice="COM-2025-001",
        cliente_id=clienti[0].id,
        descrizione="Albero motore Ø80 x 500mm in 39NiCrMo3 — lotto 50 pz",
        data_consegna_prevista=date(2025, 7, 15),
        stato="Preventivo",
        markup_percentuale=0.25,
    )
    session.add(c1)
    session.flush()

    # Material righe for commessa 1
    session.add(CommessaRiga(
        commessa_id=c1.id, tipo_riga="materiale",
        descrizione="39NiCrMo3 tondo Ø80 — 1200 kg", quantita=1200, unita_misura="kg",
        costo_unitario=4.50, costo_totale=5400.00, materiale_id=materiali[1].id,
    ))
    session.add(CommessaRiga(
        commessa_id=c1.id, tipo_riga="lavorazione_esterna",
        descrizione="Trattamento termico di tempra — 50 pz", quantita=50, unita_misura="pz",
        costo_unitario=18.00, costo_totale=900.00, fornitore_id=fornitori[2].id,
    ))
    # Machine hours
    session.add(CommessaMacchinario(commessa_id=c1.id, macchinario_id=macchinari[0].id, ore_stimate=35.0))
    session.add(CommessaMacchinario(commessa_id=c1.id, macchinario_id=macchinari[2].id, ore_stimate=12.0))
    # Labour
    session.add(CommessaManodopera(commessa_id=c1.id, risorsa_id=risorse[0].id, ore_stimate=30.0))
    session.add(CommessaManodopera(commessa_id=c1.id, risorsa_id=risorse[3].id, ore_stimate=8.0))

    # Commessa 2: In lavorazione — staffe alluminio
    c2 = Commessa(
        codice="COM-2025-002",
        cliente_id=clienti[1].id,
        descrizione="Staffa supporto motore in alluminio 7075 — lotto 200 pz",
        data_consegna_prevista=date(2025, 6, 30),
        stato="In lavorazione",
        ricavo_effettivo=18500.00,
        markup_percentuale=0.30,
    )
    session.add(c2)
    session.flush()

    session.add(CommessaRiga(
        commessa_id=c2.id, tipo_riga="materiale",
        descrizione="Alluminio 7075 piatto 100x20 — 450 kg", quantita=450, unita_misura="kg",
        costo_unitario=12.00, costo_totale=5400.00, materiale_id=materiali[2].id,
    ))
    session.add(CommessaRiga(
        commessa_id=c2.id, tipo_riga="lavorazione_esterna",
        descrizione="Anodizzazione — 200 pz", quantita=200, unita_misura="pz",
        costo_unitario=4.50, costo_totale=900.00, fornitore_id=fornitori[3].id,
    ))
    session.add(CommessaMacchinario(commessa_id=c2.id, macchinario_id=macchinari[1].id, ore_stimate=45.0, ore_effettive=40.0))
    session.add(CommessaManodopera(commessa_id=c2.id, risorsa_id=risorse[1].id, ore_stimate=35.0, ore_effettive=38.0))
    session.add(CommessaManodopera(commessa_id=c2.id, risorsa_id=risorse[3].id, ore_stimate=10.0, ore_effettive=9.0))

    # Commessa 3: Completata — flange acciaio
    c3 = Commessa(
        codice="COM-2025-003",
        cliente_id=clienti[2].id,
        descrizione="Flangia DN200 in C40 — lotto 100 pz",
        data_consegna_prevista=date(2025, 5, 15),
        data_consegna_effettiva=date(2025, 5, 14),
        stato="Fatturata",
        ricavo_effettivo=12500.00,
        markup_percentuale=0.20,
    )
    session.add(c3)
    session.flush()

    session.add(CommessaRiga(
        commessa_id=c3.id, tipo_riga="materiale",
        descrizione="Acciaio C40 tondo Ø50 — 800 kg", quantita=800, unita_misura="kg",
        costo_unitario=2.80, costo_totale=2240.00, materiale_id=materiali[0].id,
    ))
    session.add(CommessaMacchinario(commessa_id=c3.id, macchinario_id=macchinari[0].id, ore_stimate=20.0, ore_effettive=18.5))
    session.add(CommessaMacchinario(commessa_id=c3.id, macchinario_id=macchinari[4].id, ore_stimate=15.0, ore_effettive=16.0))
    session.add(CommessaManodopera(commessa_id=c3.id, risorsa_id=risorse[0].id, ore_stimate=18.0, ore_effettive=17.0))
    session.add(CommessaManodopera(commessa_id=c3.id, risorsa_id=risorse[4].id, ore_stimate=5.0, ore_effettive=4.5))

    # Commessa 4: Preventivo — lamiera taglio laser
    c4 = Commessa(
        codice="COM-2025-004",
        cliente_id=clienti[3].id,
        descrizione="Pannelli forati INOX 304 — lotto 500 pz",
        data_consegna_prevista=date(2025, 8, 1),
        stato="Preventivo",
        markup_percentuale=0.22,
    )
    session.add(c4)
    session.flush()

    session.add(CommessaRiga(
        commessa_id=c4.id, tipo_riga="materiale",
        descrizione="INOX 304 lamiera 2mm — 600 kg", quantita=600, unita_misura="kg",
        costo_unitario=6.20, costo_totale=3720.00, materiale_id=materiali[4].id,
    ))
    session.add(CommessaMacchinario(commessa_id=c4.id, macchinario_id=macchinari[3].id, ore_stimate=28.0))
    session.add(CommessaManodopera(commessa_id=c4.id, risorsa_id=risorse[2].id, ore_stimate=22.0))
    session.add(CommessaManodopera(commessa_id=c4.id, risorsa_id=risorse[3].id, ore_stimate=6.0))

    session.commit()

    # Generate budget for current year from historical data
    from services.budget import crea_budget_da_storico
    crea_budget_da_storico(session, date.today().year)


if __name__ == "__main__":
    with SessionLocal() as session:
        seed_database(session)
        print("Database seeded successfully.")
