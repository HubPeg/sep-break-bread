from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

User = get_user_model()
PASSWORD = 'Sicheres-Passwort-42'

def signup_data(username='anna', email='anna@example.com', password2=PASSWORD):
    return {'username': username, 'email': email, 'password1': PASSWORD, 'password2': password2}


class SignUpTests(TestCase):
    def test_empty_signup(self):
        response = self.client.post(reverse('signup'), {})
        self.assertIn('email', response.context['form'].errors)

    def test_signup_creates_account_and_logs_in(self):
        response = self.client.post(reverse('signup'), signup_data())
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse('groups:list'))
        user = User.objects.get(username='anna')
        self.assertEqual(user.email, 'anna@example.com')
        self.assertEqual(int(self.client.session['_auth_user_id']), user.pk)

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
