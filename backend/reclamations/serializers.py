from rest_framework import serializers

from comptes.serializers import UtilisateurSerializer

from .models import HistoriqueNote, Matiere, Note, PeriodeReclamation, Reclamation


class MatiereSerializer(serializers.ModelSerializer):
    nombre_notes = serializers.IntegerField(read_only=True, required=False)

    class Meta:
        model = Matiere
        fields = ["id", "code", "intitule", "semestre", "credits", "nombre_notes"]


class EtudiantResumeSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    matricule = serializers.CharField()
    nom_complet = serializers.SerializerMethodField()
    filiere = serializers.CharField()

    def get_nom_complet(self, obj):
        return obj.get_full_name() or obj.username


class NoteSerializer(serializers.ModelSerializer):
    etudiant_detail = EtudiantResumeSerializer(source="etudiant", read_only=True)
    matiere_detail = MatiereSerializer(source="matiere", read_only=True)
    reclamations_en_attente = serializers.IntegerField(read_only=True, required=False)

    class Meta:
        model = Note
        fields = [
            "id", "etudiant", "matiere", "valeur", "statut", "publiee_le", "modifiee_le",
            "etudiant_detail", "matiere_detail", "reclamations_en_attente",
        ]
        read_only_fields = ["statut", "publiee_le", "modifiee_le"]

    def validate_etudiant(self, etudiant):
        if not etudiant.est_etudiant:
            raise serializers.ValidationError("Cet utilisateur n'est pas un étudiant.")
        return etudiant


class HistoriqueNoteSerializer(serializers.ModelSerializer):
    modifiee_par = serializers.StringRelatedField()

    class Meta:
        model = HistoriqueNote
        fields = [
            "id", "ancienne_valeur", "nouvelle_valeur", "modifiee_par",
            "reclamation", "commentaire", "modifiee_le",
        ]


class PeriodeSerializer(serializers.ModelSerializer):
    nombre_reclamations = serializers.IntegerField(read_only=True, required=False)
    en_attente = serializers.IntegerField(read_only=True, required=False)

    class Meta:
        model = PeriodeReclamation
        fields = [
            "id", "libelle", "semestre", "date_fin_prevue", "est_ouverte",
            "ouverte_le", "fermee_le", "creee_le", "nombre_reclamations", "en_attente",
        ]
        read_only_fields = ["est_ouverte", "ouverte_le", "fermee_le", "creee_le"]


class ReclamationSerializer(serializers.ModelSerializer):
    etudiant = EtudiantResumeSerializer(read_only=True)
    note = NoteSerializer(read_only=True)
    periode = serializers.StringRelatedField()
    traitee_par = serializers.StringRelatedField()
    statut_libelle = serializers.CharField(source="get_statut_display", read_only=True)

    class Meta:
        model = Reclamation
        fields = [
            "id", "etudiant", "note", "periode", "motif", "statut", "statut_libelle",
            "reponse", "note_avant", "note_apres", "traitee_par", "traitee_le", "creee_le",
        ]


class TraitementSerializer(serializers.Serializer):
    decision = serializers.ChoiceField(
        choices=[Reclamation.Statut.ACCEPTEE, Reclamation.Statut.REJETEE]
    )
    reponse = serializers.CharField(required=False, allow_blank=True, default="")
    nouvelle_valeur = serializers.DecimalField(
        max_digits=4, decimal_places=2, required=False, allow_null=True,
        min_value=0, max_value=20,
    )


class ModificationNoteSerializer(serializers.Serializer):
    valeur = serializers.DecimalField(max_digits=4, decimal_places=2, min_value=0, max_value=20)
    commentaire = serializers.CharField(required=False, allow_blank=True, default="")


class PublicationSerializer(serializers.Serializer):
    semestre = serializers.ChoiceField(
        choices=Matiere.Semestre.choices, required=False, allow_blank=True
    )
    forcer = serializers.BooleanField(default=False)


__all__ = [
    "MatiereSerializer", "NoteSerializer", "HistoriqueNoteSerializer", "PeriodeSerializer",
    "ReclamationSerializer", "TraitementSerializer", "ModificationNoteSerializer",
    "PublicationSerializer", "UtilisateurSerializer",
]
