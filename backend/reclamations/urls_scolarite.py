from django.urls import path
from rest_framework.routers import DefaultRouter

from comptes.views import CompteScolariteViewSet

from . import views_scolarite as v

router = DefaultRouter()
router.register("matieres", v.MatiereViewSet, basename="sco-matiere")
router.register("etudiants", v.EtudiantViewSet, basename="sco-etudiant")
router.register("notes", v.NoteViewSet, basename="sco-note")
router.register("periodes", v.PeriodeViewSet, basename="sco-periode")
router.register("comptes", CompteScolariteViewSet, basename="sco-compte")
router.register("reclamations", v.ReclamationViewSet, basename="sco-reclamation")

urlpatterns = [
    path("tableau-de-bord/", v.tableau_de_bord, name="sco-tableau-de-bord"),
    *router.urls,
]
