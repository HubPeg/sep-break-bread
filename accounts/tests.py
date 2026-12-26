"""Tests für Feature 1 «Konto und Mittagsgruppen»: Registrieren, Anmelden, Recovery-Code, Profil, Konto löschen."""
import datetime
import re

from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import check_password
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from groups.models import LunchGroup, Membership
from polls.models import Poll, Vote
from restaurants.models import Restaurant

from .models import RecoveryCode

User = get_user_model()
PASSWORD = 'Sicheres-Passwort-42'


def signup_data(username='anna', email='anna@example.com', password2=PASSWORD):
    return {'username': username, 'email': email, 'password1': PASSWORD, 'password2': password2}


class SignUpTests(TestCase):
    def test_signup_creates_account_and_logs_in(self):
        response = self.client.post(reverse('signup'), signup_data())
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse('profile'))
        user = User.objects.get(username='anna')
        self.assertEqual(user.email, 'anna@example.com')
        self.assertEqual(int(self.client.session['_auth_user_id']), user.pk)
        self.assertContains(self.client.get(reverse('profile')), 'Dein neuer Recovery-Code')

    def test_signup_requires_email(self):
        self.client.post(reverse('signup'), signup_data(email=''))
        self.assertFalse(User.objects.filter(username='anna').exists())

    def test_signup_rejects_existing_username(self):
        User.objects.create_user('anna', email='other@example.com', password=PASSWORD)
        response = self.client.post(reverse('signup'), signup_data())
        self.assertEqual(response.status_code, 200)
        self.assertEqual(User.objects.filter(username='anna').count(), 1)

    def test_signup_rejects_existing_email(self):
        User.objects.create_user('ben', email='anna@example.com', password=PASSWORD)
        response = self.client.post(reverse('signup'), signup_data(email='ANNA@example.com'))
        self.assertContains(response, 'Diese E-Mail-Adresse wird bereits verwendet.')
        self.assertFalse(User.objects.filter(username='anna').exists())

    def test_signup_rejects_different_passwords(self):
        self.client.post(reverse('signup'), signup_data(password2=PASSWORD + 'x'))
        self.assertFalse(User.objects.filter(username='anna').exists())


