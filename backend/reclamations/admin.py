from django.contrib import admin

from .models import HistoriqueNote, Matiere, Note, PeriodeReclamation, Reclamation


@admin.register(Matiere)
class MatiereAdmin(admin.ModelAdmin):
    list_display = ("code", "intitule", "semestre", "credits")
    list_filter = ("semestre",)
    search_fields = ("code", "intitule")


@admin.register(Note)
class NoteAdmin(admin.ModelAdmin):
    list_display = ("etudiant", "matiere", "valeur", "statut")
    list_filter = ("statut", "matiere__semestre", "matiere")
    search_fields = ("etudiant__matricule", "etudiant__last_name")


@admin.register(PeriodeReclamation)
class PeriodeAdmin(admin.ModelAdmin):
    list_display = ("libelle", "semestre", "est_ouverte", "ouverte_le", "fermee_le")


@admin.register(Reclamation)
class ReclamationAdmin(admin.ModelAdmin):
    list_display = ("id", "etudiant", "note", "statut", "creee_le")
    list_filter = ("statut", "periode")


admin.site.register(HistoriqueNote)
