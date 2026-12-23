"""Tests für Feature 3 «Abstimmen, wo gegessen wird» und Feature 4 «Abstimmung vorzeitig abschliessen»."""
import datetime

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from groups.models import LunchGroup, Membership
from restaurants.models import Restaurant

from .models import Poll, Vote

User = get_user_model()
TODAY = timezone.localdate()
TOMORROW = TODAY + datetime.timedelta(days=1)
YESTERDAY = TODAY - datetime.timedelta(days=1)


class PollTestCase(TestCase):
    def setUp(self):
        self.anna = User.objects.create_user('anna', password='pw')
        self.ben = User.objects.create_user('ben', password='pw')
        self.group = LunchGroup.objects.create(name='BWI Mittagsrunde', created_by=self.anna)
        for user in (self.anna, self.ben):
            Membership.objects.create(user=user, group=self.group)
        self.roma = Restaurant.objects.create(group=self.group, name='Pizzeria Roma')
        self.thai = Restaurant.objects.create(group=self.group, name='Thai Garden')
        self.mensa = Restaurant.objects.create(group=self.group, name='Mensa')
        self.client.force_login(self.anna)

    def make_poll(self, *options, date=TOMORROW):
        poll = Poll.objects.create(group=self.group, date=date, created_by=self.anna)
        poll.options.set(options or [self.roma, self.thai, self.mensa])
        return poll


class CreatePollTests(PollTestCase):
    def url(self):
        return reverse('polls:create', args=[self.group.pk])

    def test_create_poll(self):
        response = self.client.post(self.url(), {
            'date': TOMORROW.isoformat(), 'options': [self.roma.pk, self.thai.pk],
        })
        poll = Poll.objects.get()
        self.assertRedirects(response, reverse('polls:detail', args=[self.group.pk, poll.pk]))
        self.assertEqual(set(poll.options.all()), {self.roma, self.thai})
        self.assertEqual(poll.created_by, self.anna)

    def test_needs_at_least_two_options(self):
        response = self.client.post(self.url(), {'date': TOMORROW.isoformat(), 'options': [self.roma.pk]})
        self.assertContains(response, 'Bitte mindestens 2 Restaurants auswählen.')
        self.assertFalse(Poll.objects.exists())

    def test_date_is_required(self):
        self.client.post(self.url(), {'date': '', 'options': [self.roma.pk, self.thai.pk]})
        self.assertFalse(Poll.objects.exists())

    def test_date_in_the_past_is_not_allowed(self):
        response = self.client.post(self.url(), {
            'date': YESTERDAY.isoformat(), 'options': [self.roma.pk, self.thai.pk],
        })
        self.assertContains(response, 'Das Datum darf nicht in der Vergangenheit liegen.')
        self.assertFalse(Poll.objects.exists())

    def test_poll_for_today_is_allowed(self):
        self.client.post(self.url(), {'date': TODAY.isoformat(), 'options': [self.roma.pk, self.thai.pk]})
        self.assertEqual(Poll.objects.get().date, TODAY)

    def test_restaurants_of_other_groups_are_not_allowed(self):
        other = LunchGroup.objects.create(name='Andere Gruppe')
        foreign = Restaurant.objects.create(group=other, name='Fremd')
        self.client.post(self.url(), {'date': TOMORROW.isoformat(), 'options': [self.roma.pk, foreign.pk]})
        self.assertFalse(Poll.objects.exists())

    def test_group_with_less_than_two_restaurants_gets_hint(self):
        Restaurant.objects.exclude(pk=self.roma.pk).delete()
        response = self.client.get(self.url(), follow=True)
        self.assertContains(response, 'mindestens 2 Restaurants')

    def test_non_member_cannot_create(self):
        self.client.force_login(User.objects.create_user('carla', password='pw'))
        response = self.client.post(self.url(), {
            'date': TOMORROW.isoformat(), 'options': [self.roma.pk, self.thai.pk],
        })
        self.assertEqual(response.status_code, 404)


