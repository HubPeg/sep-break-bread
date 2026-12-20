from django.urls import path

from . import views

app_name = 'restaurants'

# Eingebunden unter groups/<group_id>/restaurants/ (siehe config/urls.py)
urlpatterns = [
    path('', views.restaurant_list, name='list'),
    path('new/', views.restaurant_create, name='create'),
    path('<int:pk>/edit/', views.restaurant_edit, name='edit'),
    path('<int:pk>/delete/', views.restaurant_delete, name='delete'),
]