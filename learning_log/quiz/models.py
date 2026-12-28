import uuid

from django.conf import settings
from django.db import models
from django.db.models import Q

from families.models import Family

QUIZ_ROUNDS = 5
OPTION_CHOICES = [('A', 'A'), ('B', 'B'), ('C', 'C'), ('D', 'D')]
DEFAULT_QUESTIONS = (
    {
        'key': 'math-easy-1',
        'category': 'math',
        'difficulty': 'easy',
        'text': 'Was ist 2 + 2?',
        'option_a': '3',
        'option_b': '4',
        'option_c': '5',
        'option_d': '6',
        'correct_option': 'B',
    },
    {
        'key': 'math-medium-1',
        'category': 'math',
        'difficulty': 'medium',
        'text': 'Was ist 7 × 8?',
        'option_a': '54',
        'option_b': '56',
        'option_c': '64',
        'option_d': '48',
        'correct_option': 'B',
    },
    {
        'key': 'math-hard-1',
        'category': 'math',
        'difficulty': 'hard',
        'text': 'Wie viel ist 15 % von 200?',
        'option_a': '15',
        'option_b': '20',
        'option_c': '30',
        'option_d': '35',
        'correct_option': 'C',
    },
    {
        'key': 'physics-easy-1',
        'category': 'physics',
        'difficulty': 'easy',
        'text': 'Welches Teilchen hat eine negative Ladung?',
        'option_a': 'Proton',
        'option_b': 'Neutron',
        'option_c': 'Elektron',
        'option_d': 'Photon',
        'correct_option': 'C',
    },
    {
        'key': 'physics-medium-1',
        'category': 'physics',
        'difficulty': 'medium',
        'text': 'Wie heißt die Einheit der Kraft?',
        'option_a': 'Newton',
        'option_b': 'Joule',
        'option_c': 'Watt',
        'option_d': 'Pascal',
        'correct_option': 'A',
    },
    {
        'key': 'physics-hard-1',
        'category': 'physics',
        'difficulty': 'hard',
        'text': 'Was beschreibt die Relativitätstheorie vor allem?',
        'option_a': 'Nur Gravitation',
        'option_b': 'Raum, Zeit und Bewegung',
        'option_c': 'Nur Chemie',
        'option_d': 'Nur Genetik',
        'correct_option': 'B',
    },
    {
        'key': 'biology-easy-1',
        'category': 'biology',
        'difficulty': 'easy',
        'text': 'Welches Organ pumpt Blut durch den Körper?',
        'option_a': 'Leber',
        'option_b': 'Herz',
        'option_c': 'Lunge',
        'option_d': 'Niere',
        'correct_option': 'B',
    },
    {
        'key': 'biology-medium-1',
        'category': 'biology',
        'difficulty': 'medium',
        'text': 'Wie heißt der Prozess, bei dem Pflanzen Licht in Energie umwandeln?',
        'option_a': 'Photosynthese',
        'option_b': 'Respiration',
        'option_c': 'Mutation',
        'option_d': 'Osmose',
        'correct_option': 'A',
    },
    {
        'key': 'biology-hard-1',
        'category': 'biology',
        'difficulty': 'hard',
        'text': 'Welcher Molekülträger speichert genetische Information bei den meisten Lebewesen?',
        'option_a': 'RNA',
        'option_b': 'DNA',
        'option_c': 'Protein',
        'option_d': 'Lipid',
        'correct_option': 'B',
    },
    {
        'key': 'general-easy-1',
        'category': 'general',
        'difficulty': 'easy',
        'text': 'Wie viele Tage hat eine Woche?',
        'option_a': '5',
        'option_b': '6',
        'option_c': '7',
        'option_d': '8',
        'correct_option': 'C',
    },
    {
        'key': 'general-medium-1',
        'category': 'general',
        'difficulty': 'medium',
        'text': 'Welcher Planet ist der größte im Sonnensystem?',
        'option_a': 'Mars',
        'option_b': 'Jupiter',
        'option_c': 'Saturn',
        'option_d': 'Neptun',
        'correct_option': 'B',
    },
    {
        'key': 'general-hard-1',
        'category': 'general',
        'difficulty': 'hard',
        'text': 'Was ist die Hauptstadt von Australien?',
        'option_a': 'Sydney',
        'option_b': 'Melbourne',
        'option_c': 'Canberra',
        'option_d': 'Perth',
        'correct_option': 'C',
    },
)


