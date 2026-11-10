from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm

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
        # Platzhalter ergänzen die sichtbaren Formularbeschriftungen.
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