class StartPageTests(TestCase):
    def test_start_page_shows_login_with_signup_link(self):
        response = self.client.get(reverse('home'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'placeholder="Benutzername"')
        self.assertContains(response, f'href="{reverse("signup")}"')

    def test_login_directly_on_start_page(self):
        User.objects.create_user('anna', email='anna@example.com', password=PASSWORD)
        response = self.client.post(reverse('home'), {'username': 'anna', 'password': PASSWORD})
        self.assertRedirects(response, reverse('groups:list'))

    def test_logged_in_user_goes_to_groups(self):
        self.client.force_login(User.objects.create_user('anna', password=PASSWORD))
        self.assertRedirects(self.client.get(reverse('home')), reverse('groups:list'))


class LoginTests(TestCase):
    def setUp(self):
        User.objects.create_user('anna', email='anna@example.com', password=PASSWORD)

    def login(self, username, password=PASSWORD):
        return self.client.post(reverse('login'), {'username': username, 'password': password})

    def test_login_page_has_username_field_and_signup_link(self):
        response = self.client.get(reverse('login'))
        self.assertContains(response, 'placeholder="Benutzername"')
        self.assertNotContains(response, 'E-Mail')
        self.assertNotContains(response, 'Angemeldet bleiben')
        self.assertContains(response, f'href="{reverse("signup")}"')
        self.assertContains(response, f'href="{reverse("password_recovery")}"')

    def test_login_with_username(self):
        self.assertRedirects(self.login('anna'), reverse('groups:list'))

    def test_login_with_email_fails(self):
        response = self.login('anna@example.com')
        self.assertContains(response, 'Benutzername oder Passwort ist falsch.')
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_login_with_wrong_password_fails(self):
        response = self.login('anna', 'falsch')
        self.assertContains(response, 'Benutzername oder Passwort ist falsch.')
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_login_with_unknown_user_fails(self):
        self.login('niemand')
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_logout(self):
        self.login('anna')
        response = self.client.post(reverse('logout'))
        self.assertRedirects(response, reverse('home'))
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_group_pages_require_login(self):
        response = self.client.get(reverse('groups:list'))
        self.assertRedirects(response, f"{reverse('login')}?next={reverse('groups:list')}")


class RecoveryCodeTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user('anna', email='anna@example.com', password=PASSWORD)

    def test_logged_in_user_can_generate_a_recovery_code(self):
        self.client.force_login(self.user)
        response = self.client.post(reverse('profile'), {'action': 'recovery'})
        self.assertEqual(response.status_code, 200)
        code_match = re.search(r'[A-Z2-9]{4}(?:-[A-Z2-9]{4}){3}', response.content.decode())
        self.assertIsNotNone(code_match)
        recovery = RecoveryCode.objects.get(user=self.user)
        self.assertNotIn(code_match.group(), recovery.code_hash)
        self.assertTrue(check_password(code_match.group().replace('-', ''), recovery.code_hash))
        self.assertTrue(recovery.code_hash.startswith('pbkdf2_'))

    def test_recovery_code_resets_password_once(self):
        self.client.force_login(self.user)
        response = self.client.post(reverse('profile'), {'action': 'recovery'})
        code = re.search(r'[A-Z2-9]{4}(?:-[A-Z2-9]{4}){3}', response.content.decode()).group()
        self.client.logout()

        response = self.client.post(reverse('password_recovery'), {
            'username': 'anna',
            'recovery_code': code.lower(),
            'new_password1': 'Neues-Sicheres-Passwort-42',
            'new_password2': 'Neues-Sicheres-Passwort-42',
        })
        self.assertRedirects(response, reverse('login'))
        self.assertTrue(self.client.login(username='anna', password='Neues-Sicheres-Passwort-42'))

        self.client.logout()
        response = self.client.post(reverse('password_recovery'), {
            'username': 'anna',
            'recovery_code': code,
            'new_password1': 'Noch-ein-neues-Passwort-42',
            'new_password2': 'Noch-ein-neues-Passwort-42',
        })
        self.assertContains(response, 'Benutzername oder Recovery-Code ist ungültig.')

    def test_invalid_recovery_code_does_not_change_password(self):
        self.client.force_login(self.user)
        self.client.post(reverse('profile'), {'action': 'recovery'})
        self.client.logout()
        self.client.post(reverse('password_recovery'), {
            'username': 'anna',
            'recovery_code': 'AAAA-AAAA-AAAA-AAAA',
            'new_password1': 'Neues-Sicheres-Passwort-42',
            'new_password2': 'Neues-Sicheres-Passwort-42',
        })
        self.assertTrue(self.client.login(username='anna', password=PASSWORD))

    def test_recovery_needs_exact_username_not_email(self):
        self.client.force_login(self.user)
        response = self.client.post(reverse('profile'), {'action': 'recovery'})
        code = re.search(r'[A-Z2-9]{4}(?:-[A-Z2-9]{4}){3}', response.content.decode()).group()
        self.client.logout()
        for username in ('anna@example.com', 'Anna'):
            with self.subTest(username=username):
                response = self.client.post(reverse('password_recovery'), {
                    'username': username,
                    'recovery_code': code,
                    'new_password1': 'Neues-Sicheres-Passwort-42',
                    'new_password2': 'Neues-Sicheres-Passwort-42',
                })
                self.assertContains(response, 'Benutzername oder Recovery-Code ist ungültig.')
        self.assertTrue(self.client.login(username='anna', password=PASSWORD))
        self.assertIsNone(RecoveryCode.objects.get(user=self.user).used_at)


class DeleteAccountTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user('anna', email='anna@example.com', password=PASSWORD)

    def test_delete_account_requires_current_password(self):
        self.client.force_login(self.user)
        response = self.client.post(reverse('delete_account'), {
            'password': 'falsch',
            'username_confirmation': 'anna',
        })
        self.assertEqual(response.status_code, 200)
        self.assertTrue(User.objects.filter(pk=self.user.pk).exists())

    def test_delete_account_requires_username_confirmation(self):
        self.client.force_login(self.user)
        response = self.client.post(reverse('delete_account'), {
            'password': PASSWORD,
            'username_confirmation': 'Anna',
        })
        self.assertEqual(response.status_code, 200)
        self.assertTrue(User.objects.filter(pk=self.user.pk).exists())

    def test_user_can_delete_own_account(self):
        self.client.force_login(self.user)
        response = self.client.post(reverse('delete_account'), {
            'password': PASSWORD,
            'username_confirmation': 'anna',
        })
        self.assertRedirects(response, reverse('home'))
        self.assertFalse(User.objects.filter(pk=self.user.pk).exists())
        self.assertNotIn('_auth_user_id', self.client.session)


    def test_last_member_deleting_account_also_deletes_group(self):
        group = LunchGroup.objects.create(name='Nur Anna', created_by=self.user)
        Membership.objects.create(user=self.user, group=group)
        restaurant = Restaurant.objects.create(group=group, name='Mensa')
        self.client.force_login(self.user)
        self.client.post(reverse('delete_account'), {'password': PASSWORD, 'username_confirmation': 'anna'})
        self.assertFalse(LunchGroup.objects.filter(pk=group.pk).exists())
        self.assertFalse(Restaurant.objects.filter(pk=restaurant.pk).exists())

    def test_group_with_other_members_stays_when_account_is_deleted(self):
        ben = User.objects.create_user('ben', password=PASSWORD)
        group = LunchGroup.objects.create(name='Mittagsrunde', created_by=self.user)
        Membership.objects.create(user=self.user, group=group)
        Membership.objects.create(user=ben, group=group)
        self.client.force_login(self.user)
        self.client.post(reverse('delete_account'), {'password': PASSWORD, 'username_confirmation': 'anna'})
        group.refresh_from_db()
        self.assertEqual(list(group.members.all()), [ben])
        self.assertIsNone(group.created_by)

    def _poll_with_votes(self, **poll_fields):
        ben = User.objects.create_user('ben', password=PASSWORD)
        group = LunchGroup.objects.create(name='Mittagsrunde', created_by=ben)
        Membership.objects.create(user=self.user, group=group)
        Membership.objects.create(user=ben, group=group)
        roma = Restaurant.objects.create(group=group, name='Pizzeria Roma')
        thai = Restaurant.objects.create(group=group, name='Thai Garden')
        poll = Poll.objects.create(group=group, created_by=ben, **poll_fields)
        poll.options.set([roma, thai])
        Vote.objects.create(poll=poll, user=self.user, restaurant=roma)
        return poll, roma

    def delete_own_account(self):
        self.client.force_login(self.user)
        self.client.post(reverse('delete_account'), {'password': PASSWORD, 'username_confirmation': 'anna'})

    def test_votes_in_closed_poll_remain_after_account_deletion(self):
        poll, roma = self._poll_with_votes(date=timezone.localdate() - datetime.timedelta(days=1))
        self.delete_own_account()
        vote = poll.votes.get()
        self.assertIsNone(vote.user)
        self.assertEqual(poll.winners(), [roma])

    def test_votes_in_early_closed_poll_remain_after_account_deletion(self):
        poll, roma = self._poll_with_votes(
            date=timezone.localdate() + datetime.timedelta(days=1), closed_at=timezone.now(),
        )
        self.delete_own_account()
        self.assertEqual(poll.votes.count(), 1)
        self.assertEqual(poll.winners(), [roma])

    def test_votes_in_open_poll_are_removed_on_account_deletion(self):
        poll, _ = self._poll_with_votes(date=timezone.localdate())
        self.delete_own_account()
        self.assertEqual(poll.votes.count(), 0)

    def test_delete_page_explains_what_is_deleted(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse('delete_account'))
        self.assertContains(response, 'Gruppen, in denen du das letzte Mitglied bist, werden ebenfalls gelöscht.')


class ProfileTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user('anna', email='anna@example.com', password=PASSWORD)
        self.client.force_login(self.user)

    def test_profile_shows_user_details_and_account_actions(self):
        response = self.client.get(reverse('profile'))
        self.assertContains(response, 'Benutzerverwaltung')
        self.assertContains(response, 'anna@example.com')
        self.assertContains(response, 'Recovery-Code')
        self.assertContains(response, reverse('delete_account'))
        self.assertContains(response, f'action="{reverse("logout")}"')

    def test_profile_can_update_name_and_email(self):
        response = self.client.post(reverse('profile'), {
            'action': 'profile',
            'profile-first_name': 'Anna',
            'profile-last_name': 'Muster',
            'profile-email': 'anna.muster@example.com',
        })
        self.assertRedirects(response, reverse('profile'))
        self.user.refresh_from_db()
        self.assertEqual(self.user.first_name, 'Anna')
        self.assertEqual(self.user.last_name, 'Muster')
        self.assertEqual(self.user.email, 'anna.muster@example.com')

    def profile_post(self, email):
        return self.client.post(reverse('profile'), {
            'action': 'profile',
            'profile-first_name': 'Anna',
            'profile-last_name': '',
            'profile-email': email,
        })

    def test_profile_rejects_empty_email(self):
        response = self.profile_post('')
        self.assertEqual(response.status_code, 200)
        self.assertIn('email', response.context['profile_form'].errors)
        self.assertNotContains(response, 'Diese E-Mail-Adresse wird bereits verwendet.')
        self.user.refresh_from_db()
        self.assertEqual(self.user.email, 'anna@example.com')
        self.assertEqual(self.user.first_name, '')  # nichts gespeichert

    def test_two_accounts_cannot_clear_email(self):
        ben = User.objects.create_user('ben', email='ben@example.com', password=PASSWORD)
        for user in (self.user, ben):
            self.client.force_login(user)
            response = self.profile_post('')
            self.assertIn('email', response.context['profile_form'].errors)
            self.assertNotContains(response, 'Diese E-Mail-Adresse wird bereits verwendet.')
        self.assertEqual(
            sorted(User.objects.values_list('email', flat=True)), ['anna@example.com', 'ben@example.com'],
        )

    def test_profile_can_generate_recovery_code(self):
        response = self.client.post(reverse('profile'), {'action': 'recovery'})
        self.assertContains(response, 'Dein neuer Recovery-Code')
        self.assertTrue(RecoveryCode.objects.filter(user=self.user).exists())