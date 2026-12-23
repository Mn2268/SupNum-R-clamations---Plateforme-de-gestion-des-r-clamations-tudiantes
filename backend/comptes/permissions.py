from rest_framework.permissions import BasePermission


class EstScolarite(BasePermission):
    message = "Accès réservé au service de la scolarité."

    def has_permission(self, request, view):
        user = request.user
        return bool(user and user.is_authenticated and user.est_scolarite)


class EstEtudiant(BasePermission):
    message = "Accès réservé aux étudiants."

    def has_permission(self, request, view):
        user = request.user
        return bool(user and user.is_authenticated and user.est_etudiant)
