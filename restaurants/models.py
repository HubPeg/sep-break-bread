from django.conf import settings
from django.db import models

from groups.models import LunchGroup

class Restaurant(models.Model):
    class Cuisine(models.TextChoices):
        ITALIAN = 'italian', 'Italienisch'
        ASIAN = 'asian', 'Asiatisch'
        KEBAB = 'kebab', 'Kebab'
        BURGER = 'burger', 'Burger'
        SWISS = 'swiss', 'Schweizerisch'
        VEGETARIAN = 'vegetarian', 'Vegetarisch/Vegan'
        CANTEEN = 'canteen', 'Mensa/Kantine'
        SUPERMARKET = 'supermarket', 'Supermarkt'
        OTHER = 'other', 'Andere'

    group = models.ForeignKey(LunchGroup, on_delete=models.CASCADE, related_name='restaurants')
    name = models.CharField(max_length=250)
    cuisine = models.CharField(max_length=20, choices=Cuisine.choices, default=Cuisine.OTHER)
    walking_minutes = models.PositiveSmallIntegerField(null=True, blank=True)
    image = models.ImageField(upload_to='restaurants/', blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='created_restaurants',
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']
        constraints = [
            models.UniqueConstraint(fields=['group', 'name'], name='unique_restaurant_per_group')
        ]

    def __str__(self):
        return self.name