from django.conf import settings
from django.db import models

class RecoveryCode(models.Model):
    """Ein aktuell gültiger, gehashter Recovery-Code pro Benutzer."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='recovery_code',
    )
    code_hash = models.CharField(max_length=128)
    created_at = models.DateTimeField(auto_now_add=True)
    used_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f'Recovery-Code für {self.user}'