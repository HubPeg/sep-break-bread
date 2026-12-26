from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Count
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from .access import get_group_for_member
from .forms import JoinGroupForm, LunchGroupForm
from .models import LunchGroup, Membership


@login_required
def group_list(request):
    # Erst die eigenen Gruppen bestimmen, dann zählen. Sonst würde Django beim Zählen
    # nur die eigene Mitgliedschaft berücksichtigen (immer «1 Mitglied»).
    own_group_ids = request.user.lunch_groups.values('pk')
    groups = LunchGroup.objects.filter(pk__in=own_group_ids).annotate(
        member_count=Count('members', distinct=True),
        restaurant_count=Count('restaurants', distinct=True),
    )
    return render(request, 'groups/group_list.html', {'groups': groups})


@login_required
def group_create(request):
    form = LunchGroupForm(request.POST or None, request.FILES or None, user=request.user)
    if request.method == 'POST' and form.is_valid():
        with transaction.atomic():
            group = form.save(commit=False)
            group.created_by = request.user
            group.save()
            Membership.objects.create(user=request.user, group=group)
        messages.success(request, f'Gruppe «{group.name}» wurde erstellt.')
        return redirect('groups:detail', group_id=group.pk)
    return render(request, 'groups/group_form.html', {'form': form})


@login_required
def group_edit(request, group_id):
    group = get_group_for_member(request.user, group_id)
    form = LunchGroupForm(request.POST or None, request.FILES or None, instance=group, user=request.user)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, f'Gruppe «{group.name}» wurde gespeichert.')
        return redirect('groups:detail', group_id=group.pk)
    return render(request, 'groups/group_form.html', {'form': form, 'group': group})


@login_required
def group_join(request):
    form = JoinGroupForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        group = form.group
        _, created = Membership.objects.get_or_create(user=request.user, group=group)
        if created:
            messages.success(request, f'Du bist der Gruppe «{group.name}» beigetreten.')
        else:
            messages.info(request, f'Du bist bereits Mitglied der Gruppe «{group.name}».')
        return redirect('groups:detail', group_id=group.pk)
    return render(request, 'groups/group_join.html', {'form': form})


@login_required
def group_detail(request, group_id):
    group = get_group_for_member(request.user, group_id)
    return render(request, 'groups/group_detail.html', {
        'group': group,
        'memberships': group.membership_set.select_related('user').order_by('joined_at'),
        'restaurant_count': group.restaurants.count(),
        'polls': group.polls.all()[:3],
    })


@login_required
@require_POST
def group_leave(request, group_id):
    group = get_group_for_member(request.user, group_id)
    with transaction.atomic():
        Membership.objects.filter(user=request.user, group=group).delete()
        if not group.members.exists():
            # Ohne Mitglieder kann niemand mehr auf die Gruppe zugreifen.
            group.delete()
    messages.success(request, f'Du hast die Gruppe «{group.name}» verlassen.')
    return redirect('groups:list')