from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from families.models import Family, Membership

from .models import (
    ChatMessage,
    ChatRoom,
    DirectConversation,
    DirectMessage,
    ensure_default_rooms,
)


class ChatTests(TestCase):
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

    def test_chat_requires_login(self):
        response = self.client.get(reverse('chat:index'))

        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('accounts:login'), response.url)

    def test_default_rooms_are_created_for_family(self):
        self.client.force_login(self.member)

        response = self.client.get(reverse('chat:index'))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(ChatRoom.objects.filter(family=self.family).count(), 3)
        self.assertContains(response, 'Allgemein')
        self.assertContains(response, 'Organisation')
        self.assertContains(response, 'Wissen')

    def test_room_overview_shows_latest_message_and_count(self):
        ensure_default_rooms(self.family)
        room = ChatRoom.objects.get(family=self.family, key='general')
        ChatMessage.objects.create(
            room=room, author=self.owner, body='Erste Nachricht'
        )
        ChatMessage.objects.create(
            room=room, author=self.member, body='Neueste Nachricht'
        )
        self.client.force_login(self.member)

        response = self.client.get(reverse('chat:index'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '2 Nachrichten')
        self.assertContains(response, 'Neueste Nachricht')
        self.assertNotContains(response, 'Erste Nachricht')

    def test_family_member_can_send_message_and_see_it_on_dashboard(self):
        ensure_default_rooms(self.family)
        room = ChatRoom.objects.get(family=self.family, key='general')
        self.client.force_login(self.member)
        url = reverse('chat:room', args=[room.id])

        response = self.client.post(url, {'body': 'Hallo Familie'})

        self.assertRedirects(response, url)
        message = ChatMessage.objects.get(body='Hallo Familie')
        self.assertEqual(message.room, room)
        self.assertEqual(message.author, self.member)
        response = self.client.get(reverse('families:dashboard'))
        self.assertContains(response, 'Hallo Familie')

    def test_family_member_can_create_custom_room(self):
        self.client.force_login(self.member)

        response = self.client.post(
            reverse('chat:new_room'), {'name': 'Eltern'}
        )

        room = ChatRoom.objects.get(family=self.family, name='Eltern')
        self.assertRedirects(response, reverse('chat:room', args=[room.id]))
        self.assertTrue(room.key)

    def test_empty_message_is_not_saved(self):
        ensure_default_rooms(self.family)
        room = ChatRoom.objects.get(family=self.family, key='general')
        self.client.force_login(self.member)

        response = self.client.post(
            reverse('chat:room', args=[room.id]), {'body': ''}
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn('body', response.context['form'].errors)
        self.assertEqual(ChatMessage.objects.count(), 0)

    def test_room_history_is_not_rendered_as_flash_alerts(self):
        ensure_default_rooms(self.family)
        room = ChatRoom.objects.get(family=self.family, key='general')
        ChatMessage.objects.create(
            room=room, author=self.owner, body='Nur im Verlauf'
        )
        self.client.force_login(self.member)

        response = self.client.get(reverse('chat:room', args=[room.id]))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Nur im Verlauf')
        self.assertNotContains(response, 'alert alert-info')

    def test_other_family_room_is_not_visible(self):
        ensure_default_rooms(self.other_family)
        other_room = ChatRoom.objects.create(
            family=self.other_family, key='custom', name='Fremder Raum'
        )
        ChatMessage.objects.create(
            room=other_room, author=self.outsider, body='Geheim'
        )
        self.client.force_login(self.member)

        response = self.client.get(reverse('chat:room', args=[other_room.id]))
        self.assertEqual(response.status_code, 404)
        response = self.client.get(reverse('chat:index'))
        self.assertNotContains(response, 'Fremder Raum')
        self.assertNotContains(response, 'Geheim')


class DirectMessageTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.family = Family.objects.create(name='Familie', invite_code='family')
        cls.other_family = Family.objects.create(
            name='Andere Familie', invite_code='other-family'
        )
        cls.owner = User.objects.create_user(username='owner', password='password')
        cls.member = User.objects.create_user(username='member', password='password')
        cls.other_member = User.objects.create_user(
            username='other-member', password='password'
        )
        cls.outsider = User.objects.create_user(
            username='outsider', password='password'
        )
        cls.other_outsider = User.objects.create_user(
            username='other-outsider', password='password'
        )
        for user in (cls.owner, cls.member, cls.other_member):
            Membership.objects.create(family=cls.family, user=user)
        for user in (cls.outsider, cls.other_outsider):
            Membership.objects.create(family=cls.other_family, user=user)

    def create_conversation(self, user1=None, user2=None, family=None):
        user1 = user1 or self.owner
        user2 = user2 or self.member
        user1, user2 = sorted((user1, user2), key=lambda user: user.id)
        return DirectConversation.objects.create(
            family=family or self.family, user1=user1, user2=user2
        )

    def test_direct_messages_require_login(self):
        response = self.client.get(reverse('chat:direct_index'))

        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('accounts:login'), response.url)

    def test_recipient_choices_are_limited_to_same_family(self):
        self.client.force_login(self.member)

        response = self.client.get(reverse('chat:new_conversation'))

        self.assertEqual(response.status_code, 200)
        recipients = response.context['form'].fields['recipient'].queryset
        self.assertEqual(
            set(recipients), {self.owner, self.other_member}
        )

    def test_member_can_start_conversation_and_send_message(self):
        self.client.force_login(self.member)

        response = self.client.post(
            reverse('chat:new_conversation'), {'recipient': self.owner.id}
        )

        conversation = DirectConversation.objects.get()
        conversation_url = reverse('chat:conversation', args=[conversation.id])
        self.assertRedirects(response, conversation_url)
        response = self.client.post(conversation_url, {'body': 'Privat für owner'})
        self.assertRedirects(response, conversation_url)
        message = DirectMessage.objects.get()
        self.assertEqual(message.conversation, conversation)
        self.assertEqual(message.sender, self.member)
        self.assertEqual(message.body, 'Privat für owner')

    def test_conversation_is_reused_for_same_pair(self):
        self.client.force_login(self.member)
        self.client.post(
            reverse('chat:new_conversation'), {'recipient': self.owner.id}
        )
        self.client.force_login(self.owner)

        response = self.client.post(
            reverse('chat:new_conversation'), {'recipient': self.member.id}
        )

        self.assertEqual(DirectConversation.objects.count(), 1)
        conversation = DirectConversation.objects.get()
        self.assertRedirects(
            response, reverse('chat:conversation', args=[conversation.id])
        )

    def test_other_family_recipient_is_rejected(self):
        self.client.force_login(self.member)

        response = self.client.post(
            reverse('chat:new_conversation'), {'recipient': self.outsider.id}
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn('recipient', response.context['form'].errors)
        self.assertFalse(DirectConversation.objects.exists())

    def test_non_participant_cannot_read_conversation(self):
        conversation = self.create_conversation()
        DirectMessage.objects.create(
            conversation=conversation,
            sender=self.owner,
            body='Vertrauliche Nachricht',
        )
        self.client.force_login(self.other_member)

        response = self.client.get(
            reverse('chat:conversation', args=[conversation.id])
        )
        self.assertEqual(response.status_code, 404)
        response = self.client.get(reverse('chat:direct_index'))
        self.assertNotContains(response, 'Vertrauliche Nachricht')

    def test_other_family_conversation_is_not_visible(self):
        conversation = self.create_conversation(
            user1=self.outsider,
            user2=self.other_outsider,
            family=self.other_family,
        )
        self.client.force_login(self.member)

        response = self.client.get(
            reverse('chat:conversation', args=[conversation.id])
        )

        self.assertEqual(response.status_code, 404)

    def test_empty_private_message_is_not_saved(self):
        conversation = self.create_conversation()
        self.client.force_login(self.member)

        response = self.client.post(
            reverse('chat:conversation', args=[conversation.id]), {'body': ''}
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn('body', response.context['form'].errors)
        self.assertFalse(DirectMessage.objects.exists())

    def test_direct_index_shows_latest_message_and_count(self):
        conversation = self.create_conversation()
        DirectMessage.objects.create(
            conversation=conversation,
            sender=self.owner,
            body='Erste private Nachricht',
        )
        DirectMessage.objects.create(
            conversation=conversation,
            sender=self.member,
            body='Neueste private Nachricht',
        )
        self.client.force_login(self.owner)

        response = self.client.get(reverse('chat:direct_index'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '2 Nachrichten')
        self.assertContains(response, 'Neueste private Nachricht')
        self.assertNotContains(response, 'Erste private Nachricht')

    def test_private_history_is_not_rendered_as_flash_alerts(self):
        conversation = self.create_conversation()
        DirectMessage.objects.create(
            conversation=conversation,
            sender=self.owner,
            body='Nur im privaten Verlauf',
        )
        self.client.force_login(self.member)

        response = self.client.get(
            reverse('chat:conversation', args=[conversation.id])
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Nur im privaten Verlauf')
        self.assertNotContains(response, 'alert alert-info')

    def test_dashboard_only_contains_own_conversations(self):
        own_conversation = self.create_conversation()
        self.create_conversation(user2=self.other_member)
        self.client.force_login(self.member)

        response = self.client.get(reverse('families:dashboard'))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            [item.id for item in response.context['recent_direct_conversations']],
            [own_conversation.id],
        )


class PollingTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.family = Family.objects.create(name='Familie', invite_code='family')
        cls.other_family = Family.objects.create(
            name='Andere Familie', invite_code='other-family'
        )
        cls.owner = User.objects.create_user(username='owner', password='password')
        cls.member = User.objects.create_user(username='member', password='password')
        cls.other_member = User.objects.create_user(
            username='other-member', password='password'
        )
        cls.outsider = User.objects.create_user(
            username='outsider', password='password'
        )
        for user in (cls.owner, cls.member, cls.other_member):
            Membership.objects.create(family=cls.family, user=user)
        Membership.objects.create(family=cls.other_family, user=cls.outsider)

    def create_room(self, family=None):
        return ChatRoom.objects.create(
            family=family or self.family, key='general', name='Allgemein'
        )

    def create_conversation(self):
        user1, user2 = sorted((self.owner, self.member), key=lambda user: user.id)
        return DirectConversation.objects.create(
            family=self.family, user1=user1, user2=user2
        )

    def test_polling_requires_login(self):
        room = self.create_room()

        response = self.client.get(reverse('chat:room_messages', args=[room.id]))

        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('accounts:login'), response.url)

    def test_room_polling_returns_only_newer_family_messages(self):
        room = self.create_room()
        old_message = ChatMessage.objects.create(
            room=room, author=self.owner, body='Alt'
        )
        new_message = ChatMessage.objects.create(
            room=room, author=self.owner, body='Neu'
        )
        other_room = self.create_room(family=self.other_family)
        ChatMessage.objects.create(
            room=other_room, author=self.outsider, body='Fremd'
        )
        self.client.force_login(self.member)

        response = self.client.get(
            reverse('chat:room_messages', args=[room.id]),
            {'since_id': old_message.id},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Cache-Control'], 'no-store')
        data = response.json()
        self.assertEqual(data['last_id'], new_message.id)
        self.assertEqual(len(data['messages']), 1)
        self.assertEqual(data['messages'][0]['body'], 'Neu')
        self.assertEqual(data['messages'][0]['sender'], 'owner')

    def test_room_polling_rejects_other_family(self):
        room = self.create_room(family=self.other_family)
        self.client.force_login(self.member)

        response = self.client.get(reverse('chat:room_messages', args=[room.id]))

        self.assertEqual(response.status_code, 404)

    def test_direct_polling_is_participant_only(self):
        conversation = self.create_conversation()
        DirectMessage.objects.create(
            conversation=conversation, sender=self.owner, body='Privat'
        )
        self.client.force_login(self.other_member)

        response = self.client.get(
            reverse('chat:direct_messages', args=[conversation.id])
        )
        self.assertEqual(response.status_code, 404)

        self.client.force_login(self.owner)
        response = self.client.get(
            reverse('chat:direct_messages', args=[conversation.id])
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['messages'][0]['body'], 'Privat')

    def test_direct_polling_filters_since_id(self):
        conversation = self.create_conversation()
        first = DirectMessage.objects.create(
            conversation=conversation, sender=self.owner, body='Erste'
        )
        second = DirectMessage.objects.create(
            conversation=conversation, sender=self.member, body='Zweite'
        )
        self.client.force_login(self.member)

        response = self.client.get(
            reverse('chat:direct_messages', args=[conversation.id]),
            {'since_id': first.id},
        )

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data['last_id'], second.id)
        self.assertEqual([item['body'] for item in data['messages']], ['Zweite'])

    def test_invalid_since_id_is_handled(self):
        room = self.create_room()
        ChatMessage.objects.create(room=room, author=self.owner, body='Vorhanden')
        self.client.force_login(self.member)

        response = self.client.get(
            reverse('chat:room_messages', args=[room.id]),
            {'since_id': 'invalid'},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json()['messages']), 1)
