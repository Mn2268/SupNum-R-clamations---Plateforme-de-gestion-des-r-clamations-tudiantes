from django.urls import path
from . import views

urlpatterns = [
    path('notes/', views.NotesView.as_view()),
    path('reclamations/', views.ReclamationListCreateView.as_view()),
    path('reclamations/<int:pk>/', views.TraiterReclamationView.as_view()),
    path('periodes/', views.PeriodeView.as_view()),
    path('notifications/', views.NotificationsView.as_view()),
]