def generate_quiz_key():
    return uuid.uuid4().hex


class QuizQuestion(models.Model):
    class Category(models.TextChoices):
        MATH = 'math', 'Mathe'
        PHYSICS = 'physics', 'Physik'
        BIOLOGY = 'biology', 'Biologie'
        GENERAL = 'general', 'Allgemein'

    class Difficulty(models.TextChoices):
        EASY = 'easy', 'Leicht'
        MEDIUM = 'medium', 'Mittel'
        HARD = 'hard', 'Schwer'

    family = models.ForeignKey(
        Family, on_delete=models.CASCADE, related_name='quiz_questions'
    )
    key = models.CharField(max_length=40, default=generate_quiz_key)
    text = models.CharField(max_length=500)
    option_a = models.CharField(max_length=200)
    option_b = models.CharField(max_length=200)
    option_c = models.CharField(max_length=200)
    option_d = models.CharField(max_length=200)
    correct_option = models.CharField(max_length=1, choices=OPTION_CHOICES)
    category = models.CharField(
        max_length=20, choices=Category.choices, default=Category.GENERAL
    )
    difficulty = models.CharField(
        max_length=20, choices=Difficulty.choices, default=Difficulty.MEDIUM
    )
    active = models.BooleanField(default=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='quiz_questions',
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['key']
        constraints = [
            models.UniqueConstraint(
                fields=['family', 'key'], name='unique_family_quiz_question_key'
            )
        ]

    def __str__(self):
        return self.text

    def option_text(self, option):
        return getattr(self, f'option_{option.lower()}')


class QuizMatchQuerySet(models.QuerySet):
    def for_user(self, family, user):
        return self.filter(family=family).filter(
            Q(player1=user) | Q(player2=user)
        )


class QuizMatch(models.Model):
    class Status(models.TextChoices):
        IN_PROGRESS = 'in_progress', 'Läuft'
        FINISHED = 'finished', 'Beendet'

    family = models.ForeignKey(
        Family, on_delete=models.CASCADE, related_name='quiz_matches'
    )
    player1 = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='quiz_matches_as_player1',
    )
    player2 = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='quiz_matches_as_player2',
    )
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.IN_PROGRESS
    )
    player1_score = models.PositiveIntegerField(default=0)
    player2_score = models.PositiveIntegerField(default=0)
    winner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='won_quiz_matches',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = QuizMatchQuerySet.as_manager()

    class Meta:
        ordering = ['-updated_at']

    def __str__(self):
        return f'{self.player1} gegen {self.player2}'

    def get_other_player(self, user):
        if self.player1_id == user.id:
            return self.player2
        if self.player2_id == user.id:
            return self.player1
        return None

    def score_for(self, user):
        if self.player1_id == user.id:
            return self.player1_score
        if self.player2_id == user.id:
            return self.player2_score
        return 0


class QuizMatchQuestion(models.Model):
    match = models.ForeignKey(
        QuizMatch, on_delete=models.CASCADE, related_name='questions'
    )
    question = models.ForeignKey(
        QuizQuestion, on_delete=models.CASCADE, related_name='match_questions'
    )
    position = models.PositiveIntegerField()

    class Meta:
        ordering = ['position']
        constraints = [
            models.UniqueConstraint(
                fields=['match', 'position'], name='unique_quiz_match_position'
            ),
            models.UniqueConstraint(
                fields=['match', 'question'], name='unique_quiz_match_question'
            ),
        ]

    def __str__(self):
        return f'Runde {self.position}: {self.question}'


class QuizAnswer(models.Model):
    match = models.ForeignKey(
        QuizMatch, on_delete=models.CASCADE, related_name='answers'
    )
    match_question = models.ForeignKey(
        QuizMatchQuestion, on_delete=models.CASCADE, related_name='answers'
    )
    player = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='quiz_answers',
    )
    selected_option = models.CharField(max_length=1, choices=OPTION_CHOICES)
    is_correct = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at']
        constraints = [
            models.UniqueConstraint(
                fields=['match_question', 'player'],
                name='unique_quiz_answer_per_player',
            )
        ]

    def __str__(self):
        return f'{self.player}: {self.selected_option}'


def ensure_default_questions(family):
    for question in DEFAULT_QUESTIONS:
        values = question.copy()
        key = values.pop('key')
        QuizQuestion.objects.get_or_create(
            family=family, key=key, defaults=values
        )
