from django import forms
from django.contrib.auth import get_user_model

from .models import ChatMessage, ChatRoom, DirectMessage


class MessageForm(forms.ModelForm):
    class Meta:
        model = ChatMessage
        fields = ['body']
        labels = {'body': ''}
        widgets = {
            'body': forms.Textarea(
                attrs={
                    'rows': 2,
                    'maxlength': 2000,
                    'placeholder': 'Nachricht an die Familie schreiben …',
                }
            )
        }


class RoomForm(forms.ModelForm):
    class Meta:
        model = ChatRoom
        fields = ['name']
        labels = {'name': 'Raumname:'}


class DirectMessageForm(forms.ModelForm):
    class Meta:
        model = DirectMessage
        fields = ['body']
        labels = {'body': ''}
        widgets = {
            'body': forms.Textarea(
                attrs={
                    'rows': 2,
                    'maxlength': 2000,
                    'placeholder': 'Private Nachricht schreiben …',
                }
            )
        }


class DirectConversationForm(forms.Form):
    recipient = forms.ModelChoiceField(
        queryset=get_user_model().objects.none(), label='An:'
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
        self.fields['recipient'].queryset = users
