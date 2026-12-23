"""
API du service de la scolarité — préfixe /api/scolarite/.

(La partie étudiant vit dans views_etudiant.py, pour éviter les conflits Git.)
"""
import csv
import io

from django.contrib.auth import get_user_model
from django.db.models import Count, Q
from rest_framework import viewsets
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.response import Response

from comptes.permissions import EstScolarite

from . import services
from .models import Matiere, Note, PeriodeReclamation, Reclamation
from .serializers import (
    EtudiantResumeSerializer, HistoriqueNoteSerializer, MatiereSerializer,
    ModificationNoteSerializer, NoteSerializer, PeriodeSerializer, PublicationSerializer,
    ReclamationSerializer, TraitementSerializer,
)

Utilisateur = get_user_model()
EN_ATTENTE = Reclamation.Statut.EN_ATTENTE


class ScolariteMixin:
    permission_classes = [EstScolarite]


# --- Référentiels ----------------------------------------------------------

class MatiereViewSet(ScolariteMixin, viewsets.ModelViewSet):
    serializer_class = MatiereSerializer

    def get_queryset(self):
        qs = Matiere.objects.annotate(nombre_notes=Count("notes"))
        if semestre := self.request.query_params.get("semestre"):
            qs = qs.filter(semestre=semestre)
        return qs

    def destroy(self, request, *args, **kwargs):
        if self.get_object().notes.exists():
            raise services.RegleMetierError(
                "Impossible de supprimer une matière qui possède des notes.", "matiere_utilisee"
            )
        return super().destroy(request, *args, **kwargs)


class EtudiantViewSet(ScolariteMixin, viewsets.ReadOnlyModelViewSet):
    serializer_class = EtudiantResumeSerializer

    def get_queryset(self):
        qs = Utilisateur.objects.filter(role=Utilisateur.Role.ETUDIANT)
        if q := self.request.query_params.get("q"):
            qs = qs.filter(
                Q(matricule__icontains=q) | Q(first_name__icontains=q) | Q(last_name__icontains=q)
            )
        return qs


# --- Notes -----------------------------------------------------------------

class NoteViewSet(ScolariteMixin, viewsets.ModelViewSet):
    serializer_class = NoteSerializer
    http_method_names = ["get", "post", "patch", "delete"]

    def get_queryset(self):
        qs = Note.objects.select_related("etudiant", "matiere").annotate(
            reclamations_en_attente=Count("reclamations", filter=Q(reclamations__statut=EN_ATTENTE))
        )
        p = self.request.query_params
        if semestre := p.get("semestre"):
            qs = qs.filter(matiere__semestre=semestre)
        if matiere := p.get("matiere"):
            qs = qs.filter(matiere_id=matiere)
        if statut := p.get("statut"):
            qs = qs.filter(statut=statut)
        if q := p.get("q"):
            qs = qs.filter(
                Q(etudiant__matricule__icontains=q)
                | Q(etudiant__first_name__icontains=q)
                | Q(etudiant__last_name__icontains=q)
                | Q(matiere__code__icontains=q)
            )
        return qs

    def partial_update(self, request, *args, **kwargs):
        """Modifier une note : seule la valeur change, et c'est historisé."""
        data = ModificationNoteSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        services.modifier_note(
            self.get_object(), data.validated_data["valeur"], request.user,
            commentaire=data.validated_data["commentaire"] or "Modification manuelle",
        )
        return Response(self.get_serializer(self.get_queryset().get(pk=kwargs["pk"])).data)

    def destroy(self, request, *args, **kwargs):
        note = self.get_object()
        if note.est_finale or note.reclamations.exists():
            raise services.RegleMetierError(
                "Une note finale ou déjà réclamée ne peut pas être supprimée.", "note_verrouillee"
            )
        return super().destroy(request, *args, **kwargs)

    @action(detail=True, methods=["get"])
    def historique(self, request, pk=None):
        note = self.get_object()
        return Response(HistoriqueNoteSerializer(note.historique.all(), many=True).data)

    @action(detail=False, methods=["post"], parser_classes=[MultiPartParser, FormParser])
    def importer(self, request):
        """Import CSV : colonnes ``matricule``, ``code_matiere``, ``note`` (séparateur , ou ;)."""
        fichier = request.FILES.get("fichier")
        if not fichier:
            raise services.RegleMetierError("Joignez un fichier CSV (champ « fichier »).", "fichier_absent")
        try:
            texte = fichier.read().decode("utf-8-sig")
        except UnicodeDecodeError:
            raise services.RegleMetierError("Le fichier doit être encodé en UTF-8.", "encodage")

        dialecte = csv.Sniffer().sniff(texte[:2048], delimiters=",;") if texte.strip() else csv.excel
        lecteur = csv.DictReader(io.StringIO(texte), dialect=dialecte)
        attendues = {"matricule", "code_matiere", "note"}
        colonnes = {c.strip().lower() for c in (lecteur.fieldnames or [])}
        if not attendues <= colonnes:
            raise services.RegleMetierError(
                f"Colonnes attendues : {', '.join(sorted(attendues))}.", "colonnes_invalides"
            )

        etudiants = {u.matricule: u for u in Utilisateur.objects.filter(role=Utilisateur.Role.ETUDIANT)}
        matieres = {m.code.upper(): m for m in Matiere.objects.all()}
        crees, modifiees, erreurs = 0, 0, []

        for ligne, brut in enumerate(lecteur, start=2):
            row = {(k or "").strip().lower(): (v or "").strip() for k, v in brut.items()}
            etudiant = etudiants.get(row["matricule"])
            matiere = matieres.get(row["code_matiere"].upper())
            if not etudiant:
                erreurs.append({"ligne": ligne, "erreur": f"Matricule inconnu : {row['matricule']}"})
                continue
            if not matiere:
                erreurs.append({"ligne": ligne, "erreur": f"Matière inconnue : {row['code_matiere']}"})
                continue
            try:
                valeur = services.valider_valeur(row["note"])
                note = Note.objects.filter(etudiant=etudiant, matiere=matiere).first()
                if note is None:
                    Note.objects.create(etudiant=etudiant, matiere=matiere, valeur=valeur)
                    crees += 1
                elif note.valeur != valeur:
                    services.modifier_note(note, valeur, request.user, commentaire="Import CSV")
                    modifiees += 1
            except services.RegleMetierError as e:
                erreurs.append({"ligne": ligne, "erreur": e.message})

        return Response({"crees": crees, "modifiees": modifiees, "erreurs": erreurs})

    @action(detail=False, methods=["post"])
    def publier(self, request):
        """Publier les notes finales (toutes, ou d'un semestre)."""
        data = PublicationSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        nombre = services.publier_notes_finales(
            request.user,
            semestre=data.validated_data.get("semestre") or None,
            forcer=data.validated_data["forcer"],
        )
        return Response({"publiees": nombre})


