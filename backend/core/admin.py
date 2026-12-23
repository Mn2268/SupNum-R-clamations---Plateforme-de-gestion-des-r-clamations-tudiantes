from django.contrib import admin
from .models import (Etudiant, Scolarite, Module, Matiere, Note, PeriodeReclamation,
                        Reclamation, Historique, Notification)

for m in (Etudiant, Scolarite, Module, Matiere, Note, PeriodeReclamation,
            Reclamation, Historique, Notification):
    admin.site.register(m)