"""
URL-Konfiguration von Break Bread.

Jede App verwaltet ihre eigenen Adressen in ihrer urls.py. Restaurants und
Abstimmungen gehören immer zu einer Gruppe und liegen deshalb unter
groups/<group_id>/.
"""
from django.conf import settings
from django.conf.urls.static import static
from django.urls import include, path

urlpatterns = [
    path('', include('accounts.urls')),
    path('groups/', include('groups.urls')),
    path('groups/<int:group_id>/restaurants/', include('restaurants.urls')),
    path('groups/<int:group_id>/polls/', include('polls.urls')),
]

# Hochgeladene Bilder im Entwicklungsserver ausliefern
urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)