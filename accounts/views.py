from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.db import transaction
from django.db.models import Count
from django.shortcuts import redirect, render
from django.utils import timezone

from groups.models import LunchGroup
from polls.models import Vote

from .forms import DeleteAccountForm, LoginForm, ProfileForm, RecoveryResetForm, SignUpForm
from .models import RecoveryCode
from .recovery import issue_recovery_code


# Djangos Login-Seite mit eigenem Formular (Platzhalter, deutsche Fehlermeldung)
login_view = LoginView.as_view(form_class=LoginForm, redirect_authenticated_user=True)


def home(request):
    """Startseite: angemeldet weiter zu «Meine Gruppen», sonst direkt die Login-Seite."""
    if request.user.is_authenticated:
        return redirect('groups:list')
    return login_view(request)


def signup(request):
    if request.user.is_authenticated:
        return redirect('groups:list')
    form = SignUpForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, f'Willkommen, {user.username}! Dein Konto wurde erstellt.')
        request.session['new_recovery_code'] = issue_recovery_code(user)
        return redirect('profile')
    return render(request, 'accounts/signup.html', {'form': form})


@login_required
def profile(request):
    generated_code = request.session.pop('new_recovery_code', None)
    action = request.POST.get('action') if request.method == 'POST' else None
    profile_form = ProfileForm(
        instance=request.user,
        data=request.POST if action == 'profile' else None,
        prefix='profile',
    )
    if action == 'profile' and profile_form.is_valid():
        profile_form.save()
        messages.success(request, 'Deine persönlichen Angaben wurden gespeichert.')
        return redirect('profile')
    if action == 'recovery':
        generated_code = issue_recovery_code(request.user)
    has_code = RecoveryCode.objects.filter(user=request.user, used_at__isnull=True).exists()
    return render(request, 'accounts/profile.html', {
        'profile_form': profile_form,
        'generated_code': generated_code,
        'has_code': has_code,
    })


def password_recovery(request):
    if request.user.is_authenticated:
        return redirect('groups:list')
    form = RecoveryResetForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.cleaned_data['user']
        recovery = form.cleaned_data['recovery']
        with transaction.atomic():
            recovery = RecoveryCode.objects.select_for_update().get(pk=recovery.pk)
            user.set_password(form.cleaned_data['new_password1'])
            user.save(update_fields=['password'])
            recovery.used_at = timezone.now()
            recovery.save(update_fields=['used_at'])
        messages.success(request, 'Dein Passwort wurde zurückgesetzt. Du kannst dich jetzt anmelden.')
        return redirect('login')
    return render(request, 'accounts/password_recovery.html', {'form': form})


@login_required
def delete_account(request):
    form = DeleteAccountForm(request.user, request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = request.user
        with transaction.atomic():
            # Wie bei «Gruppe verlassen»: Gruppen, in denen der Benutzer das letzte Mitglied ist,
            # werden mitgelöscht (samt Restaurants und Abstimmungen), sonst bleiben sie herrenlos.
            # Erst die eigenen Gruppen bestimmen, dann zählen (sonst zählt Count nur die eigene Mitgliedschaft).
            own_group_ids = user.lunch_groups.values('pk')
            LunchGroup.objects.filter(pk__in=own_group_ids).annotate(
                member_count=Count('members', distinct=True),
            ).filter(member_count=1).delete()
            # Stimmen in offenen Abstimmungen löschen (die Person kommt nicht mehr mit).
            # Stimmen in geschlossenen Abstimmungen bleiben anonym erhalten (Vote.user = SET_NULL),
            # damit sich feststehende Ergebnisse nicht ändern.
            today = timezone.localdate()
            Vote.objects.filter(
                user=user, poll__closed_at__isnull=True, poll__date__gte=today,
            ).delete()
            user.delete()
        logout(request)
        messages.success(request, 'Dein Konto wurde gelöscht.')
        return redirect('home')
    return render(request, 'accounts/delete_account.html', {'form': form})