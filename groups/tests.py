from django.contrib.auth import get_user_model
from django.test import TestCase, Client
from django.urls import reverse
from .models import INVITE_CODE_ALPHABET, INVITE_CODE_LENGTH, LunchGroup, Membership

User = get_user_model()

def make_group(name, *members):
    group = LunchGroup.objects.create(name=name, created_by=members[0] if members else None)
    for user in members:
        Membership.objects.create(user=user, group=group)
    return group


class CreateGroupTests(TestCase):
    def setUp(self):
        self.anna = User.objects.create_user('anna', password='pw')
        self.client.force_login(self.anna)

    def test_create_group_makes_creator_a_member(self):
        response = self.client.post(reverse('groups:create'), {'name': 'BWI Mittagsrunde'})
        group = LunchGroup.objects.get(name='BWI Mittagsrunde')
        self.assertRedirects(response, reverse('groups:detail', args=[group.pk]))
        self.assertEqual(group.created_by, self.anna)
        self.assertIn(self.anna, group.members.all())

    def test_invite_code_is_generated_and_unique(self):
        first = LunchGroup.objects.create(name='A')
        second = LunchGroup.objects.create(name='B')
        self.assertEqual(len(first.invite_code), INVITE_CODE_LENGTH)
        self.assertTrue(set(first.invite_code) <= set(INVITE_CODE_ALPHABET))
        self.assertNotEqual(first.invite_code, second.invite_code)

    def test_name_is_required(self):
        self.client.post(reverse('groups:create'), {'name': ''})
        self.assertFalse(LunchGroup.objects.exists())


class JoinGroupTests(TestCase):
    def setUp(self):
        self.anna = User.objects.create_user('anna', password='pw')
        self.ben = User.objects.create_user('ben', password='pw')
        self.group = make_group('BWI Mittagsrunde', self.anna)
        self.client.force_login(self.ben)

    def test_join_with_valid_code(self):
        response = self.client.post(reverse('groups:join'), {'invite_code': self.group.invite_code})
        self.assertRedirects(response, reverse('groups:detail', args=[self.group.pk]))
        self.assertIn(self.ben, self.group.members.all())

    def test_join_code_is_not_case_sensitive(self):
        self.client.post(reverse('groups:join'), {'invite_code': self.group.invite_code.lower()})
        self.assertIn(self.ben, self.group.members.all())

    def test_join_with_invalid_code_shows_error(self):
        response = self.client.post(reverse('groups:join'), {'invite_code': 'XXXXXXXX'})
        self.assertContains(response, 'Zu diesem Einladungscode gibt es keine Gruppe.')
        self.assertNotIn(self.ben, self.group.members.all())

    def test_joining_twice_creates_no_second_membership(self):
        self.client.post(reverse('groups:join'), {'invite_code': self.group.invite_code})
        self.client.post(reverse('groups:join'), {'invite_code': self.group.invite_code})
        self.assertEqual(Membership.objects.filter(user=self.ben, group=self.group).count(), 1)


class GroupAccessAndLeaveTests(TestCase):
    def setUp(self):
        self.anna = User.objects.create_user('anna', password='pw')
        self.ben = User.objects.create_user('ben', password='pw')
        self.group = make_group('BWI Mittagsrunde', self.anna, self.ben)

    def test_list_shows_only_own_groups(self):
        make_group('Andere Gruppe', User.objects.create_user('carla', password='pw'))
        self.client.force_login(self.anna)
        response = self.client.get(reverse('groups:list'))
        self.assertContains(response, 'BWI Mittagsrunde')
        self.assertNotContains(response, 'Andere Gruppe')

    def test_detail_shows_members_and_invite_code(self):
        self.client.force_login(self.anna)
        response = self.client.get(reverse('groups:detail', args=[self.group.pk]))
        self.assertContains(response, self.group.invite_code)
        self.assertContains(response, 'ben')

    def test_non_member_gets_404(self):
        self.client.force_login(User.objects.create_user('carla', password='pw'))
        response = self.client.get(reverse('groups:detail', args=[self.group.pk]))
        self.assertEqual(response.status_code, 404)

    def test_leave_group(self):
        self.client.force_login(self.ben)
        response = self.client.post(reverse('groups:leave', args=[self.group.pk]))
        self.assertRedirects(response, reverse('groups:list'))
        self.assertNotIn(self.ben, self.group.members.all())
        self.assertTrue(LunchGroup.objects.filter(pk=self.group.pk).exists())

    def test_group_is_deleted_when_last_member_leaves(self):
        self.client.force_login(self.ben)
        self.client.post(reverse('groups:leave', args=[self.group.pk]))
        self.client.force_login(self.anna)
        self.client.post(reverse('groups:leave', args=[self.group.pk]))
        self.assertFalse(LunchGroup.objects.filter(pk=self.group.pk).exists())

    def test_leave_requires_post(self):
        self.client.force_login(self.ben)
        response = self.client.get(reverse('groups:leave', args=[self.group.pk]))
        self.assertEqual(response.status_code, 405)
        self.assertIn(self.ben, self.group.members.all())


class GroupPageTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user('anna', password='pw')
        self.group = make_group('Mittagsrunde', self.user)
        self.client.force_login(self.user)

    def test_member_can_edit_group(self):
        code = self.group.invite_code
        response = self.client.post(reverse('groups:edit', args=[self.group.pk]), {'name': 'Neuer Name'})
        self.assertRedirects(response, reverse('groups:detail', args=[self.group.pk]))
        self.group.refresh_from_db()
        self.assertEqual(self.group.name, 'Neuer Name')
        self.assertEqual(self.group.invite_code, code)

    def test_non_member_cannot_edit_group(self):
        self.client.force_login(User.objects.create_user('ben', password='pw'))
        self.assertEqual(self.client.post(reverse('groups:edit', args=[self.group.pk]), {'name': 'Fremd'}).status_code, 404)
        self.group.refresh_from_db()
        self.assertEqual(self.group.name, 'Mittagsrunde')

    def test_member_can_open_restaurants(self):
        url = reverse('restaurants:list', args=[self.group.pk])
        self.assertContains(self.client.get(url), 'Noch keine Restaurants')

    def test_polls_are_not_available(self):
        self.assertEqual(self.client.get(f'/groups/{self.group.pk}/polls/').status_code, 404)

    def test_logout_and_group_leave_require_csrf_token(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.user)
        self.assertEqual(client.post(reverse('logout')).status_code, 403)
        self.assertEqual(client.post(reverse('groups:leave', args=[self.group.pk])).status_code, 403)
        self.assertTrue(Membership.objects.filter(user=self.user, group=self.group).exists())
