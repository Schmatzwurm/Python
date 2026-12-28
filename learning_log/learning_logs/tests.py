from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import Topic


class TopicVisibilityTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.owner = User.objects.create_user(username='owner', password='password')
        cls.other_user = User.objects.create_user(username='other', password='password')

    def test_new_topic_form_has_visibility_toggle(self):
        self.client.force_login(self.owner)

        response = self.client.get(reverse('learning_logs:new_topic'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'id="id_public"')
        self.assertContains(response, 'visibility-toggle')
        self.assertContains(response, 'Private')
        self.assertContains(response, 'Public')

    def test_new_topic_defaults_to_private(self):
        self.client.force_login(self.owner)

        response = self.client.post(
            reverse('learning_logs:new_topic'), {'text': 'Private topic'}
        )

        self.assertRedirects(response, reverse('learning_logs:topics'))
        topic = Topic.objects.get(text='Private topic')
        self.assertFalse(topic.public)
        self.assertEqual(topic.owner, self.owner)

    def test_new_topic_can_be_public(self):
        self.client.force_login(self.owner)

        response = self.client.post(
            reverse('learning_logs:new_topic'),
            {'text': 'Public topic', 'public': 'on'},
        )

        self.assertRedirects(response, reverse('learning_logs:topics'))
        self.assertTrue(Topic.objects.get(text='Public topic').public)

    def test_public_topics_are_visible_but_private_topics_are_not(self):
        public_topic = Topic.objects.create(
            text='Public topic', owner=self.owner, public=True
        )
        private_topic = Topic.objects.create(
            text='Private topic', owner=self.owner, public=False
        )

        response = self.client.get(reverse('learning_logs:topics'))
        self.assertContains(response, public_topic.text)
        self.assertNotContains(response, private_topic.text)

        response = self.client.get(
            reverse('learning_logs:topic', args=[public_topic.id])
        )
        self.assertEqual(response.status_code, 200)

        response = self.client.get(
            reverse('learning_logs:topic', args=[private_topic.id])
        )
        self.assertEqual(response.status_code, 404)

    def test_owner_can_view_private_topic(self):
        topic = Topic.objects.create(text='Private topic', owner=self.owner)
        self.client.force_login(self.owner)

        response = self.client.get(reverse('learning_logs:topic', args=[topic.id]))

        self.assertEqual(response.status_code, 200)

    def test_only_owner_can_add_entries_to_a_topic(self):
        topic = Topic.objects.create(
            text='Public topic', owner=self.owner, public=True
        )
        self.client.force_login(self.other_user)

        response = self.client.get(reverse('learning_logs:new_entry', args=[topic.id]))
        self.assertEqual(response.status_code, 404)
        response = self.client.post(
            reverse('learning_logs:new_entry', args=[topic.id]),
            {'text': 'Not allowed'},
        )
        self.assertEqual(response.status_code, 404)
        self.assertEqual(topic.entry_set.count(), 0)

        self.client.force_login(self.owner)
        response = self.client.post(
            reverse('learning_logs:new_entry', args=[topic.id]),
            {'text': 'Allowed'},
        )
        self.assertRedirects(
            response, reverse('learning_logs:topic', args=[topic.id])
        )
        self.assertEqual(topic.entry_set.count(), 1)

    def test_only_owner_can_change_topic_visibility(self):
        topic = Topic.objects.create(text='Private topic', owner=self.owner)
        url = reverse('learning_logs:edit_topic', args=[topic.id])
        self.client.force_login(self.other_user)

        response = self.client.get(url)
        self.assertEqual(response.status_code, 404)
        response = self.client.post(url, {'text': 'Changed', 'public': 'on'})
        self.assertEqual(response.status_code, 404)
        topic.refresh_from_db()
        self.assertEqual(topic.text, 'Private topic')
        self.assertFalse(topic.public)

        self.client.force_login(self.owner)
        response = self.client.post(url, {'text': 'Changed', 'public': 'on'})
        self.assertRedirects(
            response, reverse('learning_logs:topic', args=[topic.id])
        )
        topic.refresh_from_db()
        self.assertEqual(topic.text, 'Changed')
        self.assertTrue(topic.public)
