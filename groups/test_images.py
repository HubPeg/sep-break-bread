from io import BytesIO
from tempfile import TemporaryDirectory

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse
from PIL import Image

from .models import LunchGroup


class GroupImageTests(TestCase):
    def setUp(self):
        self.client.force_login(get_user_model().objects.create_user('anna'))
        self.url = reverse('groups:create')

    def test_upload_and_display(self):
        data = BytesIO()
        Image.new('RGB', (5, 5)).save(data, format='PNG')
        image = SimpleUploadedFile('bild.png', data.getvalue(), content_type='image/png')
        with TemporaryDirectory() as folder, self.settings(MEDIA_ROOT=folder):
            self.client.post(self.url, {'name': 'Runde', 'image': image})
            group = LunchGroup.objects.get()
            self.assertTrue(group.image)
            self.assertContains(self.client.get(reverse('groups:list')), group.image.url)

    def test_invalid_image(self):
        image = SimpleUploadedFile('bild.png', b'kein Bild')
        response = self.client.post(self.url, {'name': 'Runde', 'image': image})
        self.assertIn('image', response.context['form'].errors)
        self.assertFalse(LunchGroup.objects.exists())
