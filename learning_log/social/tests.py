from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from families.models import Family, Membership

from .models import Comment, Post


class FamilyFeedTests(TestCase):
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

    def test_feed_contains_only_family_and_own_private_posts(self):
        Post.objects.create(
            family=self.family,
            author=self.owner,
            body='Familiennews',
            visibility=Post.Visibility.FAMILY,
        )
        Post.objects.create(
            family=self.family,
            author=self.member,
            body='Mein privater Beitrag',
            visibility=Post.Visibility.PRIVATE,
        )
        Post.objects.create(
            family=self.family,
            author=self.owner,
            body='Fremder privater Beitrag',
            visibility=Post.Visibility.PRIVATE,
        )
        Post.objects.create(
            family=self.other_family,
            author=self.outsider,
            body='Beitrag aus anderer Familie',
            visibility=Post.Visibility.FAMILY,
        )
        self.client.force_login(self.member)

        response = self.client.get(reverse('social:feed'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Familiennews')
        self.assertContains(response, 'Mein privater Beitrag')
        self.assertNotContains(response, 'Fremder privater Beitrag')
        self.assertNotContains(response, 'Beitrag aus anderer Familie')

    def test_new_post_assigns_family_and_author(self):
        self.client.force_login(self.member)

        response = self.client.post(
            reverse('social:new_post'),
            {'body': 'Neuer Familienbeitrag', 'visibility': Post.Visibility.FAMILY},
        )

        self.assertRedirects(response, reverse('social:feed'))
        post = Post.objects.get(body='Neuer Familienbeitrag')
        self.assertEqual(post.family, self.family)
        self.assertEqual(post.author, self.member)

    def test_private_post_is_not_visible_to_other_family_member(self):
        post = Post.objects.create(
            family=self.family,
            author=self.owner,
            body='Nur für mich',
            visibility=Post.Visibility.PRIVATE,
        )
        self.client.force_login(self.member)

        response = self.client.get(reverse('social:post_detail', args=[post.id]))

        self.assertEqual(response.status_code, 404)

    def test_family_member_can_comment_on_visible_post(self):
        post = Post.objects.create(
            family=self.family,
            author=self.owner,
            body='Familiennews',
            visibility=Post.Visibility.FAMILY,
        )
        self.client.force_login(self.member)

        response = self.client.post(
            reverse('social:add_comment', args=[post.id]),
            {'body': 'Ein Kommentar'},
        )

        self.assertRedirects(
            response, reverse('social:post_detail', args=[post.id])
        )
        comment = Comment.objects.get(body='Ein Kommentar')
        self.assertEqual(comment.post, post)
        self.assertEqual(comment.author, self.member)

    def test_anonymous_user_is_redirected_to_login(self):
        response = self.client.get(reverse('social:feed'))

        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('accounts:login'), response.url)
