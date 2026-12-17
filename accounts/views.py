from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.views import LoginView
from django.shortcuts import redirect, render

from .forms import LoginForm, SignUpForm

login_view = LoginView.as_view(form_class=LoginForm, redirect_authenticated_user=True)


def home(request):
    if request.user.is_authenticated:
        return redirect('groups:list')
    return login_view(request)


def signup(request):
    if request.user.is_authenticated:
        return redirect('groups:list')
    form = SignUpForm(request.POST if request.method == 'POST' else None)
    if request.method == 'POST' and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, f'Willkommen, {user.username}! Dein Konto wurde erstellt.')
        return redirect('groups:list')
    return render(request, 'accounts/signup.html', {'form': form})
