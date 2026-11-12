from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (
        ('Informations complémentaires', {'fields': ('role', 'dateInscription')}),
    )
    readonly_fields = ('dateInscription',)
    list_display = ('username', 'email', 'role', 'is_active', 'is_staff', 'dateInscription')
    list_filter = ('role', 'is_active', 'is_staff')
    actions = ['activer_comptes', 'desactiver_comptes']

    @admin.action(description="Activer les comptes sélectionnés")
    def activer_comptes(self, request, queryset):
        updated = queryset.update(is_active=True)
        self.message_user(request, f"{updated} compte(s) activé(s) avec succès.")

    @admin.action(description="Désactiver les comptes sélectionnés")
    def desactiver_comptes(self, request, queryset):
        updated = queryset.update(is_active=False)
        self.message_user(request, f"{updated} compte(s) désactivé(s) avec succès.")
