from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import Utilisateur


@admin.register(Utilisateur)
class UtilisateurAdmin(UserAdmin):
    list_display = ("username", "get_full_name", "role", "matricule", "filiere")
    list_filter = ("role", "filiere")
    fieldsets = UserAdmin.fieldsets + (
        ("SupNum", {"fields": ("role", "matricule", "filiere")}),
    )
