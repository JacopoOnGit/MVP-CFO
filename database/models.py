"""SQLAlchemy ORM models for the MVP CFO application."""

from datetime import datetime, date

from sqlalchemy import (
    Column, Integer, String, Float, Date, DateTime, ForeignKey, Text, Boolean,
    Index, create_engine,
)
from sqlalchemy.orm import DeclarativeBase, relationship


class Base(DeclarativeBase):
    pass


# ---------------------------------------------------------------------------
# Master data tables
# ---------------------------------------------------------------------------

class Cliente(Base):
    __tablename__ = "clienti"

    id = Column(Integer, primary_key=True, autoincrement=True)
    nome = Column(String(200), nullable=False)
    partita_iva = Column(String(16), unique=True)
    indirizzo = Column(String(300))
    telefono = Column(String(50))
    email = Column(String(200))
    note = Column(Text)
    giorni_dilazione = Column(Integer, default=60)  # payment terms: average days clients take to pay
    created_at = Column(DateTime, default=datetime.utcnow)

    commesse = relationship("Commessa", back_populates="cliente")


Index("ix_clienti_partita_iva", Cliente.partita_iva)


class Fornitore(Base):
    __tablename__ = "fornitori"

    id = Column(Integer, primary_key=True, autoincrement=True)
    nome = Column(String(200), nullable=False)
    partita_iva = Column(String(16))
    categoria = Column(String(50), nullable=False)  # materie_prime, lavorazioni_esterne, servizi
    telefono = Column(String(50))
    email = Column(String(200))
    note = Column(Text)
    giorni_pagamento = Column(Integer, default=60)  # payment terms to suppliers

    materiali = relationship("Materiale", back_populates="fornitore")


Index("ix_fornitori_categoria", Fornitore.categoria)


class Materiale(Base):
    __tablename__ = "materiali"

    id = Column(Integer, primary_key=True, autoincrement=True)
    nome = Column(String(200), nullable=False)
    tipo = Column(String(50), nullable=False)  # acciaio, alluminio, lega, plastica, altro
    unita_misura = Column(String(20), nullable=False, default="kg")  # kg, metri, pezzi, litri
    costo_unitario = Column(Float, nullable=False, default=0.0)
    fornitore_id = Column(Integer, ForeignKey("fornitori.id"))
    spreco_percentuale_default = Column(Float, default=4.0)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    fornitore = relationship("Fornitore", back_populates="materiali")


Index("ix_materiali_fornitore_id", Materiale.fornitore_id)
Index("ix_materiali_tipo", Materiale.tipo)


class Macchinario(Base):
    __tablename__ = "macchinari"

    id = Column(Integer, primary_key=True, autoincrement=True)
    nome = Column(String(200), nullable=False)
    tipo_cnc = Column(String(50), nullable=False)  # tornio, fresa, centro_lavoro, etc.
    costo_acquisto = Column(Float, default=0.0)
    anni_ammortamento = Column(Integer, default=10)
    potenza_kw = Column(Float, default=10.0)
    costo_manutenzione_annuo = Column(Float, default=0.0)
    costo_utensili_annuo = Column(Float, default=0.0)
    ore_anno_stimate = Column(Integer, default=1800)
    tariffa_oraria_calcolata = Column(Float, default=0.0)

    def calcola_tariffa_oraria(self, costo_energia_kwh: float = 0.25) -> float:
        """Compute the hourly machine rate including amortisation, maintenance, tooling, and energy."""
        ammortamento_orario = (self.costo_acquisto / self.anni_ammortamento) / self.ore_anno_stimate
        manutenzione_oraria = self.costo_manutenzione_annuo / self.ore_anno_stimate
        utensili_oraria = self.costo_utensili_annuo / self.ore_anno_stimate
        energia_oraria = self.potenza_kw * costo_energia_kwh
        return round(ammortamento_orario + manutenzione_oraria + utensili_oraria + energia_oraria, 2)


class CostoFisso(Base):
    __tablename__ = "costi_fissi"

    id = Column(Integer, primary_key=True, autoincrement=True)
    descrizione = Column(String(300), nullable=False)
    categoria = Column(String(100), nullable=False)
    importo_mensile = Column(Float, nullable=False, default=0.0)
    data_inizio = Column(Date, default=date.today)
    data_fine = Column(Date, nullable=True)
    recurring = Column(Boolean, default=True)


Index("ix_costi_fissi_categoria", CostoFisso.categoria)
Index("ix_costi_fissi_recurring", CostoFisso.recurring)


class RisorsaUmana(Base):
    __tablename__ = "risorse_umane"

    id = Column(Integer, primary_key=True, autoincrement=True)
    nome = Column(String(200), nullable=False)
    ruolo = Column(String(50), nullable=False)  # operatore_cnc, programmatore, caporeparto, altro
    costo_orario_azienda = Column(Float, nullable=False, default=25.0)
    ore_lavorative_anno = Column(Integer, default=1760)


