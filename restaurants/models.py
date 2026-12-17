from unicodedata import normalize

from django.conf import settings
from django.db import models


class Restaurant(models.Model):
    CUISINES = [
        (name, name) for name in (
            'Asiatisch', 'Indisch', 'Italienisch', 'Japanisch', 'Mediterran',
            'Mexikanisch', 'Schweizerisch', 'Thailändisch', 'Türkisch', 'Andere',
        )
    ]
    group = models.ForeignKey('groups.LunchGroup', on_delete=models.CASCADE, related_name='restaurants')
    name = models.CharField(max_length=200)
    name_key = models.TextField(editable=False)
    cuisine = models.CharField('Küche', max_length=50, choices=CUISINES)
    address = models.CharField('Adresse (optional)', max_length=250, blank=True)
    website = models.URLField('Website (optional)', blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name_key']
        constraints = [
            models.UniqueConstraint(fields=['group', 'name_key'], name='unique_restaurant_per_group'),
        ]

    @staticmethod
    def normalize_name(name):
        # SQLite vergleicht Umlaute mit iexact nicht zuverlässig.
        return normalize('NFC', name.strip().casefold())

    def save(self, *, update_fields=None, **kwargs):
        self.name_key = self.normalize_name(self.name)
        if update_fields and 'name' in update_fields:
            update_fields = set(update_fields)
            update_fields.add('name_key')
        super().save(update_fields=update_fields, **kwargs)

    def __str__(self):
        return self.name