class VoteTests(PollTestCase):
    def vote(self, poll, restaurant):
        return self.client.post(reverse('polls:vote', args=[self.group.pk, poll.pk]), {
            'restaurant': restaurant.pk,
        })

    def test_vote(self):
        poll = self.make_poll()
        response = self.vote(poll, self.roma)
        self.assertRedirects(response, reverse('polls:detail', args=[self.group.pk, poll.pk]))
        self.assertEqual(Vote.objects.get(poll=poll, user=self.anna).restaurant, self.roma)

    def test_voting_again_replaces_vote(self):
        poll = self.make_poll()
        self.vote(poll, self.roma)
        self.vote(poll, self.thai)
        self.assertEqual(Vote.objects.filter(poll=poll, user=self.anna).count(), 1)
        self.assertEqual(Vote.objects.get(poll=poll, user=self.anna).restaurant, self.thai)

    def test_cannot_vote_for_restaurant_not_in_poll(self):
        poll = self.make_poll(self.roma, self.thai)
        response = self.vote(poll, self.mensa)
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Vote.objects.exists())

    def test_non_member_cannot_vote(self):
        poll = self.make_poll()
        self.client.force_login(User.objects.create_user('carla', password='pw'))
        self.assertEqual(self.vote(poll, self.roma).status_code, 404)
        self.assertFalse(Vote.objects.exists())


class ClosedPollTests(PollTestCase):
    """Eine Abstimmung ist bis und mit dem Tag des Mittagessens offen, danach geschlossen."""

    def vote(self, poll, restaurant):
        return self.client.post(reverse('polls:vote', args=[self.group.pk, poll.pk]), {
            'restaurant': restaurant.pk,
        }, follow=True)

    def test_poll_is_open_until_its_date(self):
        self.assertTrue(self.make_poll(date=TOMORROW).is_open())
        self.assertTrue(self.make_poll(date=TODAY).is_open())
        self.assertFalse(self.make_poll(date=YESTERDAY).is_open())

    def test_can_vote_on_day_of_lunch(self):
        poll = self.make_poll(date=TODAY)
        self.vote(poll, self.roma)
        self.assertEqual(Vote.objects.get(poll=poll, user=self.anna).restaurant, self.roma)

    def test_cannot_vote_after_date(self):
        poll = self.make_poll(date=YESTERDAY)
        response = self.vote(poll, self.roma)
        self.assertContains(response, 'Diese Abstimmung ist geschlossen.')
        self.assertFalse(Vote.objects.exists())

    def test_cannot_change_vote_after_date(self):
        poll = self.make_poll(date=YESTERDAY)
        Vote.objects.create(poll=poll, user=self.anna, restaurant=self.thai)
        self.vote(poll, self.roma)
        self.assertEqual(Vote.objects.get(poll=poll, user=self.anna).restaurant, self.thai)

    def test_closed_poll_shows_winner_without_vote_form(self):
        poll = self.make_poll(date=YESTERDAY)
        Vote.objects.create(poll=poll, user=self.anna, restaurant=self.thai)
        response = self.client.get(reverse('polls:detail', args=[self.group.pk, poll.pk]))
        self.assertContains(response, 'Gewinner')
        self.assertNotContains(response, 'Aktuell vorne')
        self.assertNotContains(response, reverse('polls:vote', args=[self.group.pk, poll.pk]))


class PollListTests(PollTestCase):
    def test_list_shows_polls_with_vote_count(self):
        poll = self.make_poll()
        Vote.objects.create(poll=poll, user=self.anna, restaurant=self.thai)
        response = self.client.get(reverse('polls:list', args=[self.group.pk]))
        self.assertContains(response, TOMORROW.strftime('%d.%m.%Y'))
        self.assertContains(response, '1 Stimme')

    def test_non_member_gets_404(self):
        self.client.force_login(User.objects.create_user('carla', password='pw'))
        self.assertEqual(self.client.get(reverse('polls:list', args=[self.group.pk])).status_code, 404)


