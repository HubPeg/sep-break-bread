from django import forms
from .models import INVITE_CODE_LENGTH, LunchGroup


class LunchGroupForm(forms.ModelForm):
    class Meta:
        model = LunchGroup
        fields = ['name', 'image']
        labels = {'name': 'Name der Gruppe', 'image': 'Gruppenbild (optional)'}


class JoinGroupForm(forms.Form):
    invite_code = forms.CharField(label='Einladungscode', max_length=INVITE_CODE_LENGTH)

    def clean_invite_code(self):
        code = self.cleaned_data['invite_code'].strip().upper()
        try:
            self.group = LunchGroup.objects.get(invite_code=code)
        except LunchGroup.DoesNotExist:
            raise forms.ValidationError('Zu diesem Einladungscode gibt es keine Gruppe.')
        return code
