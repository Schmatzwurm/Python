import shutil
import tempfile
from unittest.mock import patch

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

from families.models import Family, Membership

from .models import Document


class DocumentTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.media_root = tempfile.mkdtemp()
        cls.media_override = override_settings(MEDIA_ROOT=cls.media_root)
        cls.media_override.enable()
        super().setUpClass()

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        cls.media_override.disable()
        shutil.rmtree(cls.media_root, ignore_errors=True)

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
        Membership.objects.create(
            family=cls.family, user=cls.owner, role=Membership.Role.ADMIN
        )
        Membership.objects.create(family=cls.family, user=cls.member)
        Membership.objects.create(family=cls.other_family, user=cls.outsider)

    def create_document(
        self,
        title='Familiennotiz',
        filename='note.txt',
        content=b'contents',
        content_type='text/plain',
        family=None,
        uploaded_by=None,
    ):
        return Document.objects.create(
            family=family or self.family,
            uploaded_by=uploaded_by or self.owner,
            title=title,
            file=SimpleUploadedFile(filename, content, content_type=content_type),
        )

    def test_documents_require_login(self):
        response = self.client.get(reverse('documents:index'))

        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('accounts:login'), response.url)

    def test_upload_assigns_family_and_uploader(self):
        self.client.force_login(self.member)

        response = self.client.post(
            reverse('documents:new'),
            {
                'title': 'Familienbericht',
                'description': 'Wichtig für alle',
                'file': SimpleUploadedFile('report.txt', b'hello'),
            },
        )

        self.assertRedirects(response, reverse('documents:index'))
        document = Document.objects.get(title='Familienbericht')
        self.assertEqual(document.family, self.family)
        self.assertEqual(document.uploaded_by, self.member)
        self.assertTrue(document.file.storage.exists(document.file.name))

    def test_library_is_limited_to_own_family(self):
        self.create_document(title='Familienfoto', filename='photo.png')
        self.create_document(
            title='Fremde Notiz', family=self.other_family, uploaded_by=self.outsider
        )
        self.client.force_login(self.member)

        response = self.client.get(reverse('documents:index'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Familienfoto')
        self.assertNotContains(response, 'Fremde Notiz')
        self.assertEqual(response.context['photo_count'], 1)

    def test_family_member_can_download_document(self):
        document = self.create_document(content=b'private contents')
        self.client.force_login(self.member)

        response = self.client.get(
            reverse('documents:download', args=[document.id])
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(b''.join(response.streaming_content), b'private contents')
        self.assertTrue(response['Content-Disposition'].startswith('attachment'))
        self.assertEqual(response['X-Content-Type-Options'], 'nosniff')

    def test_photo_is_served_inline(self):
        document = self.create_document(
            title='Foto', filename='photo.png', content=b'png', content_type='image/png'
        )
        self.client.force_login(self.member)

        response = self.client.get(
            reverse('documents:download', args=[document.id])
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'image/png')
        self.assertFalse(
            response.get('Content-Disposition', '').startswith('attachment')
        )

    def test_other_family_download_is_not_available(self):
        document = self.create_document(
            family=self.other_family, uploaded_by=self.outsider
        )
        self.client.force_login(self.member)

        response = self.client.get(
            reverse('documents:download', args=[document.id])
        )

        self.assertEqual(response.status_code, 404)

    def test_member_cannot_delete_another_members_document(self):
        document = self.create_document(uploaded_by=self.owner)
        file_name = document.file.name
        self.client.force_login(self.member)

        response = self.client.post(
            reverse('documents:delete', args=[document.id])
        )

        self.assertEqual(response.status_code, 403)
        self.assertTrue(Document.objects.filter(pk=document.pk).exists())
        self.assertTrue(document.file.storage.exists(file_name))

    def test_owner_can_delete_document_and_file(self):
        document = self.create_document(uploaded_by=self.owner)
        file_name = document.file.name
        self.client.force_login(self.owner)

        response = self.client.post(
            reverse('documents:delete', args=[document.id])
        )

        self.assertRedirects(response, reverse('documents:index'))
        self.assertFalse(Document.objects.filter(pk=document.pk).exists())
        self.assertFalse(document.file.storage.exists(file_name))

    def test_family_admin_can_delete_other_users_document(self):
        document = self.create_document(uploaded_by=self.member)
        self.client.force_login(self.owner)

        response = self.client.post(
            reverse('documents:delete', args=[document.id])
        )

        self.assertRedirects(response, reverse('documents:index'))
        self.assertFalse(Document.objects.filter(pk=document.pk).exists())

    def test_oversized_upload_is_rejected(self):
        self.client.force_login(self.member)

        with patch('documents.forms.MAX_FILE_SIZE', 3):
            response = self.client.post(
                reverse('documents:new'),
                {
                    'title': 'Zu groß',
                    'file': SimpleUploadedFile('large.txt', b'four'),
                },
            )

        self.assertEqual(response.status_code, 200)
        self.assertIn('file', response.context['form'].errors)
        self.assertFalse(Document.objects.filter(title='Zu groß').exists())

    def test_dashboard_shows_recent_documents(self):
        self.create_document(title='Dashboard-Datei')
        self.client.force_login(self.member)

        response = self.client.get(reverse('families:dashboard'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Dashboard-Datei')
        self.assertEqual(response.context['document_count'], 1)
