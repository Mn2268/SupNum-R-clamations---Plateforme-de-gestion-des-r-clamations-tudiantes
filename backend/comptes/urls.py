from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView
from . import gestion, views

urlpatterns = [
    path('login/', views.LoginView.as_view()),
    path('token/refresh/', TokenRefreshView.as_view()),
    path('moi/', views.MoiView.as_view()),
    path('changer-mot-de-passe/', views.ChangerMotDePasseView.as_view()),
    path('periodes/fermer/', gestion.FermerPeriodeView.as_view()),
    path('etudiants/', gestion.EtudiantsView.as_view()),
    path('saisie-note/', gestion.NoteCreationView.as_view()),
]
