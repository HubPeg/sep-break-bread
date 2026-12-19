from django.contrib.auth import views as auth_views
from django.urls import path

from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('accounts/signup/', views.signup, name='signup'),
    path('accounts/login/', views.login_view, name='login'),
    path('accounts/password-recovery/', views.password_recovery, name='password_recovery'),
    path('accounts/profile/', views.profile, name='profile'),
    path('accounts/delete/', views.delete_account, name='delete_account'),
    path('accounts/logout/', auth_views.LogoutView.as_view(), name='logout'),
]