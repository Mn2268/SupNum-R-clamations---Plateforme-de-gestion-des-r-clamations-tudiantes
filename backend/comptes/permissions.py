"""
Permissions réutilisables par toute l'équipe :

    from comptes.permissions import EstEtudiant, EstScolarite, EstProprietaire
"""
from rest_framework.permissions import BasePermission


class EstEtudiant(BasePermission):
    message = "Accès réservé aux étudiants."

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated
                    and hasattr(request.user, 'etudiant'))


class EstScolarite(BasePermission):
    message = "Accès réservé à la scolarité."

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated
                    and hasattr(request.user, 'scolarite'))


class EstProprietaire(BasePermission):
    """L'étudiant n'accède qu'à ses propres données ; la scolarité accède à tout.
    L'objet doit avoir `etudiant` (Note, Notification) ou `note.etudiant` (Reclamation)."""

    message = "Vous ne pouvez accéder qu'à vos propres données."

    def has_object_permission(self, request, view, obj):
        user = request.user
        if hasattr(user, 'scolarite'):
            return True
        if not hasattr(user, 'etudiant'):
            return False
        etudiant = getattr(obj, 'etudiant', None)
        if etudiant is None and hasattr(obj, 'note'):
            etudiant = obj.note.etudiant
        return etudiant is not None and etudiant.pk == user.etudiant.pk
