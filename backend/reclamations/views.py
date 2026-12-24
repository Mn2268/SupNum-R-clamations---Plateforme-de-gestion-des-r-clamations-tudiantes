from decimal import Decimal, InvalidOperation
from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from core.models import Note, Reclamation, PeriodeReclamation, Notification, Historique
from .permissions import EstEtudiant, EstScolarite
from .serializers import (NoteSerializer, ReclamationSerializer,
                          PeriodeSerializer, NotificationSerializer)


class NotesView(generics.ListAPIView):
    serializer_class = NoteSerializer
    permission_classes = [IsAuthenticated, EstEtudiant]

    def get_queryset(self):
        return (Note.objects.filter(etudiant=self.request.user.etudiant)
                .select_related('matiere__module').order_by('matiere__module__nom', 'matiere__code', 'type'))


class ReclamationListCreateView(generics.ListCreateAPIView):
    serializer_class = ReclamationSerializer

    def get_permissions(self):
        if self.request.method == 'POST':
            return [IsAuthenticated(), EstEtudiant()]
        return [IsAuthenticated()]

    def get_queryset(self):
        u = self.request.user
        qs = (Reclamation.objects.select_related('note__matiere', 'note__etudiant')
              .order_by('-date_depot'))
        if hasattr(u, 'scolarite'):
            statut = self.request.query_params.get('statut')
            return qs.filter(statut=statut) if statut else qs
        if hasattr(u, 'etudiant'):
            return qs.filter(note__etudiant=u.etudiant)
        return qs.none()

    def perform_create(self, serializer):
        rec = serializer.save()
        Notification.objects.create(
            etudiant=rec.note.etudiant,
            message=f"Votre réclamation ({rec.note.matiere.nom}) a bien été reçue.")


class TraiterReclamationView(APIView):
    permission_classes = [IsAuthenticated, EstScolarite]

    @transaction.atomic
    def patch(self, request, pk):
        rec = get_object_or_404(
            Reclamation.objects.select_related('note__matiere', 'note__etudiant'), pk=pk)
        if rec.statut == 'TRAITEE':
            return Response({'detail': "Réclamation déjà traitée."}, status=400)

        note = rec.note
        ancienne = note.valeur
        nouvelle = request.data.get('nouvelle_note')
        if nouvelle not in (None, ''):
            try:
                nouvelle = Decimal(str(nouvelle)).quantize(Decimal('0.01'))
            except InvalidOperation:
                return Response({'nouvelle_note': "Valeur invalide."}, status=400)
            if not (0 <= nouvelle <= 20):
                return Response({'nouvelle_note': "La note doit être entre 0 et 20."}, status=400)
            if nouvelle != ancienne:
                Historique.objects.create(reclamation=rec, scolarite=request.user.scolarite,
                                          ancienne_note=ancienne, nouvelle_note=nouvelle)
                note.valeur = nouvelle
                note.save()

        rec.statut = 'TRAITEE'
        rec.date_traitement = timezone.now()
        rec.save()

        if note.valeur != ancienne:
            msg = (f"Votre réclamation ({note.matiere.nom}) est traitée : "
                   f"la note passe de {ancienne} à {note.valeur}.")
        else:
            msg = f"Votre réclamation ({note.matiere.nom}) est traitée : la note est inchangée."
        Notification.objects.create(etudiant=note.etudiant, message=msg)
        return Response(ReclamationSerializer(rec, context={'request': request}).data)


class PeriodeView(APIView):
    def get_permissions(self):
        if self.request.method == 'POST':
            return [IsAuthenticated(), EstScolarite()]
        return [IsAuthenticated()]

    def get(self, request):
        now = timezone.now()
        p = (PeriodeReclamation.objects.filter(date_debut__lte=now, date_fin__gte=now)
             .order_by('-date_debut').first())
        if not p:
            return Response({'ouverte': False})
        return Response({'ouverte': True, 'date_debut': p.date_debut, 'date_fin': p.date_fin})

    def post(self, request):
        s = PeriodeSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        s.save()
        return Response(s.data, status=201)


class NotificationsView(generics.ListAPIView):
    serializer_class = NotificationSerializer
    permission_classes = [IsAuthenticated, EstEtudiant]

    def get_queryset(self):
        return (Notification.objects.filter(etudiant=self.request.user.etudiant)
                .order_by('-date_envoi'))