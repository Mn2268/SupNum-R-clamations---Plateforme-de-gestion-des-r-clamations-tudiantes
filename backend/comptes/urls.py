from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView

from . import views

urlpatterns = [
    path("connexion/", views.ConnexionView.as_view(), name="connexion"),
    path("rafraichir/", TokenRefreshView.as_view(), name="rafraichir"),
    path("moi/", views.moi, name="moi"),
    path("definir-mot-de-passe/", views.definir_mot_de_passe, name="definir-mot-de-passe"),
]
