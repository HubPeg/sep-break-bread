from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.contrib.auth.password_validation import validate_password

from .recovery import recovery_code_matches

User = get_user_model()


class LoginForm(AuthenticationForm):
    username = forms.CharField(
        label='Benutzername',
        widget=forms.TextInput(attrs={
            'autofocus': True,
            'autocomplete': 'username',
            'placeholder': 'Benutzername',
        }),
    )
    password = forms.CharField(
        label='Passwort',
        strip=False,
        widget=forms.PasswordInput(attrs={'autocomplete': 'current-password', 'placeholder': 'Passwort'}),
    )
    error_messages = {
        **AuthenticationForm.error_messages,
        'invalid_login': 'Benutzername oder Passwort ist falsch.',
    }


class SignUpForm(UserCreationForm):
    email = forms.EmailField(label='E-Mail', widget=forms.EmailInput(attrs={'autocomplete': 'email'}))

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ['username', 'email']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Platzhalter statt sichtbarer Beschriftung (Labels bleiben für Screenreader im HTML)
        placeholders = {
            'username': 'Benutzername',
            'email': 'E-Mail',
            'password1': 'Passwort',
            'password2': 'Passwort bestätigen',
        }
        for name, text in placeholders.items():
            self.fields[name].widget.attrs['placeholder'] = text
        self.fields['username'].help_text = ''
        self.fields['password1'].help_text = 'Mindestens 8 Zeichen, nicht nur Ziffern und kein zu einfaches Passwort.'
        self.fields['password2'].help_text = ''

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('Diese E-Mail-Adresse wird bereits verwendet.')
        return email


class ProfileForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'email']
        labels = {
            'first_name': 'Vorname',
            'last_name': 'Nachname',
            'email': 'E-Mail-Adresse',
        }
        widgets = {
            'first_name': forms.TextInput(attrs={'autocomplete': 'given-name'}),
            'last_name': forms.TextInput(attrs={'autocomplete': 'family-name'}),
            'email': forms.EmailInput(attrs={'autocomplete': 'email'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Wie bei der Registrierung Pflicht. Sonst könnten mehrere Konten die E-Mail leeren und
        # der Duplikat-Check unten würde die leeren Adressen als «bereits verwendet» melden.
        self.fields['email'].required = True

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        if User.objects.filter(email__iexact=email).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError('Diese E-Mail-Adresse wird bereits verwendet.')
        return email


class RecoveryResetForm(forms.Form):
    username = forms.CharField(
        label='Benutzername',
        widget=forms.TextInput(attrs={
            'autocomplete': 'username',
            'placeholder': 'Benutzername',
        }),
    )
    recovery_code = forms.CharField(
        label='Recovery-Code',
        widget=forms.TextInput(attrs={
            'autocomplete': 'one-time-code',
            'placeholder': 'XXXX-XXXX-XXXX-XXXX',
            'spellcheck': 'false',
        }),
    )
    new_password1 = forms.CharField(
        label='Neues Passwort',
        widget=forms.PasswordInput(attrs={
            'autocomplete': 'new-password',
            'placeholder': 'Neues Passwort',
        }),
    )
    new_password2 = forms.CharField(
        label='Neues Passwort bestätigen',
        widget=forms.PasswordInput(attrs={
            'autocomplete': 'new-password',
            'placeholder': 'Neues Passwort bestätigen',
        }),
    )

    def clean(self):
        cleaned_data = super().clean()
        username = cleaned_data.get('username', '')
        code = cleaned_data.get('recovery_code', '')
        password = cleaned_data.get('new_password1')
        password_confirmation = cleaned_data.get('new_password2')

        # Benutzername exakt wie beim Login (Djangos Standard, Gross-/Kleinschreibung zählt)
        user = User.objects.filter(username=username).first() if username else None

        recovery = None
        if user is not None:
            recovery = getattr(user, 'recovery_code', None)

        valid_code = recovery and recovery.used_at is None
        if valid_code:
            valid_code = recovery_code_matches(code, recovery.code_hash)
        if not valid_code:
            raise forms.ValidationError('Benutzername oder Recovery-Code ist ungültig.')

        if password and password_confirmation and password != password_confirmation:
            self.add_error('new_password2', 'Die Passwörter stimmen nicht überein.')
        if password:
            try:
                validate_password(password, user)
            except forms.ValidationError as error:
                self.add_error('new_password1', error)

        cleaned_data['user'] = user
        cleaned_data['recovery'] = recovery
        return cleaned_data


class DeleteAccountForm(forms.Form):
    password = forms.CharField(
        label='Aktuelles Passwort',
        strip=False,
        widget=forms.PasswordInput(attrs={'autocomplete': 'current-password'}),
    )
    username_confirmation = forms.CharField(
        label='Benutzername zur Bestätigung',
        widget=forms.TextInput(attrs={'autocomplete': 'off'}),
    )

    def __init__(self, user, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user
        self.fields['username_confirmation'].help_text = f"Gib «{user.username}» ein, um die Löschung zu bestätigen."

    def clean_password(self):
        password = self.cleaned_data['password']
        if not self.user.check_password(password):
            raise forms.ValidationError('Das aktuelle Passwort ist falsch.')
        return password

    def clean_username_confirmation(self):
        confirmation = self.cleaned_data['username_confirmation'].strip()
        if confirmation != self.user.username:
            raise forms.ValidationError('Der Benutzername stimmt nicht überein.')
        return confirmation