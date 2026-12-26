"""
Vues HTML de l'interface de recommandation d'offres par IA pour les candidats.
"""

from django.contrib import messages
from django.shortcuts import redirect, render

from candidat.views import candidat_required
from cv.models import CV

from .extraction import CVExtractionError
from .forms import CVRecommendationForm
from .recommandation import RecommendationError, recommander_offres_pour_pdf


@candidat_required
def recommander_view(request):
    """
    Interface permettant au candidat de téléverser un CV PDF (ou d'analyser son CV de profil)
    et d'obtenir le classement des offres actives par similarité TF-IDF / cosinus.
    """
    candidat = request.user.candidat
    cv_profil = getattr(candidat, 'cv', None)
    form = CVRecommendationForm()

    resultat = None
    erreur_analyse = None

    if request.method == 'POST':
        mode = request.POST.get('mode', 'upload')
        form = CVRecommendationForm(request.POST, request.FILES)

        fichier_a_analyser = None
        if mode == 'profil':
            if cv_profil and cv_profil.fichier:
                fichier_a_analyser = cv_profil.fichier
            else:
                erreur_analyse = "Vous n'avez pas encore de CV enregistré sur votre profil."
        else:
            fichier_a_analyser = request.FILES.get('fichier_cv')
            if not fichier_a_analyser:
                erreur_analyse = "Veuillez sélectionner un fichier CV au format PDF."

        if fichier_a_analyser and not erreur_analyse:
            try:
                resultat = recommander_offres_pour_pdf(fichier_a_analyser)

                # Sauvegarde optionnelle sur le profil uniquement si l'analyse a réussi
                if mode == 'upload' and request.POST.get('sauvegarder_profil'):
                    fichier_a_analyser.seek(0)
                    if cv_profil:
                        if cv_profil.fichier:
                            cv_profil.fichier.delete(save=False)
                        cv_profil.fichier = fichier_a_analyser
                        cv_profil.save()
                    else:
                        CV.objects.create(candidat=candidat, fichier=fichier_a_analyser)
                        cv_profil = candidat.cv
                    messages.success(request, "Votre CV a également été mis à jour sur votre profil.")

            except (CVExtractionError, RecommendationError) as exc:
                erreur_analyse = str(exc)

    return render(request, 'recommandation/recommander.html', {
        'form': form,
        'cv_profil': cv_profil,
        'resultat': resultat,
        'erreur_analyse': erreur_analyse,
    })
