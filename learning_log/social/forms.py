from django import forms

from .models import Comment, Post


class PostForm(forms.ModelForm):
    class Meta:
        model = Post
        fields = ['body', 'visibility']
        labels = {'body': 'Beitrag:', 'visibility': 'Sichtbarkeit:'}
        widgets = {
            'body': forms.Textarea(
                attrs={
                    'rows': 4,
                    'placeholder': 'Was möchtest du mit der Familie teilen?',
                }
            )
        }


class CommentForm(forms.ModelForm):
    class Meta:
        model = Comment
        fields = ['body']
        labels = {'body': 'Kommentar:'}
        widgets = {'body': forms.Textarea(attrs={'rows': 2})}
