"""Tests für Feature 1 «Konto und Mittagsgruppen»: Gruppen erstellen, bearbeiten, beitreten, verlassen."""
from django.contrib.auth import get_user_model
from django.test import TestCase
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

    def test_same_name_twice_for_same_user_is_rejected(self):
        make_group('BWI Mittagsrunde', self.anna)
        response = self.client.post(reverse('groups:create'), {'name': 'bwi mittagsrunde'})
        self.assertContains(response, 'Du bist bereits in einer Gruppe mit diesem Namen.')
        self.assertEqual(LunchGroup.objects.count(), 1)

    def test_other_user_may_use_same_name(self):
        make_group('BWI Mittagsrunde', User.objects.create_user('ben', password='pw'))
        self.client.post(reverse('groups:create'), {'name': 'BWI Mittagsrunde'})
        self.assertEqual(LunchGroup.objects.filter(name='BWI Mittagsrunde').count(), 2)

    def test_cannot_rename_to_name_of_own_other_group(self):
        make_group('Team', self.anna)
        group = make_group('Klasse', self.anna)
        response = self.client.post(reverse('groups:edit', args=[group.pk]), {'name': 'Team'})
        self.assertContains(response, 'Du bist bereits in einer Gruppe mit diesem Namen.')
        group.refresh_from_db()
        self.assertEqual(group.name, 'Klasse')

    def test_saving_group_with_unchanged_name_is_allowed(self):
        group = make_group('Team', self.anna)
        response = self.client.post(reverse('groups:edit', args=[group.pk]), {'name': 'Team'})
        self.assertRedirects(response, reverse('groups:detail', args=[group.pk]))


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


class GroupCardsAndEditTests(TestCase):
    def setUp(self):
        import shutil, tempfile
        from django.test import override_settings
        self.media = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.media, True)
        override = override_settings(MEDIA_ROOT=self.media)
        override.enable()
        self.addCleanup(override.disable)
        self.anna = User.objects.create_user('anna', password='pw')
        self.ben = User.objects.create_user('ben', password='pw')
        self.group = make_group('BWI Mittagsrunde', self.anna, self.ben)
        self.client.force_login(self.anna)

    def test_list_shows_member_and_restaurant_count(self):
        from restaurants.models import Restaurant
        Restaurant.objects.create(group=self.group, name='Mensa')
        response = self.client.get(reverse('groups:list'))
        self.assertContains(response, '2 Mitglieder · 1 Restaurant')

    def test_create_group_with_image(self):
        from django.core.files.uploadedfile import SimpleUploadedFile
        from restaurants.tests import TINY_GIF
        image = SimpleUploadedFile('runde.gif', TINY_GIF, content_type='image/gif')
        response = self.client.post(reverse('groups:create'), {'name': 'Mit Bild', 'image': image})
        group = LunchGroup.objects.get(name='Mit Bild')
        self.assertRedirects(response, reverse('groups:detail', args=[group.pk]))
        self.assertTrue(group.image.name.startswith('groups/'))
        self.assertContains(self.client.get(reverse('groups:detail', args=[group.pk])), f'src="{group.image.url}"')

    def test_edit_group_name_and_image(self):
        from django.core.files.uploadedfile import SimpleUploadedFile
        from restaurants.tests import TINY_GIF
        image = SimpleUploadedFile('team.gif', TINY_GIF, content_type='image/gif')
        response = self.client.post(reverse('groups:edit', args=[self.group.pk]), {'name': 'Neue Runde', 'image': image})
        self.assertRedirects(response, reverse('groups:detail', args=[self.group.pk]))
        self.group.refresh_from_db()
        self.assertEqual(self.group.name, 'Neue Runde')
        self.assertTrue(self.group.image.name.startswith('groups/'))

    def test_edit_page_without_image_opens(self):
        response = self.client.get(reverse('groups:edit', args=[self.group.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, 'Bild entfernen')

    def test_edit_keeps_invite_code(self):
        code = self.group.invite_code
        self.client.post(reverse('groups:edit', args=[self.group.pk]), {'name': 'Neue Runde'})
        self.group.refresh_from_db()
        self.assertEqual(self.group.invite_code, code)

    def test_non_member_cannot_edit(self):
        self.client.force_login(User.objects.create_user('carla', password='pw'))
        response = self.client.post(reverse('groups:edit', args=[self.group.pk]), {'name': 'Gehackt'})
        self.assertEqual(response.status_code, 404)
        self.group.refresh_from_db()
        self.assertEqual(self.group.name, 'BWI Mittagsrunde')

    def test_sidebar_lists_own_groups_with_sections(self):
        make_group('Fremde Gruppe', User.objects.create_user('carla', password='pw'))
        response = self.client.get(reverse('restaurants:list', args=[self.group.pk]))
        self.assertContains(response, 'Meine Gruppen')
        self.assertContains(response, f'href="{reverse("polls:list", args=[self.group.pk])}"')
        self.assertNotContains(response, 'Fremde Gruppe')
        self.assertEqual(response.context['current_section'], 'restaurants')