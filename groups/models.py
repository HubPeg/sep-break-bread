import secrets

from django.conf import settings
from django.db import models

# Ohne 0/O und 1/I, damit der Code beim Abtippen nicht verwechselt wird.
INVITE_CODE_ALPHABET = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789'
INVITE_CODE_LENGTH = 8


def generate_invite_code():
    """Erzeugt einen zufälligen Einladungscode, der noch von keiner Gruppe verwendet wird."""
    while True:
        code = ''.join(secrets.choice(INVITE_CODE_ALPHABET) for _ in range(INVITE_CODE_LENGTH))
        if not LunchGroup.objects.filter(invite_code=code).exists():
            return code


class LunchGroup(models.Model):
    name = models.CharField(max_length=250)
    image = models.ImageField(upload_to='groups/', blank=True)
    invite_code = models.CharField(unique=True, max_length=INVITE_CODE_LENGTH, editable=False)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='created_groups',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    members = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        through='Membership',
        related_name='lunch_groups',
    )

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.invite_code:
            self.invite_code = generate_invite_code()
        super().save(*args, **kwargs)


class Membership(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    group = models.ForeignKey(LunchGroup, on_delete=models.CASCADE)
    joined_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['user', 'group'], name='unique_membership')
        ]

    def __str__(self):
        return f'{self.user} in {self.group}'
