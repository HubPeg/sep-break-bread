from django import forms

from .models import Restaurant


class RestaurantForm(forms.ModelForm):
    class Meta:
        model = Restaurant
        fields = ['name', 'cuisine', 'address', 'website']

    def name_taken(self, name):
        restaurants = self.instance.group.restaurants.filter(name_key=Restaurant.normalize_name(name))
        if self.instance.pk:
            restaurants = restaurants.exclude(pk=self.instance.pk)
        return restaurants.exists()

    def clean_name(self):
        name = self.cleaned_data['name']
        if self.name_taken(name):
            raise forms.ValidationError('Diese Gruppe hat bereits ein Restaurant mit diesem Namen.')
        return name
