from django.test import TestCase
from django.urls import reverse


class AuthPageTests(TestCase):
    def test_login_form_uses_german_labels(self):
        response = self.client.get(reverse('accounts:login'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Benutzername')
        self.assertContains(response, 'Passwort')

    def test_registration_form_uses_german_labels(self):
        response = self.client.get(reverse('accounts:register'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Familien-Code')
        self.assertContains(response, 'Benutzername')
        self.assertContains(response, 'Passwort bestätigen')
