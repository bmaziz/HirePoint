from django.urls import path
from . import views

urlpatterns = [
    path('creer/', views.creer_offre_view, name='creer_offre'),
    path('mes-offres/', views.mes_offres_view, name='mes_offres'),
    
]
