from django import forms
from django.contrib.auth import get_user_model

from .models import Event, Task


class EventForm(forms.ModelForm):
    start_at = forms.DateTimeField(
        label='Beginn',
        input_formats=['%Y-%m-%dT%H:%M'],
        widget=forms.DateTimeInput(
            attrs={'type': 'datetime-local'}, format='%Y-%m-%dT%H:%M'
        ),
    )
    end_at = forms.DateTimeField(
        label='Ende',
        required=False,
        input_formats=['%Y-%m-%dT%H:%M'],
        widget=forms.DateTimeInput(
            attrs={'type': 'datetime-local'}, format='%Y-%m-%dT%H:%M'
        ),
    )

    class Meta:
        model = Event
        fields = ['title', 'description', 'start_at', 'end_at', 'location']
        labels = {
            'title': 'Titel:',
            'description': 'Beschreibung:',
            'location': 'Ort:',
        }
        widgets = {'description': forms.Textarea(attrs={'rows': 3})}

    def clean(self):
        cleaned_data = super().clean()
        start_at = cleaned_data.get('start_at')
        end_at = cleaned_data.get('end_at')
        if start_at and end_at and end_at < start_at:
            self.add_error('end_at', 'Das Ende darf nicht vor dem Beginn liegen.')
        return cleaned_data


class TaskForm(forms.ModelForm):
    due_date = forms.DateField(
        label='Fällig am',
        required=False,
        input_formats=['%Y-%m-%d'],
        widget=forms.DateInput(
            attrs={'type': 'date'}, format='%Y-%m-%d'
        ),
    )

    class Meta:
        model = Task
        fields = ['title', 'description', 'assignee', 'due_date']
        labels = {
            'title': 'Titel:',
            'description': 'Beschreibung:',
            'assignee': 'Zugewiesen an:',
        }
        widgets = {'description': forms.Textarea(attrs={'rows': 3})}

    def __init__(self, *args, family=None, **kwargs):
        super().__init__(*args, **kwargs)
        users = get_user_model().objects.none()
        if family is not None:
            users = get_user_model().objects.filter(
                family_membership__family=family
            )
        self.fields['assignee'].queryset = users
        self.fields['assignee'].empty_label = 'Niemand'
