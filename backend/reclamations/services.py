"""
Règles métier, indépendantes des vues.

Les vues (étudiant comme scolarité) appellent ces fonctions plutôt que de
modifier les modèles directement, afin que les règles restent au même endroit.
Chaque fonction lève ``RegleMetierError`` quand une règle est violée.
"""
from decimal import Decimal, InvalidOperation

from django.db import IntegrityError, transaction
from django.utils import timezone

from .models import HistoriqueNote, Note, PeriodeReclamation, Reclamation


class RegleMetierError(Exception):
    def __init__(self, message, code="regle_metier", details=None):
        super().__init__(message)
        self.message = message
        self.code = code
        self.details = details or {}


def valider_valeur(valeur):
    try:
        valeur = Decimal(str(valeur).replace(",", ".")).quantize(Decimal("0.01"))
    except (InvalidOperation, ValueError):
        raise RegleMetierError("La note doit être un nombre.", "note_invalide")
    if not Decimal(0) <= valeur <= Decimal(20):
        raise RegleMetierError("La note doit être comprise entre 0 et 20.", "note_hors_bornes")
    return valeur


# --- Notes -----------------------------------------------------------------

@transaction.atomic
def modifier_note(note, nouvelle_valeur, par, reclamation=None, commentaire=""):
    """Change la valeur d'une note provisoire et l'enregistre dans l'historique."""
    note = Note.objects.select_for_update().get(pk=note.pk)
    if note.est_finale:
        raise RegleMetierError(
            "Cette note est déjà publiée comme finale : elle ne peut plus être modifiée.",
            "note_verrouillee",
        )
    nouvelle_valeur = valider_valeur(nouvelle_valeur)
    if nouvelle_valeur == note.valeur:
        return note
    HistoriqueNote.objects.create(
        note=note,
        ancienne_valeur=note.valeur,
        nouvelle_valeur=nouvelle_valeur,
        modifiee_par=par,
        reclamation=reclamation,
        commentaire=commentaire[:255],
    )
    note.valeur = nouvelle_valeur
    note.save(update_fields=["valeur", "modifiee_le"])
    return note


@transaction.atomic
def publier_notes_finales(par, semestre=None, forcer=False):
    """Passe les notes provisoires en finales (toutes, ou celles d'un semestre).

    Refusé si une période de réclamation est ouverte, ou s'il reste des
    réclamations en attente sur ces notes (sauf ``forcer=True``).
    """
    if PeriodeReclamation.active():
        raise RegleMetierError(
            "Fermez la période de réclamation avant de publier les notes finales.",
            "periode_ouverte",
        )
    notes = Note.objects.filter(statut=Note.Statut.PROVISOIRE)
    if semestre:
        notes = notes.filter(matiere__semestre=semestre)

    en_attente = Reclamation.objects.filter(
        note__in=notes, statut=Reclamation.Statut.EN_ATTENTE
    ).count()
    if en_attente and not forcer:
        raise RegleMetierError(
            f"{en_attente} réclamation(s) sont encore en attente sur ces notes.",
            "reclamations_en_attente",
            {"en_attente": en_attente},
        )
    nombre = notes.update(statut=Note.Statut.FINALE, publiee_le=timezone.now())
    return nombre


# --- Périodes --------------------------------------------------------------

@transaction.atomic
def ouvrir_periode(periode):
    deja = PeriodeReclamation.active()
    if deja and deja.pk != periode.pk:
        raise RegleMetierError(
            f"La période « {deja.libelle} » est déjà ouverte. Fermez-la d'abord.",
            "periode_deja_ouverte",
        )
    if periode.est_ouverte:
        return periode
    periode.est_ouverte = True
    periode.ouverte_le = timezone.now()
    periode.fermee_le = None
    try:
        periode.save(update_fields=["est_ouverte", "ouverte_le", "fermee_le"])
    except IntegrityError:
        raise RegleMetierError("Une autre période vient d'être ouverte.", "periode_deja_ouverte")
    return periode


def fermer_periode(periode):
    if not periode.est_ouverte:
        raise RegleMetierError("Cette période est déjà fermée.", "periode_fermee")
    periode.est_ouverte = False
    periode.fermee_le = timezone.now()
    periode.save(update_fields=["est_ouverte", "fermee_le"])
    return periode


# --- Réclamations ----------------------------------------------------------

@transaction.atomic
def deposer_reclamation(etudiant, note, motif):
    """Utilisé par la partie étudiant."""
    periode = PeriodeReclamation.active()
    if not periode:
        raise RegleMetierError("Aucune période de réclamation n'est ouverte.", "periode_fermee")
    if note.etudiant_id != etudiant.pk:
        raise RegleMetierError("Cette note ne vous appartient pas.", "note_etrangere")
    if note.est_finale:
        raise RegleMetierError("Cette note est déjà finale.", "note_verrouillee")
    if periode.semestre and note.matiere.semestre != periode.semestre:
        raise RegleMetierError(
            f"La période ouverte concerne uniquement le {periode.get_semestre_display()}.",
            "hors_semestre",
        )
    if not motif or not motif.strip():
        raise RegleMetierError("Le motif est obligatoire.", "motif_vide")
    if Reclamation.objects.filter(note=note, periode=periode).exists():
        raise RegleMetierError("Vous avez déjà réclamé cette note pour cette période.", "doublon")
    return Reclamation.objects.create(
        etudiant=etudiant, note=note, periode=periode, motif=motif.strip(), note_avant=note.valeur
    )


@transaction.atomic
def traiter_reclamation(reclamation, par, decision, reponse="", nouvelle_valeur=None):
    """Marque une réclamation comme traitée.

    ``decision`` vaut ``ACCEPTEE`` (la note est modifiée vers ``nouvelle_valeur``)
    ou ``REJETEE`` (la note reste inchangée, une réponse est exigée).
    """
    reclamation = Reclamation.objects.select_for_update().select_related("note").get(
        pk=reclamation.pk
    )
    if reclamation.est_traitee:
        raise RegleMetierError("Cette réclamation a déjà été traitée.", "deja_traitee")

    reponse = (reponse or "").strip()
    if decision == Reclamation.Statut.ACCEPTEE:
        if nouvelle_valeur in (None, ""):
            raise RegleMetierError("Indiquez la nouvelle note.", "nouvelle_note_requise")
        note = modifier_note(
            reclamation.note, nouvelle_valeur, par, reclamation=reclamation,
            commentaire=f"Réclamation #{reclamation.pk}",
        )
        reclamation.note_apres = note.valeur
    elif decision == Reclamation.Statut.REJETEE:
        if not reponse:
            raise RegleMetierError("Expliquez à l'étudiant pourquoi la réclamation est rejetée.",
                                   "reponse_requise")
        reclamation.note_apres = reclamation.note.valeur
    else:
        raise RegleMetierError("Décision inconnue.", "decision_invalide")

    reclamation.statut = decision
    reclamation.reponse = reponse
    reclamation.traitee_par = par
    reclamation.traitee_le = timezone.now()
    reclamation.save()
    return reclamation
