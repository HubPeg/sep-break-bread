"""Tests für Feature 2 «Restaurants der Gruppe verwalten»."""
import shutil
import tempfile

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from groups.models import LunchGroup, Membership
from polls.models import Poll, Vote

from .models import Restaurant

User = get_user_model()

# Kleinstes gültiges GIF-Bild (1x1 Pixel) für Upload-Tests
TINY_GIF = (
    b'GIF89a\x01\x00\x01\x00\x80\x00\x00\x00\x00\x00\xff\xff\xff!\xf9\x04\x01\x00\x00\x00\x00'
    b',\x00\x00\x00\x00\x01\x00\x01\x00\x00\x02\x02D\x01\x00;'
)


def restaurant_data(name='Pizzeria Roma', **extra):
    data = {'name': name, 'cuisine': 'italian', 'walking_minutes': ''}
    data.update(extra)
    return data


class RestaurantTestCase(TestCase):
    def setUp(self):
        self.anna = User.objects.create_user('anna', password='pw')
        self.group = LunchGroup.objects.create(name='BWI Mittagsrunde', created_by=self.anna)
        Membership.objects.create(user=self.anna, group=self.group)
        self.client.force_login(self.anna)

    def create_url(self, group=None):
        return reverse('restaurants:create', args=[(group or self.group).pk])

    def list_url(self):
        return reverse('restaurants:list', args=[self.group.pk])


