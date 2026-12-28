from django.conf import settings
from django.db import models
from django.db.models import Q

from families.models import Family


class PostQuerySet(models.QuerySet):
    def visible_to(self, family, user):
        return self.filter(family=family).filter(
            Q(visibility=self.model.Visibility.FAMILY) | Q(author=user)
        )


class Post(models.Model):
    class Visibility(models.TextChoices):
        FAMILY = 'family', 'Familie'
        PRIVATE = 'private', 'Privat'

    family = models.ForeignKey(
        Family, on_delete=models.CASCADE, related_name='posts'
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='hub_posts',
    )
    body = models.TextField(max_length=2000)
    visibility = models.CharField(
        max_length=20,
        choices=Visibility.choices,
        default=Visibility.FAMILY,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = PostQuerySet.as_manager()

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.author}: {self.body[:40]}'


class Comment(models.Model):
    post = models.ForeignKey(
        Post, on_delete=models.CASCADE, related_name='comments'
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='hub_comments',
    )
    body = models.TextField(max_length=1000)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at']

    def __str__(self):
        return f'{self.author}: {self.body[:40]}'
