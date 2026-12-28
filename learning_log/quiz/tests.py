from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from families.models import Family, Membership

from .models import (
    QuizAnswer,
    QuizMatch,
    QuizMatchQuestion,
    QuizQuestion,
    ensure_default_questions,
)


class QuizTests(TestCase):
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

    def create_match(self, question=None):
        ensure_default_questions(self.family)
        user1, user2 = sorted((self.owner, self.member), key=lambda user: user.id)
        match = QuizMatch.objects.create(
            family=self.family, player1=user1, player2=user2
        )
        if question is None:
            questions = list(
                QuizQuestion.objects.filter(family=self.family, active=True)
                .order_by('key')[:5]
            )
        else:
            questions = [question]
        for position, quiz_question in enumerate(questions, start=1):
            QuizMatchQuestion.objects.create(
                match=match, question=quiz_question, position=position
            )
        return match

    def wrong_option(self, question):
        return next(
            option for option in 'ABCD' if option != question.correct_option
        )

    def test_default_questions_cover_categories_and_difficulties(self):
        ensure_default_questions(self.family)

        questions = QuizQuestion.objects.filter(family=self.family)
        self.assertEqual(questions.count(), 12)
        self.assertEqual(
            set(questions.values_list('category', flat=True)),
            {'math', 'physics', 'biology', 'general'},
        )
        self.assertEqual(
            set(questions.values_list('difficulty', flat=True)),
            {'easy', 'medium', 'hard'},
        )

    def test_match_creation_uses_family_opponent_and_five_questions(self):
        self.client.force_login(self.member)

        response = self.client.post(
            reverse('quiz:new_match'),
            {'opponent': self.owner.id, 'category': '', 'difficulty': ''},
        )

        match = QuizMatch.objects.get()
        self.assertRedirects(
            response, reverse('quiz:match', args=[match.id])
        )
        self.assertEqual(match.family, self.family)
        self.assertEqual(
            {match.player1_id, match.player2_id},
            {self.owner.id, self.member.id},
        )
        self.assertEqual(match.questions.count(), 5)

    def test_opponent_choices_and_question_filters(self):
        self.client.force_login(self.member)
        response = self.client.get(reverse('quiz:new_match'))
        opponents = response.context['form'].fields['opponent'].queryset
        self.assertEqual(set(opponents), {self.owner, self.other_member})

        response = self.client.post(
            reverse('quiz:new_match'),
            {
                'opponent': self.owner.id,
                'category': 'math',
                'difficulty': 'easy',
            },
        )

        match = QuizMatch.objects.get()
        self.assertEqual(match.questions.count(), 1)
        question = match.questions.get().question
        self.assertEqual(question.category, 'math')
        self.assertEqual(question.difficulty, 'easy')

    def test_other_family_opponent_is_rejected(self):
        self.client.force_login(self.member)

        response = self.client.post(
            reverse('quiz:new_match'),
            {'opponent': self.outsider.id, 'category': '', 'difficulty': ''},
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn('opponent', response.context['form'].errors)
        self.assertFalse(QuizMatch.objects.exists())

    def test_correct_answer_updates_score_and_round_progresses(self):
        match = self.create_match()
        first_question = match.questions.first()
        self.client.force_login(self.owner)

        response = self.client.post(
            reverse('quiz:answer', args=[match.id, first_question.id]),
            {'selected_option': first_question.question.correct_option},
        )
        self.assertRedirects(
            response, reverse('quiz:match', args=[match.id])
        )
        answer = QuizAnswer.objects.get(
            match=match, match_question=first_question, player=self.owner
        )
        self.assertTrue(answer.is_correct)
        match.refresh_from_db()
        self.assertEqual(match.score_for(self.owner), 1)

        self.client.force_login(self.member)
        self.client.post(
            reverse('quiz:answer', args=[match.id, first_question.id]),
            {'selected_option': self.wrong_option(first_question.question)},
        )
        response = self.client.get(reverse('quiz:match', args=[match.id]))
        self.assertEqual(response.context['current_round'], 2)
        self.assertEqual(
            response.context['current_question'].position, 2
        )

    def test_match_finishes_and_declares_winner(self):
        ensure_default_questions(self.family)
        question = QuizQuestion.objects.get(
            family=self.family, key='math-easy-1'
        )
        match = self.create_match(question=question)
        match_question = match.questions.get()

        self.client.force_login(self.owner)
        self.client.post(
            reverse('quiz:answer', args=[match.id, match_question.id]),
            {'selected_option': question.correct_option},
        )
        self.client.force_login(self.member)
        self.client.post(
            reverse('quiz:answer', args=[match.id, match_question.id]),
            {'selected_option': self.wrong_option(question)},
        )

        match.refresh_from_db()
        self.assertEqual(match.status, QuizMatch.Status.FINISHED)
        self.assertEqual(match.winner, self.owner)
        self.assertEqual(match.player1_score + match.player2_score, 1)
        self.client.force_login(self.owner)
        response = self.client.get(reverse('quiz:match', args=[match.id]))
        self.assertContains(response, 'Du hast gewonnen!')
        self.assertContains(response, 'Auswertung')

    def test_duplicate_answer_is_rejected(self):
        ensure_default_questions(self.family)
        question = QuizQuestion.objects.get(
            family=self.family, key='math-easy-1'
        )
        match = self.create_match(question=question)
        match_question = match.questions.get()
        self.client.force_login(self.owner)
        url = reverse('quiz:answer', args=[match.id, match_question.id])

        self.client.post(url, {'selected_option': question.correct_option})
        self.client.post(url, {'selected_option': question.correct_option})

        self.assertEqual(QuizAnswer.objects.count(), 1)

    def test_non_participant_cannot_open_match_or_answer(self):
        match = self.create_match()
        match_question = match.questions.first()
        self.client.force_login(self.other_member)

        response = self.client.get(reverse('quiz:match', args=[match.id]))
        self.assertEqual(response.status_code, 404)
        response = self.client.post(
            reverse('quiz:answer', args=[match.id, match_question.id]),
            {'selected_option': 'A'},
        )
        self.assertEqual(response.status_code, 404)

    def test_custom_question_can_be_created_with_topic_and_difficulty(self):
        self.client.force_login(self.member)

        response = self.client.post(
            reverse('quiz:new_question'),
            {
                'text': 'Wie heißt die Kraft zwischen zwei Ladungen?',
                'category': 'physics',
                'difficulty': 'hard',
                'option_a': 'Gravitation',
                'option_b': 'Elektrostatische Kraft',
                'option_c': 'Reibung',
                'option_d': 'Auftrieb',
                'correct_option': 'B',
                'active': 'on',
            },
        )

        self.assertRedirects(response, reverse('quiz:questions'))
        question = QuizQuestion.objects.get(
            text='Wie heißt die Kraft zwischen zwei Ladungen?'
        )
        self.assertEqual(question.family, self.family)
        self.assertEqual(question.created_by, self.member)
        self.assertEqual(question.category, 'physics')
        self.assertEqual(question.difficulty, 'hard')

    def test_dashboard_only_contains_own_quiz_matches(self):
        own_match = self.create_match()
        other_match = QuizMatch.objects.create(
            family=self.family,
            player1=self.owner,
            player2=self.other_member,
        )
        self.client.force_login(self.member)

        response = self.client.get(reverse('families:dashboard'))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            [match.id for match in response.context['recent_quiz_matches']],
            [own_match.id],
        )
        self.assertNotEqual(other_match.id, own_match.id)
