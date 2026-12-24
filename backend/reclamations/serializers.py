from django.utils import timezone
from rest_framework import serializers
from core.models import Note, Reclamation, PeriodeReclamation, Notification


class NoteSerializer(serializers.ModelSerializer):
    matiere = serializers.CharField(source='matiere.nom')
    code_matiere = serializers.CharField(source='matiere.code')
    module = serializers.CharField(source='matiere.module.nom')
    reclamation_statut = serializers.SerializerMethodField()

    class Meta:
        model = Note
        fields = ['id', 'module', 'code_matiere', 'matiere', 'type', 'valeur', 'reclamation_statut']

    def get_reclamation_statut(self, note):
        r = getattr(note, 'reclamation', None)
        return r.statut if r else None


class ReclamationSerializer(serializers.ModelSerializer):
    module = serializers.CharField(source='note.matiere.nom', read_only=True)
    type = serializers.CharField(source='note.type', read_only=True)
    etudiant = serializers.CharField(source='note.etudiant.matricule', read_only=True)
    note_actuelle = serializers.DecimalField(source='note.valeur', max_digits=4,
                                             decimal_places=2, read_only=True)

    class Meta:
        model = Reclamation
        fields = ['id', 'note', 'module', 'type', 'etudiant', 'note_actuelle',
                  'description', 'photo', 'statut', 'date_depot', 'date_traitement']
        read_only_fields = ['statut', 'date_depot', 'date_traitement']

    def validate_note(self, note):
        if note.etudiant_id != self.context['request'].user.etudiant.id:
            raise serializers.ValidationError("Cette note n'est pas la vôtre.")
        return note

    def validate_photo(self, photo):
        if photo and photo.size > 5 * 1024 * 1024:
            raise serializers.ValidationError("Photo trop lourde (5 Mo maximum).")
        return photo

    def validate(self, data):
        if data['note'].type.startswith('DEVOIR') and not data.get('photo'):
            raise serializers.ValidationError({'photo': "Une photo est exigée pour un devoir."})
        now = timezone.now()
        periode = (PeriodeReclamation.objects
                   .filter(date_debut__lte=now, date_fin__gte=now)
                   .order_by('-date_debut').first())
        if not periode:
            raise serializers.ValidationError("Aucune période de réclamation n'est ouverte.")
        data['periode'] = periode
        return data


class PeriodeSerializer(serializers.ModelSerializer):
    class Meta:
        model = PeriodeReclamation
        fields = ['id', 'date_debut', 'date_fin']

    def validate(self, data):
        if data['date_fin'] <= data['date_debut']:
            raise serializers.ValidationError("La date de fin doit être après la date de début.")
        return data


class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = ['id', 'message', 'lue', 'date_envoi']