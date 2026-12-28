from django import forms

from .models import MAX_FILE_SIZE, Document


class DocumentForm(forms.ModelForm):
    class Meta:
        model = Document
        fields = ['title', 'description', 'file']
        labels = {
            'title': 'Titel:',
            'description': 'Beschreibung:',
            'file': 'Datei oder Foto:',
        }
        widgets = {
            'description': forms.Textarea(attrs={'rows': 3}),
        }

    def clean_file(self):
        uploaded_file = self.cleaned_data['file']
        if uploaded_file.size > MAX_FILE_SIZE:
            raise forms.ValidationError('Die Datei darf höchstens 20 MB groß sein.')
        return uploaded_file