class ResultTests(PollTestCase):
    def test_results_are_sorted_by_votes(self):
        poll = self.make_poll()
        Vote.objects.create(poll=poll, user=self.anna, restaurant=self.thai)
        Vote.objects.create(poll=poll, user=self.ben, restaurant=self.thai)
        results = [(r.name, r.num_votes) for r in poll.results()]
        self.assertEqual(results, [('Thai Garden', 2), ('Mensa', 0), ('Pizzeria Roma', 0)])
        self.assertEqual(poll.winners(), [self.thai])

    def test_tie_has_several_winners(self):
        poll = self.make_poll()
        Vote.objects.create(poll=poll, user=self.anna, restaurant=self.thai)
        Vote.objects.create(poll=poll, user=self.ben, restaurant=self.roma)
        self.assertEqual(set(poll.winners()), {self.thai, self.roma})

    def test_tie_shows_all_winners_on_closed_poll(self):
        poll = self.make_poll(date=YESTERDAY)
        Vote.objects.create(poll=poll, user=self.anna, restaurant=self.thai)
        Vote.objects.create(poll=poll, user=self.ben, restaurant=self.roma)
        response = self.client.get(reverse('polls:detail', args=[self.group.pk, poll.pk]))
        self.assertContains(response, 'Gewinner: <strong>Pizzeria Roma</strong>, <strong>Thai Garden</strong>')
        self.assertContains(response, '(Gleichstand)')

    def test_no_votes_no_winner(self):
        self.assertEqual(self.make_poll().winners(), [])

    def test_votes_of_other_polls_are_not_counted(self):
        poll = self.make_poll()
        other_poll = self.make_poll()
        Vote.objects.create(poll=other_poll, user=self.anna, restaurant=self.roma)
        self.assertEqual(poll.winners(), [])

    def test_detail_page_shows_result_and_own_vote(self):
        poll = self.make_poll()
        Vote.objects.create(poll=poll, user=self.anna, restaurant=self.thai)
        response = self.client.get(reverse('polls:detail', args=[self.group.pk, poll.pk]))
        self.assertContains(response, 'Du hast für <strong>Thai Garden</strong> gestimmt.')
        self.assertContains(response, 'Aktuell vorne')


