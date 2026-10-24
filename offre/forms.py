
from django import forms
from .models import Offre


class OffreForm(forms.ModelForm):
    class Meta:
        model = Offre
        fields = [
            'titre',
            'description',
            'localisation',
            'typeContrat',
            'niveauExperience',
            'salaire',
            'dateExpiration',
            'competences',
        ]

        labels = {
            'titre': "Titre du poste",
            'description': "Description de l'offre",
            'localisation': "Localisation",
            'typeContrat': "Type de contrat",
            'niveauExperience': "Niveau d'expérience",
            'salaire': "Salaire proposé",
            'dateExpiration': "Date d'expiration",
            'competences': "Compétences requises",
        }

        widgets = {
            'description': forms.Textarea(attrs={'rows': 5}),
            'dateExpiration': forms.DateInput(attrs={'type': 'date'}),
            'salaire': forms.NumberInput(attrs={'min': '0', 'step': '0.01'}),
            'competences': forms.CheckboxSelectMultiple(),
        }

    def clean_salaire(self):
        salaire = self.cleaned_data.get('salaire')
        if salaire is not None and salaire < 0:
            raise forms.ValidationError(
                "Le salaire ne peut pas être négatif."
            )
        return salaire
