from django.urls import path
from . import views

urlpatterns = [
    path('creer/', views.creer_offre_view, name='creer_offre'),
    path('mes-offres/', views.mes_offres_view, name='mes_offres'),
    path('modifier/<int:offre_id>/',views.modifier_offre_view,name='modifier_offre'),
    path('supprimer/<int:offre_id>/',views.supprimer_offre_view,name='supprimer_offre'),
    
]
