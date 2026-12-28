from django import forms
from django.contrib.auth.forms import UserCreationForm


class FamilyRegistrationForm(UserCreationForm):
    invite_code = forms.CharField(
        label='Familien-Code', max_length=32,
        help_text='Den Code erhältst du von einem Administrator deiner Familie.'
    )
