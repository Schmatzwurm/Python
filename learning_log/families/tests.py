from io import StringIO

from django.contrib.auth.models import User
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from .models import Family, Membership


class FamilyRegistrationTests(TestCase):
    def setUp(self):
        self.family = Family.objects.create(
            name='Testfamilie', invite_code='family-code'
        )

    def registration_data(self, invite_code='family-code'):
        return {
            'username': 'newmember',
            'password1': 'a-strong-family-password-123',
            'password2': 'a-strong-family-password-123',
            'invite_code': invite_code,
        }

    def test_invalid_invite_code_does_not_create_user(self):
        response = self.client.post(
            reverse('accounts:register'),
            self.registration_data(invite_code='wrong-code'),
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(username='newmember').exists())
        self.assertContains(response, 'ungültig')

    def test_valid_invite_code_creates_user_and_membership(self):
        response = self.client.post(
            reverse('accounts:register'), self.registration_data()
        )

        self.assertRedirects(response, reverse('families:dashboard'))
        user = User.objects.get(username='newmember')
        membership = Membership.objects.get(user=user)
        self.assertEqual(membership.family, self.family)
        self.assertEqual(membership.role, Membership.Role.MEMBER)

    def test_create_family_command_assigns_admin(self):
        user = User.objects.create_user(username='admin', password='password')
        output = StringIO()

        call_command(
            'create_family', 'Kommandofamilie', user='admin', stdout=output
        )

        family = Family.objects.get(name='Kommandofamilie')
        membership = Membership.objects.get(user=user)
        self.assertEqual(membership.family, family)
        self.assertEqual(membership.role, Membership.Role.ADMIN)
        self.assertIn(family.invite_code, output.getvalue())

    def test_user_without_membership_sees_setup_message(self):
        user = User.objects.create_user(username='lonely', password='password')
        self.client.force_login(user)

        response = self.client.get(reverse('families:dashboard'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Keine Familie zugeordnet')
