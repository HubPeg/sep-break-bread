from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Count
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from groups.access import get_group_for_member

from .forms import MIN_OPTIONS, PollForm, VoteForm
from .models import Poll, Vote


@login_required
def poll_list(request, group_id):
    group = get_group_for_member(request.user, group_id)
    polls = group.polls.annotate(
        vote_count=Count('votes'),
    ).order_by('-date', '-created_at')  # Meta.ordering gilt bei annotate mit Count nicht
    return render(request, 'polls/poll_list.html', {'group': group, 'polls': polls})


@login_required
def poll_create(request, group_id):
    group = get_group_for_member(request.user, group_id)
    if group.restaurants.count() < MIN_OPTIONS:
        messages.error(
            request,
            f'Für eine Abstimmung braucht die Gruppe mindestens {MIN_OPTIONS} Restaurants.',
        )
        return redirect('restaurants:list', group_id=group.pk)
    form = PollForm(request.POST or None, group=group)
    if request.method == 'POST' and form.is_valid():
        poll = form.save(commit=False)
        poll.group = group
        poll.created_by = request.user
        poll.save()
        form.save_m2m()
        messages.success(request, 'Abstimmung wurde erstellt.')
        return redirect('polls:detail', group_id=group.pk, pk=poll.pk)
    return render(request, 'polls/poll_form.html', {'group': group, 'form': form})


def _render_detail(request, group, poll, form=None):
    """Zeigt die Abstimmungsseite, bei ungültiger Stimme mit den Fehlern im Formular."""
    own_vote = Vote.objects.filter(poll=poll, user=request.user).first()
    if form is None:
        form = VoteForm(poll=poll, initial={'restaurant': own_vote.restaurant if own_vote else None})
    return render(request, 'polls/poll_detail.html', {
        'group': group,
        'poll': poll,
        'form': form,
        'own_vote': own_vote,
        'results': poll.results(),
        'winners': poll.winners(),
        'total_votes': poll.votes.count(),
        'can_close': poll.can_be_closed_by(request.user),  # F4
    })


@login_required
def poll_detail(request, group_id, pk):
    group = get_group_for_member(request.user, group_id)
    poll = get_object_or_404(Poll, pk=pk, group=group)
    return _render_detail(request, group, poll)


@login_required
@require_POST
def poll_vote(request, group_id, pk):
    group = get_group_for_member(request.user, group_id)
    poll = get_object_or_404(Poll, pk=pk, group=group)
    if not poll.is_open():
        messages.error(request, 'Diese Abstimmung ist geschlossen. Es kann nicht mehr abgestimmt werden.')
        return redirect('polls:detail', group_id=group.pk, pk=poll.pk)
    form = VoteForm(request.POST, poll=poll)
    if not form.is_valid():
        return _render_detail(request, group, poll, form=form)
    Vote.objects.update_or_create(
        poll=poll,
        user=request.user,
        defaults={'restaurant': form.cleaned_data['restaurant']},
    )
    messages.success(request, 'Deine Stimme wurde gespeichert.')
    return redirect('polls:detail', group_id=group.pk, pk=poll.pk)


@login_required
def poll_close(request, group_id, pk):
    """F4: Abstimmung vorzeitig abschliessen (GET = Bestätigungsseite, POST = abschliessen)."""
    group = get_group_for_member(request.user, group_id)
    poll = get_object_or_404(Poll, pk=pk, group=group)
    if not poll.is_open():
        messages.error(request, 'Diese Abstimmung ist bereits geschlossen.')
        return redirect('polls:detail', group_id=group.pk, pk=poll.pk)
    if not poll.can_be_closed_by(request.user):
        messages.error(request, 'Nur wer die Abstimmung erstellt hat, kann sie vorzeitig abschliessen.')
        return redirect('polls:detail', group_id=group.pk, pk=poll.pk)
    if request.method == 'POST':
        # Nur schliessen, wenn sie noch offen ist (falls zwei Personen gleichzeitig klicken).
        Poll.objects.filter(pk=poll.pk, closed_at__isnull=True).update(
            closed_at=timezone.now(), closed_by=request.user,
        )
        messages.success(request, 'Die Abstimmung wurde abgeschlossen. Das Ergebnis ist endgültig.')
        return redirect('polls:detail', group_id=group.pk, pk=poll.pk)
    return render(request, 'polls/poll_confirm_close.html', {'group': group, 'poll': poll})