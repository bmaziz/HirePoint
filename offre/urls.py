from django.urls import path
from . import views

app_name = 'offre'

urlpatterns = [
    path('', views.offre_list_view, name='liste'),
    path('<int:pk>/', views.offre_detail_view, name='detail'),
    path('<int:pk>/postuler/', views.offre_postuler_view, name='postuler'),
]

