from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from groups.access import get_group_for_member

from .forms import RestaurantForm
from .models import Restaurant


@login_required
def restaurant_list(request, group_id):
    group = get_group_for_member(request.user, group_id)
    return render(request, 'restaurants/list.html', {
        'group': group,
        'restaurants': group.restaurants.all(),
    })


@login_required
def restaurant_form(request, group_id, restaurant_id=None):
    group = get_group_for_member(request.user, group_id)
    if restaurant_id is None:
        restaurant = Restaurant(group=group, created_by=request.user)
    else:
        restaurant = get_object_or_404(group.restaurants, pk=restaurant_id)

    data = request.POST if request.method == 'POST' else None
    form = RestaurantForm(data, instance=restaurant)
    if form.is_valid():
        try:
            with transaction.atomic():
                form.save()
        except IntegrityError:
            # Ein anderes Mitglied kann denselben Namen inzwischen gespeichert haben.
            if not form.name_taken(restaurant.name):
                raise
            form.add_error('name', 'Dieser Name wurde inzwischen vergeben.')
        else:
            messages.success(request, f'Restaurant «{restaurant.name}» wurde gespeichert.')
            return redirect('restaurants:list', group_id=group.pk)
    return render(request, 'restaurants/form.html', {'group': group, 'form': form})


@login_required
@require_POST
def restaurant_delete(request, group_id, restaurant_id):
    group = get_group_for_member(request.user, group_id)
    restaurant = get_object_or_404(group.restaurants, pk=restaurant_id)
    restaurant.delete()
    messages.success(request, f'Restaurant «{restaurant.name}» wurde gelöscht.')
    return redirect('restaurants:list', group_id=group.pk)
