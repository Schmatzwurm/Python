import mimetypes
import uuid
from pathlib import Path

from django.conf import settings
from django.db import models

from families.models import Family

MAX_FILE_SIZE = 20 * 1024 * 1024
IMAGE_CONTENT_TYPES = {'image/jpeg', 'image/png', 'image/gif', 'image/webp'}


def document_upload_to(instance, filename):
    extension = Path(filename).suffix.lower()[:10]
    return f'documents/{instance.family_id}/{uuid.uuid4().hex}{extension}'


class Document(models.Model):
    family = models.ForeignKey(
        Family, on_delete=models.CASCADE, related_name='documents'
    )
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='family_documents',
    )
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    file = models.FileField(upload_to=document_upload_to, max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.title

    @property
    def content_type(self):
        return mimetypes.guess_type(self.file.name)[0] or 'application/octet-stream'

    @property
    def is_image(self):
        return self.content_type in IMAGE_CONTENT_TYPES
