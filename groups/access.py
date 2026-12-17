from django.shortcuts import get_object_or_404

from .models import LunchGroup


def get_group_for_member(user, group_id):
    # Die 404 verrät nicht, ob eine fremde Gruppe existiert.
    return get_object_or_404(LunchGroup, pk=group_id, members=user)
