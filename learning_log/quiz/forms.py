from django import forms
from django.contrib.auth import get_user_model

from .models import OPTION_CHOICES, QuizQuestion


class QuizQuestionForm(forms.ModelForm):
    class Meta:
        model = QuizQuestion
        fields = [
            'text',
            'category',
            'difficulty',
            'option_a',
            'option_b',
            'option_c',
            'option_d',
            'correct_option',
            'active',
        ]
        labels = {
            'text': 'Frage:',
            'category': 'Thema:',
            'difficulty': 'Schwierigkeit:',
            'option_a': 'Antwort A:',
            'option_b': 'Antwort B:',
            'option_c': 'Antwort C:',
            'option_d': 'Antwort D:',
            'correct_option': 'Richtige Antwort:',
            'active': 'Für Duelle aktiv:',
        }
        widgets = {'text': forms.Textarea(attrs={'rows': 2})}


class QuizMatchForm(forms.Form):
    opponent = forms.ModelChoiceField(
        queryset=get_user_model().objects.none(), label='Gegner/in:'
    )
    category = forms.ChoiceField(
        required=False,
        choices=[('', 'Alle Themen')]
        + list(QuizQuestion.Category.choices),
        label='Thema:',
    )
    difficulty = forms.ChoiceField(
        required=False,
        choices=[('', 'Alle Stufen')]
        + list(QuizQuestion.Difficulty.choices),
        label='Schwierigkeit:',
    )

    def __init__(self, *args, family=None, sender=None, **kwargs):
        super().__init__(*args, **kwargs)
        users = get_user_model().objects.none()
        if family is not None:
            users = get_user_model().objects.filter(
                family_membership__family=family
            )
            if sender is not None:
                users = users.exclude(pk=sender.pk)
        self.fields['opponent'].queryset = users


class QuizAnswerForm(forms.Form):
    selected_option = forms.ChoiceField(
        choices=OPTION_CHOICES,
        widget=forms.RadioSelect,
        label='Deine Antwort:',
    )

    def __init__(self, *args, question=None, **kwargs):
        super().__init__(*args, **kwargs)
        if question is not None:
            self.fields['selected_option'].choices = [
                (option, f'{option}: {question.option_text(option)}')
                for option, label in OPTION_CHOICES
            ]
