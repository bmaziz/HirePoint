from django import forms
from .models import Offre
from competence.models import Competence


class OffreForm(forms.ModelForm):
    class Meta:
        model = Offre
        fields = [
            'titre',
            'typeContrat',
            'localisation',
            'niveauExperience',
            'salaire',
            'dateExpiration',
            'statut',
            'competences',
            'description',
        ]
        widgets = {
            'titre': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ex: Lead Developer Python & Django'}),
            'typeContrat': forms.Select(
                choices=[
                    ('CDI', 'CDI'),
                    ('CDD', 'CDD'),
                    ('Stage', 'Stage'),
                    ('Alternance', 'Alternance'),
                    ('Freelance', 'Freelance'),
                ],
                attrs={'class': 'form-control'}
            ),
            'localisation': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ex: Paris, Lyon, Télétravail...'}),
            'niveauExperience': forms.Select(
                choices=[
                    ('Junior (0-2 ans)', 'Junior (0-2 ans)'),
                    ('Intermédiaire (2-5 ans)', 'Intermédiaire (2-5 ans)'),
                    ('Senior (5+ ans)', 'Senior (5+ ans)'),
                    ('Tous niveaux', 'Tous niveaux'),
                ],
                attrs={'class': 'form-control'}
            ),
            'salaire': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'Ex: 45000.00'}),
            'dateExpiration': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'statut': forms.Select(
                choices=[
                    ('ACTIVE', 'Active'),
                    ('CLOTUREE', 'Clôturée'),
                ],
                attrs={'class': 'form-control'}
            ),
            'competences': forms.SelectMultiple(attrs={'class': 'form-control', 'style': 'height: 120px;'}),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 6,
                'placeholder': 'Détaillez les missions, le profil recherché, la rémunération et avantages...'
            }),
        }

