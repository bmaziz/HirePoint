from django.urls import path
from . import views

app_name = 'notification'

urlpatterns = [
    path('', views.notification_list_view, name='liste'),
    path('<int:pk>/marquer-lue/', views.notification_mark_read_view, name='marquer_lue'),
    path('tout-marquer-lu/', views.notification_mark_all_read_view, name='tout_marquer_lu'),
]

