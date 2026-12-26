from django.conf import settings
from django.db import models
from django.db.models import Count, Q
from django.utils import timezone

from groups.models import LunchGroup
from restaurants.models import Restaurant


class Poll(models.Model):
    group = models.ForeignKey(LunchGroup, on_delete=models.CASCADE, related_name='polls')
    date = models.DateField()
    options = models.ManyToManyField(Restaurant, related_name='polls')
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='created_polls',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    # F4: Gesetzt, wenn die Abstimmung vorzeitig abgeschlossen wurde (sonst leer).
    closed_at = models.DateTimeField(null=True, blank=True)
    closed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='closed_polls',
    )

    class Meta:
        ordering = ['-date', '-created_at']

    def __str__(self):
        return f'{self.group}: {self.date:%d.%m.%Y}'

    def is_open(self):
        """Offen bis und mit dem Tag des Mittagessens, ausser sie wurde vorzeitig abgeschlossen (F4).

        Abstimmen (F3) und Abschliessen (F4) richten sich beide nach dieser Methode.
        """
        return self.closed_at is None and self.date >= timezone.localdate()

    def closed_early(self):
        return self.closed_at is not None

    def can_be_closed_by(self, user):
        """Der Ersteller darf vorzeitig abschliessen. Fehlt er (Konto gelöscht) oder ist er
        kein Mitglied der Gruppe mehr, dürfen alle Mitglieder abschliessen."""
        if not self.is_open():
            return False
        creator = self.created_by
        if creator is None or not self.group.members.filter(pk=creator.pk).exists():
            return True
        return creator == user

    def results(self):
        """Alle Restaurants der Abstimmung mit Anzahl Stimmen, meiste Stimmen zuerst."""
        return self.options.annotate(
            num_votes=Count('votes', filter=Q(votes__poll=self))
        ).order_by('-num_votes', 'name')

    def winners(self):
        """Restaurant(s) mit den meisten Stimmen. Bei Gleichstand mehrere, ohne Stimmen keines."""
        results = list(self.results())
        if not results or results[0].num_votes == 0:
            return []
        top = results[0].num_votes
        return [r for r in results if r.num_votes == top]


class Vote(models.Model):
    poll = models.ForeignKey(Poll, on_delete=models.CASCADE, related_name='votes')
    # SET_NULL: Löscht jemand sein Konto, bleibt die Stimme anonym erhalten,
    # damit sich das Ergebnis geschlossener Abstimmungen nicht nachträglich ändert.
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='votes',
    )
    restaurant = models.ForeignKey(Restaurant, on_delete=models.CASCADE, related_name='votes')
    voted_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['poll', 'user'], name='one_vote_per_user_and_poll')
        ]

    def __str__(self):
        return f'{self.user or "gelöschtes Konto"} → {self.restaurant}'