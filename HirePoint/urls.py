from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('admin/', admin.site.urls),
    path('formateur/', include('formateur.urls')),
    path('candidat/', include('candidat.urls')),
    path('entreprise/', include('entreprise.urls')),
    path('offres/', include('offre.urls')),
    path('formations/', include('formation.urls')),
    path('notifications/', include('notification.urls')),
    path('recommandation/', include('recommandation.urls')),
    path('', include('user.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