class ClosePollTests(PollTestCase):
    """F4: Abstimmung vorzeitig abschliessen."""

    def close_url(self, poll):
        return reverse('polls:close', args=[self.group.pk, poll.pk])

    def detail_url(self, poll):
        return reverse('polls:detail', args=[self.group.pk, poll.pk])

    def detail(self, poll):
        return self.client.get(self.detail_url(poll))

    def close(self, poll):
        return self.client.post(self.close_url(poll), follow=True)

    def test_closed_at_closes_poll_before_its_date(self):
        poll = self.make_poll(date=TOMORROW)
        poll.closed_at = timezone.now()
        self.assertFalse(poll.is_open())

    def test_creator_sees_button_and_confirmation_page(self):
        poll = self.make_poll()
        self.assertContains(self.detail(poll), 'Abstimmung jetzt abschliessen')
        response = self.client.get(self.close_url(poll))
        self.assertContains(response, 'wirklich jetzt abgeschlossen werden?')
        poll.refresh_from_db()
        self.assertIsNone(poll.closed_at)

    def test_cancel_on_confirmation_page_leads_back(self):
        poll = self.make_poll()
        response = self.client.get(self.close_url(poll))
        self.assertContains(
            response, f'<a class="btn btn-ghost-dark" href="{self.detail_url(poll)}">Abbrechen</a>', html=True,
        )
        poll.refresh_from_db()
        self.assertTrue(poll.is_open())
        self.assertContains(self.detail(poll), 'Abstimmung jetzt abschliessen')

    def test_creator_can_close_poll(self):
        poll = self.make_poll()
        response = self.close(poll)
        self.assertContains(response, 'Die Abstimmung wurde abgeschlossen.')
        poll.refresh_from_db()
        self.assertIsNotNone(poll.closed_at)
        self.assertEqual(poll.closed_by, self.anna)
        self.assertFalse(poll.is_open())

    def test_closed_early_shows_who_and_when(self):
        poll = self.make_poll()
        self.close(poll)
        poll.refresh_from_db()
        closed = timezone.localtime(poll.closed_at).strftime('%d.%m.%Y, %H:%M')
        response = self.detail(poll)
        self.assertContains(response, f'Vorzeitig abgeschlossen von anna am {closed}')
        self.assertNotContains(response, 'Abstimmung jetzt abschliessen')
        self.assertContains(self.client.get(reverse('polls:list', args=[self.group.pk])), '· geschlossen')

    def test_other_member_sees_no_button_and_cannot_close(self):
        poll = self.make_poll()
        self.client.force_login(self.ben)
        self.assertNotContains(self.detail(poll), 'Abstimmung jetzt abschliessen')
        for response in (self.client.get(self.close_url(poll), follow=True), self.close(poll)):
            self.assertContains(response, 'Nur wer die Abstimmung erstellt hat, kann sie vorzeitig abschliessen.')
        poll.refresh_from_db()
        self.assertIsNone(poll.closed_at)

    def test_all_members_may_close_if_creator_account_deleted(self):
        poll = self.make_poll()
        self.anna.delete()
        poll.refresh_from_db()
        self.assertIsNone(poll.created_by)
        self.client.force_login(self.ben)
        self.assertContains(self.detail(poll), 'Abstimmung jetzt abschliessen')
        self.close(poll)
        poll.refresh_from_db()
        self.assertEqual(poll.closed_by, self.ben)

    def test_all_members_may_close_if_creator_left_group(self):
        poll = self.make_poll()
        Membership.objects.filter(user=self.anna, group=self.group).delete()
        self.client.force_login(self.ben)
        self.assertContains(self.detail(poll), 'Abstimmung jetzt abschliessen')
        self.close(poll)
        poll.refresh_from_db()
        self.assertEqual(poll.closed_by, self.ben)

    def test_non_member_gets_404(self):
        poll = self.make_poll()
        self.client.force_login(User.objects.create_user('carla', password='pw'))
        self.assertEqual(self.client.get(self.close_url(poll)).status_code, 404)
        self.assertEqual(self.client.post(self.close_url(poll)).status_code, 404)
        poll.refresh_from_db()
        self.assertIsNone(poll.closed_at)

    def test_cannot_close_twice(self):
        poll = self.make_poll()
        self.close(poll)
        poll.refresh_from_db()
        first_closed_at = poll.closed_at
        response = self.close(poll)
        self.assertContains(response, 'Diese Abstimmung ist bereits geschlossen.')
        poll.refresh_from_db()
        self.assertEqual(poll.closed_at, first_closed_at)

    def test_cannot_close_poll_whose_date_is_over(self):
        poll = self.make_poll(date=YESTERDAY)
        self.assertNotContains(self.detail(poll), 'Abstimmung jetzt abschliessen')
        response = self.close(poll)
        self.assertContains(response, 'Diese Abstimmung ist bereits geschlossen.')
        poll.refresh_from_db()
        self.assertIsNone(poll.closed_at)

    def test_poll_closed_by_date_shows_no_early_close_text(self):
        poll = self.make_poll(date=YESTERDAY)
        response = self.detail(poll)
        self.assertContains(response, 'Das Mittagessen ist vorbei')
        self.assertNotContains(response, 'Vorzeitig abgeschlossen')

    def test_voting_is_locked_after_early_close(self):
        poll = self.make_poll()
        Vote.objects.create(poll=poll, user=self.anna, restaurant=self.thai)
        self.close(poll)
        response = self.client.post(reverse('polls:vote', args=[self.group.pk, poll.pk]), {
            'restaurant': self.roma.pk,
        }, follow=True)
        self.assertContains(response, 'Diese Abstimmung ist geschlossen.')
        self.assertEqual(Vote.objects.get(poll=poll, user=self.anna).restaurant, self.thai)
        self.assertContains(response, 'Gewinner')
        self.assertNotContains(response, 'Aktuell vorne')