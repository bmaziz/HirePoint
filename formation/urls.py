from django.urls import path
from . import views

app_name = 'formation'

urlpatterns = [
    path('', views.formation_list_view, name='liste'),
    path('<int:pk>/', views.formation_detail_view, name='detail'),
    path('<int:pk>/inscrire/', views.formation_inscrire_view, name='inscrire'),
]

