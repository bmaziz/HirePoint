from django.urls import path
from . import api, views

app_name = 'recommandation'

urlpatterns = [
    path('', views.recommander_view, name='index'),
    path('api/recommander/', api.api_recommander_offres, name='api_recommander'),
]
