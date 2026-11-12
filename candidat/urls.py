from django.urls import path
from . import views

app_name = 'candidat'

urlpatterns = [
    # Gestion du CV
    path('cv/', views.cv_manage_view, name='cv_manage'),

    # Diplômes
    path('diplomes/ajouter/', views.diplome_create_view, name='diplome_create'),
    path('diplomes/<int:pk>/supprimer/', views.diplome_delete_view, name='diplome_delete'),

    # Expériences
    path('experiences/ajouter/', views.experience_create_view, name='experience_create'),
    path('experiences/<int:pk>/supprimer/', views.experience_delete_view, name='experience_delete'),

    # Candidatures
    path('candidatures/', views.mes_candidatures_view, name='mes_candidatures'),
    path('candidatures/<int:pk>/annuler/', views.candidature_annuler_view, name='candidature_annuler'),

    # Formations & Certifications suivies
    path('formations/', views.mes_formations_view, name='mes_formations'),
    path('certifications/', views.mes_certifications_view, name='mes_certifications'),
]

