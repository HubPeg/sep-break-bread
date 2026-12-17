from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from groups.models import LunchGroup

from .models import Restaurant


class RestaurantTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = get_user_model().objects.create_user('anna')
        cls.group = LunchGroup.objects.create(name='Mittagsrunde')
        cls.group.members.add(cls.user)
        cls.other = LunchGroup.objects.create(name='Andere Gruppe')
        cls.data = {'name': 'Café Zürich', 'cuisine': 'Schweizerisch'}
        cls.restaurant = Restaurant.objects.create(group=cls.group, **cls.data)

    def setUp(self):
        self.client.force_login(self.user)

    def url(self, action, *args, group=None):
        return reverse('restaurants:' + action, args=[(group or self.group).pk, *args])

    def test_group_links_to_list(self):
        page = self.client.get(reverse('groups:detail', args=[self.group.pk]))
        self.assertContains(page, self.url('list'))

    def test_create(self):
        self.assertContains(self.client.get(self.url('create')), 'Küche')
        data = dict(self.data, name='Roma', website='https://example.org', address='Bahnhof 1')
        page = self.client.post(self.url('create'), data, follow=True)
        self.assertContains(page, 'Bahnhof 1')
        self.assertContains(page, 'https://example.org')
        self.assertEqual(self.group.restaurants.get(name='Roma').created_by, self.user)

    def test_required_fields(self):
        response = self.client.post(self.url('create'), {})
        self.assertEqual(set(response.context['form'].errors), {'name', 'cuisine'})

    def test_invalid_website(self):
        response = self.client.post(self.url('create'), dict(self.data, name='Roma', website='falsch'))
        self.assertIn('website', response.context['form'].errors)

    def test_duplicate_unicode(self):
        response = self.client.post(self.url('create'), dict(self.data, name=' CAFÉ ZÜRICH '))
        self.assertContains(response, 'bereits ein Restaurant')
        self.assertEqual(self.group.restaurants.count(), 1)

    def test_same_name_in_different_group(self):
        self.other.members.add(self.user)
        self.client.post(self.url('create', group=self.other), self.data)
        self.assertTrue(self.other.restaurants.exists())

    def test_edit(self):
        url = self.url('edit', self.restaurant.pk)
        self.assertContains(self.client.get(url), 'Café Zürich')
        self.client.post(url, dict(self.data, address='Markt 2'))
        self.restaurant.refresh_from_db()
        self.assertEqual(self.restaurant.address, 'Markt 2')

    def test_rename_to_existing_name(self):
        other = self.group.restaurants.create(name='Roma', cuisine='Italienisch')
        response = self.client.post(self.url('edit', other.pk), self.data)
        self.assertIn('name', response.context['form'].errors)
        other.refresh_from_db()
        self.assertEqual(other.name, 'Roma')

    def test_partial_rename_updates_name_key(self):
        self.restaurant.name = 'Bistro Zürich'
        self.restaurant.save(update_fields=['name'])
        self.restaurant.refresh_from_db()
        self.assertEqual(self.restaurant.name_key, 'bistro zürich')

    def test_delete_requires_post(self):
        url = self.url('delete', self.restaurant.pk)
        self.assertEqual(self.client.get(url).status_code, 405)
        self.assertRedirects(self.client.post(url), self.url('list'))
        self.assertFalse(self.group.restaurants.exists())

    def test_foreign_restaurant(self):
        foreign = Restaurant.objects.create(group=self.other, name='Fremd', cuisine='Andere')
        self.assertNotContains(self.client.get(self.url('list')), 'Fremd')
        for action in ('edit', 'delete'):
            self.assertEqual(self.client.post(self.url(action, foreign.pk), self.data).status_code, 404)

    def test_non_member(self):
        self.group.members.remove(self.user)
        for url in (self.url('list'), self.url('create'), self.url('edit', self.restaurant.pk),
                    self.url('delete', self.restaurant.pk)):
            self.assertEqual(self.client.post(url, self.data).status_code, 404)

    def test_login_required(self):
        self.client.logout()
        self.assertEqual(self.client.get(self.url('list')).status_code, 302)

    def test_last_member_leaves(self):
        self.client.post(reverse('groups:leave', args=[self.group.pk]))
        self.assertFalse(Restaurant.objects.exists())
