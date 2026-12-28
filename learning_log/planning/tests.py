from datetime import datetime, timezone as datetime_timezone

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from families.models import Family, Membership

from .models import Event, Task


class PlanningTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.family = Family.objects.create(name='Familie', invite_code='family')
        cls.other_family = Family.objects.create(
            name='Andere Familie', invite_code='other-family'
        )
        cls.owner = User.objects.create_user(username='owner', password='password')
        cls.member = User.objects.create_user(username='member', password='password')
        cls.outsider = User.objects.create_user(
            username='outsider', password='password'
        )
        Membership.objects.create(family=cls.family, user=cls.owner)
        Membership.objects.create(family=cls.family, user=cls.member)
        Membership.objects.create(family=cls.other_family, user=cls.outsider)

    def test_calendar_requires_login(self):
        response = self.client.get(reverse('planning:calendar'))

        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('accounts:login'), response.url)

    def test_new_event_assigns_family_and_creator(self):
        self.client.force_login(self.member)

        response = self.client.post(
            reverse('planning:new_event'),
            {
                'title': 'Familienfest',
                'description': 'Gemeinsam Zeit verbringen',
                'start_at': '2027-01-10T18:00',
                'end_at': '2027-01-10T20:00',
                'location': 'Zuhause',
            },
        )

        self.assertRedirects(response, reverse('planning:calendar'))
        event = Event.objects.get(title='Familienfest')
        self.assertEqual(event.family, self.family)
        self.assertEqual(event.created_by, self.member)
        self.assertEqual(event.location, 'Zuhause')

    def test_event_end_cannot_be_before_start(self):
        self.client.force_login(self.member)

        response = self.client.post(
            reverse('planning:new_event'),
            {
                'title': 'Ungültiger Termin',
                'start_at': '2027-01-10T20:00',
                'end_at': '2027-01-10T18:00',
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn('end_at', response.context['form'].errors)
        self.assertFalse(Event.objects.filter(title='Ungültiger Termin').exists())

    def test_calendar_only_contains_own_family_events(self):
        Event.objects.create(
            family=self.family,
            created_by=self.owner,
            title='Eigener Termin',
            start_at=datetime(2027, 1, 10, 18, 0, tzinfo=datetime_timezone.utc),
        )
        Event.objects.create(
            family=self.other_family,
            created_by=self.outsider,
            title='Fremder Termin',
            start_at=datetime(2027, 1, 11, 18, 0, tzinfo=datetime_timezone.utc),
        )
        self.client.force_login(self.member)

        response = self.client.get(reverse('planning:calendar'))

        self.assertContains(response, 'Eigener Termin')
        self.assertNotContains(response, 'Fremder Termin')

    def test_task_assignee_must_be_family_member(self):
        self.client.force_login(self.member)

        response = self.client.post(
            reverse('planning:new_task'),
            {
                'title': 'Ungültige Aufgabe',
                'assignee': self.outsider.id,
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn('assignee', response.context['form'].errors)
        self.assertFalse(Task.objects.filter(title='Ungültige Aufgabe').exists())

    def test_new_task_assigns_family_creator_and_assignee(self):
        self.client.force_login(self.member)

        response = self.client.post(
            reverse('planning:new_task'),
            {
                'title': 'Einkaufen',
                'description': 'Wocheneinkauf',
                'assignee': self.owner.id,
                'due_date': '2027-01-12',
            },
        )

        self.assertRedirects(response, reverse('planning:tasks'))
        task = Task.objects.get(title='Einkaufen')
        self.assertEqual(task.family, self.family)
        self.assertEqual(task.created_by, self.member)
        self.assertEqual(task.assignee, self.owner)
        self.assertEqual(task.due_date.isoformat(), '2027-01-12')

    def test_family_member_can_edit_event_and_task(self):
        event = Event.objects.create(
            family=self.family,
            created_by=self.owner,
            title='Alter Termin',
            start_at=datetime(2027, 1, 10, 18, 0, tzinfo=datetime_timezone.utc),
        )
        task = Task.objects.create(
            family=self.family, created_by=self.owner, title='Alte Aufgabe'
        )
        self.client.force_login(self.member)

        response = self.client.post(
            reverse('planning:edit_event', args=[event.id]),
            {'title': 'Neuer Termin', 'start_at': '2027-01-11T18:00'},
        )
        self.assertRedirects(response, reverse('planning:calendar'))
        event.refresh_from_db()
        self.assertEqual(event.title, 'Neuer Termin')

        response = self.client.post(
            reverse('planning:edit_task', args=[task.id]),
            {'title': 'Neue Aufgabe', 'assignee': self.member.id},
        )
        self.assertRedirects(response, reverse('planning:tasks'))
        task.refresh_from_db()
        self.assertEqual(task.title, 'Neue Aufgabe')
        self.assertEqual(task.assignee, self.member)

    def test_family_member_can_delete_planning_objects(self):
        event = Event.objects.create(
            family=self.family,
            created_by=self.owner,
            title='Zu löschender Termin',
            start_at=datetime(2027, 1, 10, 18, 0, tzinfo=datetime_timezone.utc),
        )
        task = Task.objects.create(
            family=self.family, created_by=self.owner, title='Zu löschende Aufgabe'
        )
        self.client.force_login(self.member)

        response = self.client.post(
            reverse('planning:delete_event', args=[event.id])
        )
        self.assertRedirects(response, reverse('planning:calendar'))
        self.assertFalse(Event.objects.filter(pk=event.id).exists())

        response = self.client.post(
            reverse('planning:delete_task', args=[task.id])
        )
        self.assertRedirects(response, reverse('planning:tasks'))
        self.assertFalse(Task.objects.filter(pk=task.id).exists())

    def test_task_can_be_completed_and_reopened(self):
        task = Task.objects.create(
            family=self.family, created_by=self.owner, title='Einkaufen'
        )
        self.client.force_login(self.member)
        url = reverse('planning:toggle_task', args=[task.id])

        response = self.client.post(url)
        self.assertRedirects(response, reverse('planning:tasks'))
        task.refresh_from_db()
        self.assertTrue(task.is_done)
        self.assertIsNotNone(task.completed_at)

        response = self.client.post(url)
        self.assertRedirects(response, reverse('planning:tasks'))
        task.refresh_from_db()
        self.assertFalse(task.is_done)
        self.assertIsNone(task.completed_at)

    def test_other_family_cannot_change_planning_objects(self):
        event = Event.objects.create(
            family=self.family,
            created_by=self.owner,
            title='Familien Termin',
            start_at=datetime(2027, 1, 10, 18, 0, tzinfo=datetime_timezone.utc),
        )
        task = Task.objects.create(
            family=self.family, created_by=self.owner, title='Familien Aufgabe'
        )
        self.client.force_login(self.outsider)

        response = self.client.get(
            reverse('planning:edit_event', args=[event.id])
        )
        self.assertEqual(response.status_code, 404)
        response = self.client.post(
            reverse('planning:toggle_task', args=[task.id])
        )
        self.assertEqual(response.status_code, 404)
        task.refresh_from_db()
        self.assertFalse(task.is_done)
