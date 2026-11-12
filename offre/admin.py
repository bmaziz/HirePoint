from django.contrib import admin
from .models import Offre


@admin.register(Offre)
class OffreAdmin(admin.ModelAdmin):
    list_display = ('titre', 'entreprise', 'localisation', 'typeContrat', 'salaire', 'datePublication', 'statut')
    list_filter = ('typeContrat', 'statut', 'localisation')
    search_fields = ('titre', 'description', 'entreprise__nomEntreprise')
    filter_horizontal = ('competences',)
    actions = ['activer_offres', 'cloturer_offres']

    @admin.action(description="Activer les offres sélectionnées")
    def activer_offres(self, request, queryset):
        updated = queryset.update(statut='ACTIVE')
        self.message_user(request, f"{updated} offre(s) activée(s).")

    @admin.action(description="Clôturer les offres sélectionnées")
    def cloturer_offres(self, request, queryset):
        updated = queryset.update(statut='CLOTUREE')
        self.message_user(request, f"{updated} offre(s) clôturée(s).")
