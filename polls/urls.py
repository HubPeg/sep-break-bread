from django.urls import path

from . import views

app_name = 'polls'

# Eingebunden unter groups/<group_id>/polls/ (siehe config/urls.py)
urlpatterns = [
    path('', views.poll_list, name='list'),
    path('new/', views.poll_create, name='create'),
    path('<int:pk>/', views.poll_detail, name='detail'),
    path('<int:pk>/vote/', views.poll_vote, name='vote'),
    path('<int:pk>/close/', views.poll_close, name='close'),
]