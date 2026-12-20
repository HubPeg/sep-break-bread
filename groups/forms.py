from django import forms

from .models import INVITE_CODE_LENGTH, LunchGroup

MAX_IMAGE_MB = 5


def check_image_size(image):
    """Bilder grösser als MAX_IMAGE_MB ablehnen (wird von Gruppen und Restaurants genutzt)."""
    if image and hasattr(image, 'size') and image.size > MAX_IMAGE_MB * 1024 * 1024:
        raise forms.ValidationError(f'Das Bild darf höchstens {MAX_IMAGE_MB} MB gross sein.')
    return image


class LunchGroupForm(forms.ModelForm):
    class Meta:
        model = LunchGroup
        fields = ['name', 'image']
        labels = {'name': 'Name der Gruppe', 'image': 'Gruppenbild (optional)'}

    def clean_image(self):
        return check_image_size(self.cleaned_data.get('image'))


class JoinGroupForm(forms.Form):
    invite_code = forms.CharField(label='Einladungscode', max_length=INVITE_CODE_LENGTH)

    def clean_invite_code(self):
        code = self.cleaned_data['invite_code'].strip().upper()
        try:
            self.group = LunchGroup.objects.get(invite_code=code)
        except LunchGroup.DoesNotExist:
            raise forms.ValidationError('Zu diesem Einladungscode gibt es keine Gruppe.')
        return code