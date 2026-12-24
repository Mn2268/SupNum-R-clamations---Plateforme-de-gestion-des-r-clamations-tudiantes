from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.utils import timezone
from rest_framework.response import Response
from rest_framework.views import APIView

from core.models import Etudiant, Matiere, Note, PeriodeReclamation
from reclamations.permissions import EstScolarite
from rest_framework.permissions import IsAuthenticated


class BaseScolarite(APIView):
    permission_classes = [IsAuthenticated, EstScolarite]


class FermerPeriodeView(BaseScolarite):
    def post(self, request):
        now = timezone.now()
        PeriodeReclamation.objects.filter(date_fin__gte=now).update(date_fin=now)
        return Response({'detail': 'Période fermée.'})


class EtudiantsView(BaseScolarite):
    def get(self, request):
        return Response({
            'etudiants': list(Etudiant.objects.order_by('matricule')
                              .values('id', 'matricule', 'niveau', 'filiere')),
            'matieres': list(Matiere.objects.order_by('code')
                             .values('id', 'code', 'nom')),
        })

    def post(self, request):
        d = {k: str(request.data.get(k, '')).strip() for k in
             ('matricule', 'prenom', 'nom', 'email', 'nni', 'niveau', 'filiere')}
        if not all(d.values()):
            return Response({'detail': 'Tous les champs sont obligatoires.'}, status=400)
        if User.objects.filter(email__iexact=d['email']).exists():
            return Response({'detail': 'Cet e-mail est déjà utilisé.'}, status=400)
        try:
            with transaction.atomic():
                user = User.objects.create_user(
                    username=d['matricule'], password=d['nni'], email=d['email'],
                    first_name=d['prenom'], last_name=d['nom'])
                e = Etudiant(user=user, matricule=d['matricule'], nni=d['nni'],
                             niveau=d['niveau'], filiere=d['filiere'])
                e.full_clean()
                e.save()
        except (ValidationError, IntegrityError):
            return Response({'detail': 'Matricule ou NNI déjà utilisé, ou filière invalide.'},
                            status=400)
        return Response({'detail': 'Étudiant ajouté.'}, status=201)


class NoteCreationView(BaseScolarite):
    def post(self, request):
        try:
            e = Etudiant.objects.get(pk=request.data.get('etudiant'))
            m = Matiere.objects.select_related('module').get(pk=request.data.get('matiere'))
            if m.module.niveau != e.niveau or m.module.filiere not in ('', e.filiere):
                return Response({'detail': 'Cette matière n’est pas au programme de cet étudiant.'},
                                status=400)
            note = Note(etudiant=e, matiere=m, type=request.data.get('type'),
                        valeur=request.data.get('valeur'))
            note.full_clean()
            if not 0 <= note.valeur <= 20:
                return Response({'detail': 'La note doit être entre 0 et 20.'}, status=400)
            note.save()
        except (Etudiant.DoesNotExist, Matiere.DoesNotExist, ValidationError, ValueError):
            return Response({'detail': 'Saisie invalide, ou note déjà enregistrée.'}, status=400)
        return Response({'detail': 'Note enregistrée.'}, status=201)
