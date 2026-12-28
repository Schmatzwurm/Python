from django.conf import settings
from django.db import models
from django.db.models import Q

from families.models import Family

DEFAULT_ROOMS = (
    ('general', 'Allgemein'),
    ('organization', 'Organisation'),
    ('knowledge', 'Wissen'),
)


class ChatRoom(models.Model):
    family = models.ForeignKey(
        Family, on_delete=models.CASCADE, related_name='chat_rooms'
    )
    key = models.CharField(max_length=40)
    name = models.CharField(max_length=100)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']
        constraints = [
            models.UniqueConstraint(
                fields=['family', 'key'], name='unique_family_chat_room_key'
            )
        ]

    def __str__(self):
        return self.name

    @property
    def latest_message(self):
        if hasattr(self, 'latest_messages'):
            latest_messages = self.latest_messages
            return latest_messages[0] if latest_messages else None
        return (
            self.messages.select_related('author')
            .order_by('-created_at', '-pk')
            .first()
        )


class ChatMessage(models.Model):
    room = models.ForeignKey(
        ChatRoom, on_delete=models.CASCADE, related_name='messages'
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='chat_messages',
    )
    body = models.TextField(max_length=2000)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at']

    def __str__(self):
        return f'{self.author}: {self.body[:40]}'


class DirectConversationQuerySet(models.QuerySet):
    def for_user(self, family, user):
        return self.filter(family=family).filter(Q(user1=user) | Q(user2=user))


class DirectConversation(models.Model):
    family = models.ForeignKey(
        Family, on_delete=models.CASCADE, related_name='direct_conversations'
    )
    user1 = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='direct_conversations_as_user1',
    )
    user2 = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='direct_conversations_as_user2',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = DirectConversationQuerySet.as_manager()

    class Meta:
        ordering = ['-updated_at']
        constraints = [
            models.UniqueConstraint(
                fields=['family', 'user1', 'user2'],
                name='unique_family_direct_conversation',
            )
        ]

    def __str__(self):
        return f'{self.user1} ↔ {self.user2}'

    def get_other_user(self, user):
        if self.user1_id == user.id:
            return self.user2
        if self.user2_id == user.id:
            return self.user1
        return None

    @property
    def latest_message(self):
        if hasattr(self, 'latest_messages'):
            latest_messages = self.latest_messages
            return latest_messages[0] if latest_messages else None
        return (
            self.messages.select_related('sender')
            .order_by('-created_at', '-pk')
            .first()
        )


class DirectMessage(models.Model):
    conversation = models.ForeignKey(
        DirectConversation, on_delete=models.CASCADE, related_name='messages'
    )
    sender = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='direct_messages',
    )
    body = models.TextField(max_length=2000)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at']

    def __str__(self):
        return f'{self.sender}: {self.body[:40]}'


def ensure_default_rooms(family):
    for key, name in DEFAULT_ROOMS:
        ChatRoom.objects.get_or_create(
            family=family, key=key, defaults={'name': name}
        )
