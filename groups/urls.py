from django.urls import path

from . import views

app_name = 'groups'

urlpatterns = [
    path('', views.group_list, name='list'),
    path('new/', views.group_create, name='create'),
    path('join/', views.group_join, name='join'),
    path('<int:group_id>/', views.group_detail, name='detail'),
    path('<int:group_id>/edit/', views.group_edit, name='edit'),
    path('<int:group_id>/leave/', views.group_leave, name='leave'),
]
