from django import forms
from django.utils import timezone

from .models import Poll

MIN_OPTIONS = 2


class PollForm(forms.ModelForm):
    class Meta:
        model = Poll
        fields = ['date', 'options']
        labels = {'date': 'Datum', 'options': 'Restaurants zur Auswahl'}
        widgets = {
            'date': forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'),
            'options': forms.CheckboxSelectMultiple,
        }

    def __init__(self, *args, group, **kwargs):
        super().__init__(*args, **kwargs)
        # Nur Restaurants der eigenen Gruppe stehen zur Auswahl.
        self.fields['options'].queryset = group.restaurants.all()

    def clean_date(self):
        date = self.cleaned_data['date']
        if date < timezone.localdate():
            raise forms.ValidationError('Das Datum darf nicht in der Vergangenheit liegen.')
        return date

    def clean_options(self):
        options = self.cleaned_data['options']
        if len(options) < MIN_OPTIONS:
            raise forms.ValidationError(f'Bitte mindestens {MIN_OPTIONS} Restaurants auswählen.')
        return options


class VoteForm(forms.Form):
    restaurant = forms.ModelChoiceField(
        label='Deine Wahl',
        queryset=None,
        widget=forms.RadioSelect,
        empty_label=None,
    )

    def __init__(self, *args, poll, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['restaurant'].queryset = poll.options.all()