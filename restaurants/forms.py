from django import forms

from groups.forms import check_image_size

from .models import Restaurant

MAX_WALKING_MINUTES = 120


class RestaurantForm(forms.ModelForm):
    class Meta:
        model = Restaurant
        fields = ['name', 'cuisine', 'walking_minutes', 'image']
        labels = {
            'name': 'Name',
            'cuisine': 'Küche',
            'walking_minutes': 'Gehzeit in Minuten (optional)',
            'image': 'Bild (optional)',
        }
        widgets = {'walking_minutes': forms.NumberInput(attrs={'min': 0, 'max': MAX_WALKING_MINUTES})}

    def __init__(self, *args, group, **kwargs):
        super().__init__(*args, **kwargs)
        self.group = group

    def clean_name(self):
        name = self.cleaned_data['name'].strip()
        duplicates = Restaurant.objects.filter(group=self.group, name__iexact=name)
        if self.instance.pk:
            duplicates = duplicates.exclude(pk=self.instance.pk)
        if duplicates.exists():
            raise forms.ValidationError('Dieses Restaurant gibt es in der Gruppe bereits.')
        return name

    def clean_walking_minutes(self):
        # Der Browser begrenzt das Feld bereits, geprüft wird aber auf dem Server.
        minutes = self.cleaned_data.get('walking_minutes')
        if minutes is not None and minutes > MAX_WALKING_MINUTES:
            raise forms.ValidationError(f'Die Gehzeit darf höchstens {MAX_WALKING_MINUTES} Minuten betragen.')
        return minutes

    def clean_image(self):
        return check_image_size(self.cleaned_data.get('image'))