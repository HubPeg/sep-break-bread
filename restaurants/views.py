from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render

from groups.access import get_group_for_member

from .forms import RestaurantForm
from .models import Restaurant


@login_required
def restaurant_list(request, group_id):
    group = get_group_for_member(request.user, group_id)
    return render(request, 'restaurants/restaurant_list.html', {
        'group': group,
        'restaurants': group.restaurants.all(),
    })


@login_required
def restaurant_create(request, group_id):
    group = get_group_for_member(request.user, group_id)
    form = RestaurantForm(request.POST or None, request.FILES or None, group=group)
    if request.method == 'POST' and form.is_valid():
        restaurant = form.save(commit=False)
        restaurant.group = group
        restaurant.created_by = request.user
        restaurant.save()
        messages.success(request, f'Restaurant «{restaurant.name}» wurde hinzugefügt.')
        return redirect('restaurants:list', group_id=group.pk)
    return render(request, 'restaurants/restaurant_form.html', {
        'group': group,
        'form': form,
    })


@login_required
def restaurant_edit(request, group_id, pk):
    group = get_group_for_member(request.user, group_id)
    restaurant = get_object_or_404(Restaurant, pk=pk, group=group)
    form = RestaurantForm(request.POST or None, request.FILES or None, instance=restaurant, group=group)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, f'Restaurant «{restaurant.name}» wurde gespeichert.')
        return redirect('restaurants:list', group_id=group.pk)
    return render(request, 'restaurants/restaurant_form.html', {
        'group': group,
        'form': form,
        'restaurant': restaurant,
    })


@login_required
def restaurant_delete(request, group_id, pk):
    group = get_group_for_member(request.user, group_id)
    restaurant = get_object_or_404(Restaurant, pk=pk, group=group)
    if restaurant.polls.exists():
        # Sonst würden Stimmen und Ergebnisse bestehender Abstimmungen nachträglich verändert.
        messages.error(
            request,
            f'«{restaurant.name}» kommt in einer Abstimmung vor und kann deshalb nicht gelöscht werden.',
        )
        return redirect('restaurants:list', group_id=group.pk)
    if request.method == 'POST':
        restaurant.delete()
        messages.success(request, f'Restaurant «{restaurant.name}» wurde gelöscht.')
        return redirect('restaurants:list', group_id=group.pk)
    return render(request, 'restaurants/restaurant_confirm_delete.html', {
        'group': group,
        'restaurant': restaurant,
    })