# ---------------------------------------------------------------------------
# Job order tables
# ---------------------------------------------------------------------------

class Commessa(Base):
    __tablename__ = "commesse"

    id = Column(Integer, primary_key=True, autoincrement=True)
    codice = Column(String(50), unique=True, nullable=False)
    cliente_id = Column(Integer, ForeignKey("clienti.id"), nullable=False)
    descrizione = Column(String(500))
    data_creazione = Column(Date, default=date.today)
    data_consegna_prevista = Column(Date)
    data_consegna_effettiva = Column(Date)
    stato = Column(String(30), default="Preventivo")  # Preventivo, Confermata, In lavorazione, Completata, Fatturata, Annullata
    ricavo_effettivo = Column(Float, default=0.0)
    markup_percentuale = Column(Float, default=0.25)
    note = Column(Text)

    cliente = relationship("Cliente", back_populates="commesse")
    righe = relationship("CommessaRiga", back_populates="commessa", cascade="all, delete-orphan")
    macchinari = relationship("CommessaMacchinario", back_populates="commessa", cascade="all, delete-orphan")
    manodopera = relationship("CommessaManodopera", back_populates="commessa", cascade="all, delete-orphan")


Index("ix_commesse_cliente_id", Commessa.cliente_id)
Index("ix_commesse_stato", Commessa.stato)
Index("ix_commesse_data_consegna_effettiva", Commessa.data_consegna_effettiva)
Index("ix_commesse_ricavo_effettivo", Commessa.ricavo_effettivo)
Index("ix_commesse_data_creazione", Commessa.data_creazione)


class CommessaRiga(Base):
    __tablename__ = "commessa_righe"

    id = Column(Integer, primary_key=True, autoincrement=True)
    commessa_id = Column(Integer, ForeignKey("commesse.id"), nullable=False)
    tipo_riga = Column(String(30), nullable=False)  # materiale, lavorazione_esterna, ora_macchina, manodopera
    descrizione = Column(String(300))
    quantita = Column(Float, default=1.0)
    unita_misura = Column(String(20), default="kg")
    costo_unitario = Column(Float, default=0.0)
    costo_totale = Column(Float, default=0.0)
    materiale_id = Column(Integer, ForeignKey("materiali.id"), nullable=True)
    macchinario_id = Column(Integer, ForeignKey("macchinari.id"), nullable=True)
    fornitore_id = Column(Integer, ForeignKey("fornitori.id"), nullable=True)

    commessa = relationship("Commessa", back_populates="righe")


Index("ix_commessa_righe_commessa_id", CommessaRiga.commessa_id)
Index("ix_commessa_righe_tipo_riga", CommessaRiga.tipo_riga)
Index("ix_commessa_righe_materiale_id", CommessaRiga.materiale_id)


class CommessaMacchinario(Base):
    __tablename__ = "commessa_macchinario"

    id = Column(Integer, primary_key=True, autoincrement=True)
    commessa_id = Column(Integer, ForeignKey("commesse.id"), nullable=False)
    macchinario_id = Column(Integer, ForeignKey("macchinari.id"), nullable=False)
    ore_stimate = Column(Float, default=0.0)
    ore_effettive = Column(Float, default=0.0)

    commessa = relationship("Commessa", back_populates="macchinari")
    macchinario = relationship("Macchinario")


Index("ix_commessa_macchinario_commessa_id", CommessaMacchinario.commessa_id)
Index("ix_commessa_macchinario_macchinario_id", CommessaMacchinario.macchinario_id)


class CommessaManodopera(Base):
    __tablename__ = "commessa_manodopera"

    id = Column(Integer, primary_key=True, autoincrement=True)
    commessa_id = Column(Integer, ForeignKey("commesse.id"), nullable=False)
    risorsa_id = Column(Integer, ForeignKey("risorse_umane.id"), nullable=False)
    ore_stimate = Column(Float, default=0.0)
    ore_effettive = Column(Float, default=0.0)

    commessa = relationship("Commessa", back_populates="manodopera")
    risorsa = relationship("RisorsaUmana")


Index("ix_commessa_manodopera_commessa_id", CommessaManodopera.commessa_id)
Index("ix_commessa_manodopera_risorsa_id", CommessaManodopera.risorsa_id)


# ---------------------------------------------------------------------------
# Budget table
# ---------------------------------------------------------------------------

class Budget(Base):
    __tablename__ = "budget"

    id = Column(Integer, primary_key=True, autoincrement=True)
    anno = Column(Integer, nullable=False)
    mese = Column(Integer, nullable=True)  # NULL = annuale, 1-12 = mensile
    voce = Column(String(200), nullable=False)
    categoria = Column(String(50), nullable=False)  # ricavi, materiali, lavorazioni_esterne, macchinari, manodopera, costi_fissi
    importo_budget = Column(Float, nullable=False, default=0.0)
    nota = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)


Index("ix_budget_anno_mese", Budget.anno, Budget.mese)
Index("ix_budget_categoria", Budget.categoria)
