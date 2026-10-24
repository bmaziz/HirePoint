from django.urls import path
from . import views

urlpatterns = [
    path('creer/', views.creer_offre_view, name='creer_offre'),
    
]
