from django.urls import path

from . import views

app_name = 'restaurants'
urlpatterns = [
    path('', views.restaurant_list, name='list'),
    path('new/', views.restaurant_form, name='create'),
    path('<int:restaurant_id>/edit/', views.restaurant_form, name='edit'),
    path('<int:restaurant_id>/delete/', views.restaurant_delete, name='delete'),
]