# --- Périodes de réclamation ----------------------------------------------

class PeriodeViewSet(ScolariteMixin, viewsets.ModelViewSet):
    serializer_class = PeriodeSerializer
    http_method_names = ["get", "post", "patch", "delete"]

    def get_queryset(self):
        return PeriodeReclamation.objects.annotate(
            nombre_reclamations=Count("reclamations"),
            en_attente=Count("reclamations", filter=Q(reclamations__statut=EN_ATTENTE)),
        )

    def perform_create(self, serializer):
        serializer.save(creee_par=self.request.user)

    def destroy(self, request, *args, **kwargs):
        periode = self.get_object()
        if periode.est_ouverte or periode.reclamations.exists():
            raise services.RegleMetierError(
                "Seule une période fermée et sans réclamation peut être supprimée.", "periode_utilisee"
            )
        return super().destroy(request, *args, **kwargs)

    def _reponse(self, pk):
        return Response(self.get_serializer(self.get_queryset().get(pk=pk)).data)

    @action(detail=True, methods=["post"])
    def ouvrir(self, request, pk=None):
        services.ouvrir_periode(self.get_object())
        return self._reponse(pk)

    @action(detail=True, methods=["post"])
    def fermer(self, request, pk=None):
        services.fermer_periode(self.get_object())
        return self._reponse(pk)


# --- Réclamations ----------------------------------------------------------

class ReclamationViewSet(ScolariteMixin, viewsets.ReadOnlyModelViewSet):
    serializer_class = ReclamationSerializer

    def get_queryset(self):
        qs = Reclamation.objects.select_related(
            "etudiant", "note__matiere", "note__etudiant", "periode", "traitee_par"
        )
        p = self.request.query_params
        if statut := p.get("statut"):
            if statut == "TRAITEE":
                qs = qs.exclude(statut=EN_ATTENTE)
            else:
                qs = qs.filter(statut=statut)
        if periode := p.get("periode"):
            qs = qs.filter(periode_id=periode)
        if semestre := p.get("semestre"):
            qs = qs.filter(note__matiere__semestre=semestre)
        if q := p.get("q"):
            qs = qs.filter(
                Q(etudiant__matricule__icontains=q)
                | Q(etudiant__first_name__icontains=q)
                | Q(etudiant__last_name__icontains=q)
                | Q(note__matiere__code__icontains=q)
                | Q(note__matiere__intitule__icontains=q)
            )
        return qs

    @action(detail=True, methods=["post"])
    def traiter(self, request, pk=None):
        data = TraitementSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        services.traiter_reclamation(self.get_object(), request.user, **data.validated_data)
        return Response(self.get_serializer(self.get_queryset().get(pk=pk)).data)


# --- Tableau de bord -------------------------------------------------------

@api_view(["GET"])
@permission_classes([EstScolarite])
def tableau_de_bord(request):
    reclamations = Reclamation.objects.aggregate(
        total=Count("id"),
        en_attente=Count("id", filter=Q(statut=EN_ATTENTE)),
        acceptees=Count("id", filter=Q(statut=Reclamation.Statut.ACCEPTEE)),
        rejetees=Count("id", filter=Q(statut=Reclamation.Statut.REJETEE)),
    )
    notes = Note.objects.aggregate(
        total=Count("id"),
        provisoires=Count("id", filter=Q(statut=Note.Statut.PROVISOIRE)),
        finales=Count("id", filter=Q(statut=Note.Statut.FINALE)),
    )
    par_matiere = (
        Matiere.objects.annotate(
            total=Count("notes__reclamations"),
            en_attente=Count("notes__reclamations", filter=Q(notes__reclamations__statut=EN_ATTENTE)),
        )
        .filter(total__gt=0)
        .order_by("-total")[:6]
        .values("id", "code", "intitule", "total", "en_attente")
    )
    periode = PeriodeReclamation.objects.filter(est_ouverte=True).annotate(
        nombre_reclamations=Count("reclamations"),
        en_attente=Count("reclamations", filter=Q(reclamations__statut=EN_ATTENTE)),
    ).first()
    recentes = Reclamation.objects.filter(statut=EN_ATTENTE).select_related(
        "etudiant", "note__matiere", "note__etudiant", "periode"
    )[:5]
    return Response({
        "etudiants": Utilisateur.objects.filter(role=Utilisateur.Role.ETUDIANT).count(),
        "matieres": Matiere.objects.count(),
        "notes": notes,
        "reclamations": reclamations,
        "par_matiere": list(par_matiere),
        "periode_active": PeriodeSerializer(periode).data if periode else None,
        "recentes": ReclamationSerializer(recentes, many=True).data,
    })
