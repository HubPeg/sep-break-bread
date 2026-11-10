from django.shortcuts import get_object_or_404

from .models import LunchGroup


def get_group_for_member(user, group_id):
    """Gibt die Gruppe zurück, falls der Benutzer Mitglied ist, sonst 404.

    Wird von groups, restaurants und polls genutzt, damit nur Mitglieder die
    Daten einer Gruppe sehen und ändern können. Nicht-Mitglieder erhalten 404,
    damit nicht verraten wird, ob eine Gruppe mit dieser ID existiert.
    """
    return get_object_or_404(LunchGroup, pk=group_id, members=user)
