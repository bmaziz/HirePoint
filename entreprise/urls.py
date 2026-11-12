from django.urls import path
from . import views

app_name = 'entreprise'

urlpatterns = [
    # Offres d'emploi (CRUD)
    path('offres/', views.mes_offres_view, name='mes_offres'),
    path('offres/creer/', views.offre_create_view, name='offre_create'),
    path('offres/<int:pk>/modifier/', views.offre_update_view, name='offre_update'),
    path('offres/<int:pk>/supprimer/', views.offre_delete_view, name='offre_delete'),

    # Candidatures reçues & Décisions
    path('candidatures/', views.candidatures_recues_view, name='candidatures_recues'),
    path('candidatures/<int:pk>/', views.candidature_detail_view, name='candidature_detail'),
    path('candidatures/<int:pk>/decision/', views.candidature_decision_view, name='candidature_decision'),
]

