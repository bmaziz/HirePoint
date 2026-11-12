from django import forms
from django.core.exceptions import ValidationError
from cv.models import CV
from diplome.models import Diplome
from experience.models import Experience


class CVUploadForm(forms.ModelForm):
    class Meta:
        model = CV
        fields = ['fichier']
        widgets = {
            'fichier': forms.FileInput(attrs={
                'class': 'form-control',
                'accept': '.pdf',
            })
        }

    def clean_fichier(self):
        fichier = self.cleaned_data.get('fichier')
        if fichier:
            if not fichier.name.lower().endswith('.pdf'):
                raise ValidationError("Le fichier doit obligatoirement être au format PDF.")
            # Limite 10 Mo
            if fichier.size > 10 * 1024 * 1024:
                raise ValidationError("Le fichier ne doit pas dépasser 10 Mo.")
        return fichier


class DiplomeForm(forms.ModelForm):
    class Meta:
        model = Diplome
        fields = ['titre', 'etablissement', 'dateObtention']
        widgets = {
            'titre': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ex: Master en Informatique'}),
            'etablissement': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ex: Université Paris-Saclay'}),
            'dateObtention': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
        }


class ExperienceForm(forms.ModelForm):
    class Meta:
        model = Experience
        fields = ['poste', 'entreprise', 'description', 'dateDebut', 'dateFin']
        widgets = {
            'poste': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ex: Développeur Full-Stack Python'}),
            'entreprise': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ex: Capgemini'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Missions, technologies utilisées, réalisations...'}),
            'dateDebut': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'dateFin': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
        }

