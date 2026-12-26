from django import forms


class CVRecommendationForm(forms.Form):
    fichier_cv = forms.FileField(
        required=False,
        label="Téléverser un CV (PDF)",
        widget=forms.FileInput(attrs={
            'class': 'form-control',
            'accept': '.pdf,application/pdf',
            'id': 'id_fichier_cv',
        })
    )
    sauvegarder_profil = forms.BooleanField(
        required=False,
        initial=False,
        label="Enregistrer ce CV comme CV principal sur mon profil",
        widget=forms.CheckboxInput(attrs={
            'class': 'form-check-input',
            'id': 'id_sauvegarder_profil',
        })
    )
