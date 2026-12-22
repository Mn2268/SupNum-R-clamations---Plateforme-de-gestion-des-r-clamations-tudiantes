from django.contrib import admin
from .models import (Etudiant, Scolarite, Module, Note, PeriodeReclamation,
                    Reclamation, Historique, Notification)

for m in (Etudiant, Scolarite, Module, Note, PeriodeReclamation,
          Reclamation, Historique, Notification):
    admin.site.register(m)