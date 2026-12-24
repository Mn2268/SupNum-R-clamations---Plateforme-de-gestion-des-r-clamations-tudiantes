from django.urls import include, path
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenRefreshView
from . import views

router = DefaultRouter()
router.register('comptes/etudiants', views.EtudiantCompteViewSet, basename='compte-etudiant')

urlpatterns = [
    path('login/', views.LoginView.as_view()),
    path('logout/', views.LogoutView.as_view()),
    path('token/refresh/', TokenRefreshView.as_view()),
    path('moi/', views.MoiView.as_view()),
    path('changer-mot-de-passe/', views.ChangerMotDePasseView.as_view()),
    path('', include(router.urls)),
]