class RestaurantTests(RestaurantTestCase):
    def test_add_restaurant(self):
        response = self.client.post(self.create_url(), restaurant_data(cuisine='asian', walking_minutes='7'))
        self.assertRedirects(response, self.list_url())
        restaurant = Restaurant.objects.get(name='Pizzeria Roma')
        self.assertEqual(restaurant.group, self.group)
        self.assertEqual(restaurant.created_by, self.anna)
        self.assertEqual(restaurant.cuisine, 'asian')
        self.assertEqual(restaurant.walking_minutes, 7)

    def test_name_is_required_other_fields_optional(self):
        self.client.post(self.create_url(), restaurant_data(name='Mensa'))
        self.assertTrue(Restaurant.objects.filter(name='Mensa').exists())
        self.client.post(self.create_url(), restaurant_data(name='', walking_minutes='5'))
        self.assertEqual(Restaurant.objects.count(), 1)

    def test_invalid_cuisine_is_rejected(self):
        self.client.post(self.create_url(), restaurant_data(cuisine='mars'))
        self.assertFalse(Restaurant.objects.exists())

    def test_list_shows_restaurants_with_details(self):
        Restaurant.objects.create(group=self.group, name='Ayverdi', cuisine='kebab', walking_minutes=15)
        Restaurant.objects.create(group=self.group, name='Mensa', cuisine='canteen')
        response = self.client.get(self.list_url())
        self.assertContains(response, '<h2 class="card-title">Ayverdi</h2>', html=True)
        self.assertContains(response, '<p class="card-meta">Kebab · 15 Min.</p>', html=True)
        self.assertContains(response, '<p class="card-meta">Mensa/Kantine</p>', html=True)  # ohne Gehzeit

    def test_duplicate_name_in_same_group_is_rejected(self):
        Restaurant.objects.create(group=self.group, name='Pizzeria Roma')
        response = self.client.post(self.create_url(), restaurant_data(name='pizzeria roma'))
        self.assertContains(response, 'Dieses Restaurant gibt es in der Gruppe bereits.')
        self.assertEqual(Restaurant.objects.count(), 1)

    def test_same_name_allowed_in_other_group(self):
        other = LunchGroup.objects.create(name='Andere Gruppe')
        Restaurant.objects.create(group=other, name='Pizzeria Roma')
        self.client.post(self.create_url(), restaurant_data())
        self.assertEqual(Restaurant.objects.filter(name='Pizzeria Roma').count(), 2)

    def test_edit_page_without_image_opens(self):
        restaurant = Restaurant.objects.create(group=self.group, name='Ohne Bild')
        response = self.client.get(reverse('restaurants:edit', args=[self.group.pk, restaurant.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, 'Bild entfernen')

    def test_edit_restaurant(self):
        restaurant = Restaurant.objects.create(group=self.group, name='Pizzeria Roma')
        self.client.post(reverse('restaurants:edit', args=[self.group.pk, restaurant.pk]), restaurant_data(
            name='Pizzeria Roma Nord', cuisine='asian', walking_minutes='3',
        ))
        restaurant.refresh_from_db()
        self.assertEqual(restaurant.name, 'Pizzeria Roma Nord')
        self.assertEqual(restaurant.cuisine, 'asian')
        self.assertEqual(restaurant.walking_minutes, 3)

    def test_delete_needs_confirmation(self):
        restaurant = Restaurant.objects.create(group=self.group, name='Pizzeria Roma')
        url = reverse('restaurants:delete', args=[self.group.pk, restaurant.pk])
        response = self.client.get(url)
        self.assertContains(response, 'wirklich gelöscht')
        self.assertTrue(Restaurant.objects.filter(pk=restaurant.pk).exists())
        self.client.post(url)
        self.assertFalse(Restaurant.objects.filter(pk=restaurant.pk).exists())

    def test_walking_time_is_limited(self):
        response = self.client.post(self.create_url(), restaurant_data(walking_minutes='999'))
        self.assertContains(response, 'Die Gehzeit darf höchstens 120 Minuten betragen.')
        self.assertFalse(Restaurant.objects.exists())
        self.client.post(self.create_url(), restaurant_data(walking_minutes='120'))
        self.assertEqual(Restaurant.objects.get().walking_minutes, 120)

    def test_restaurant_in_poll_cannot_be_deleted(self):
        roma = Restaurant.objects.create(group=self.group, name='Pizzeria Roma')
        thai = Restaurant.objects.create(group=self.group, name='Thai Garden')
        poll = Poll.objects.create(group=self.group, date=timezone.localdate())
        poll.options.set([roma, thai])
        Vote.objects.create(poll=poll, user=self.anna, restaurant=roma)
        url = reverse('restaurants:delete', args=[self.group.pk, roma.pk])
        response = self.client.post(url, follow=True)
        self.assertContains(response, 'kommt in einer Abstimmung vor und kann deshalb nicht gelöscht werden.')
        self.assertTrue(Restaurant.objects.filter(pk=roma.pk).exists())
        self.assertEqual(poll.votes.count(), 1)

    def test_non_member_cannot_see_or_add(self):
        self.client.force_login(User.objects.create_user('carla', password='pw'))
        self.assertEqual(self.client.get(self.list_url()).status_code, 404)
        response = self.client.post(self.create_url(), restaurant_data(name='Hack'))
        self.assertEqual(response.status_code, 404)
        self.assertFalse(Restaurant.objects.exists())

    def test_restaurant_of_other_group_not_reachable_via_own_group(self):
        other = LunchGroup.objects.create(name='Andere Gruppe')
        foreign = Restaurant.objects.create(group=other, name='Fremd')
        response = self.client.post(reverse('restaurants:delete', args=[self.group.pk, foreign.pk]))
        self.assertEqual(response.status_code, 404)
        self.assertTrue(Restaurant.objects.filter(pk=foreign.pk).exists())


class RestaurantImageTests(RestaurantTestCase):
    def setUp(self):
        super().setUp()
        self.media = tempfile.mkdtemp()
        self.override = override_settings(MEDIA_ROOT=self.media)
        self.override.enable()

    def tearDown(self):
        self.override.disable()
        shutil.rmtree(self.media, ignore_errors=True)

    def test_upload_image(self):
        image = SimpleUploadedFile('roma.gif', TINY_GIF, content_type='image/gif')
        self.client.post(self.create_url(), {**restaurant_data(), 'image': image})
        restaurant = Restaurant.objects.get(name='Pizzeria Roma')
        self.assertTrue(restaurant.image.name.startswith('restaurants/'))
        self.assertContains(self.client.get(self.list_url()), restaurant.image.url)

    def test_non_image_file_is_rejected(self):
        fake = SimpleUploadedFile('virus.gif', b'kein bild', content_type='image/gif')
        self.client.post(self.create_url(), {**restaurant_data(), 'image': fake})
        self.assertFalse(Restaurant.objects.exists())

    def test_without_image_a_placeholder_is_shown(self):
        Restaurant.objects.create(group=self.group, name='Mensa')
        self.assertContains(self.client.get(self.list_url()), 'card-image placeholder')

    def test_remove_image(self):
        image = SimpleUploadedFile('roma.gif', TINY_GIF, content_type='image/gif')
        self.client.post(self.create_url(), {**restaurant_data(), 'image': image})
        restaurant = Restaurant.objects.get()
        edit_url = reverse('restaurants:edit', args=[self.group.pk, restaurant.pk])
        self.assertContains(self.client.get(edit_url), 'Bild entfernen')
        self.client.post(edit_url, {**restaurant_data(), 'image-clear': 'on'})
        restaurant.refresh_from_db()
        self.assertFalse(restaurant.image)