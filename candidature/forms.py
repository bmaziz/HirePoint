from django import forms
from django.core.exceptions import ValidationError
from .models import Candidature


class PostulerForm(forms.ModelForm):
    nouveau_cv = forms.FileField(
        required=False,
        label="Joindre un nouveau CV (PDF)",
        widget=forms.FileInput(attrs={'class': 'form-control', 'accept': '.pdf'})
    )

    class Meta:
        model = Candidature
        fields = ['lettreMotivation']
        widgets = {
            'lettreMotivation': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 5,
                'placeholder': 'Expliquez vos motivations pour ce poste et pourquoi votre profil correspond...'
            })
        }

    def clean_nouveau_cv(self):
        cv = self.cleaned_data.get('nouveau_cv')
        if cv:
            if not cv.name.lower().endswith('.pdf'):
                raise ValidationError("Le fichier CV doit être au format PDF.")
            if cv.size > 10 * 1024 * 1024:
                raise ValidationError("Le fichier ne doit pas dépasser 10 Mo.")
        return cv

