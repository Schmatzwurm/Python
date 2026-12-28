import secrets

from django.conf import settings
from django.db import models


def generate_invite_code():
    return secrets.token_urlsafe(12)


class Family(models.Model):
    name = models.CharField(max_length=100)
    invite_code = models.CharField(
        max_length=32, unique=True, default=generate_invite_code
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name


class Membership(models.Model):
    class Role(models.TextChoices):
        ADMIN = 'admin', 'Administrator'
        MEMBER = 'member', 'Mitglied'

    family = models.ForeignKey(
        Family, on_delete=models.CASCADE, related_name='memberships'
    )
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='family_membership',
    )
    role = models.CharField(
        max_length=20, choices=Role.choices, default=Role.MEMBER
    )
    joined_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['joined_at']

    def __str__(self):
        return f'{self.user} in {self.family}'


def get_membership(user):
    return Membership.objects.filter(user=user).select_related('family').first()
