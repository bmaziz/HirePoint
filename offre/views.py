from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q
from django.utils import timezone

from .models import Offre
from candidature.models import Candidature
from notification.models import Notification
from competence.models import Competence
from candidature.forms import PostulerForm


def offre_list_view(request):
    """Catalogue public et filtrable des offres d'emploi disponibles."""
    offres = Offre.objects.select_related('entreprise').prefetch_related('competences').filter(
        statut='ACTIVE'
    ).order_by('-datePublication')

    # Filtre par recherche textuelle (titre, description, entreprise)
    q = request.GET.get('q', '').strip()
    if q:
        offres = offres.filter(
            Q(titre__icontains=q) |
            Q(description__icontains=q) |
            Q(entreprise__nomEntreprise__icontains=q) |
            Q(localisation__icontains=q)
        )

    # Filtre par localisation
    localisation = request.GET.get('localisation', '').strip()
    if localisation:
        offres = offres.filter(localisation__icontains=localisation)

    # Filtre par type de contrat
    type_contrat = request.GET.get('type_contrat', '').strip()
    if type_contrat:
        offres = offres.filter(typeContrat__iexact=type_contrat)

    # Filtre par niveau d'expérience
    niveau = request.GET.get('niveau', '').strip()
    if niveau:
        offres = offres.filter(niveauExperience__icontains=niveau)

    # Filtre par compétence
    competence_id = request.GET.get('competence', '').strip()
    if competence_id.isdigit():
        offres = offres.filter(competences__id=int(competence_id))

    all_competences = Competence.objects.all().order_by('nom')

    context = {
        'offres': offres,
        'q': q,
        'localisation': localisation,
        'type_contrat': type_contrat,
        'niveau': niveau,
        'competence_id': competence_id,
        'all_competences': all_competences,
        'total_count': offres.count(),
    }
    return render(request, 'offre/offre_list.html', context)


def offre_detail_view(request, pk):
    """Consulter la fiche détaillée d'une offre d'emploi."""
    offre = get_object_or_404(Offre.objects.select_related('entreprise').prefetch_related('competences'), pk=pk)

    candidature_existante = None
    peut_postuler = False

    if request.user.is_authenticated and getattr(request.user, 'is_candidat', False) and hasattr(request.user, 'candidat'):
        candidature_existante = Candidature.objects.filter(candidat=request.user.candidat, offre=offre).first()
        peut_postuler = (candidature_existante is None) and (offre.statut == 'ACTIVE')

    return render(request, 'offre/offre_detail.html', {
        'offre': offre,
        'candidature_existante': candidature_existante,
        'peut_postuler': peut_postuler,
    })


@login_required
def offre_postuler_view(request, pk):
    """Permet à un candidat connecté de postuler à une offre en joignant son CV."""
    if not getattr(request.user, 'is_candidat', False) or not hasattr(request.user, 'candidat'):
        messages.error(request, "Seuls les candidats peuvent postuler à des offres d'emploi.")
        return redirect('offre:detail', pk=pk)

    candidat = request.user.candidat
    offre = get_object_or_404(Offre, pk=pk)

    # Vérifier si l'offre est active
    if offre.statut != 'ACTIVE':
        messages.error(request, "Cette offre d'emploi n'est plus active.")
        return redirect('offre:detail', pk=pk)

    # Vérifier si déjà postulé
    if Candidature.objects.filter(candidat=candidat, offre=offre).exists():
        messages.info(request, "Vous avez déjà envoyé votre candidature pour cette offre.")
        return redirect('offre:detail', pk=pk)

    cv_existant = getattr(candidat, 'cv', None)

    if request.method == 'POST':
        form = PostulerForm(request.POST, request.FILES)
        if form.is_valid():
            nouveau_cv = form.cleaned_data.get('nouveau_cv')

            if not nouveau_cv and (not cv_existant or not cv_existant.fichier):
                messages.error(request, "Vous devez joindre un CV au format PDF pour postuler.")
                return render(request, 'offre/postuler_form.html', {
                    'offre': offre,
                    'form': form,
                    'cv_existant': cv_existant,
                })

            candidature = form.save(commit=False)
            candidature.candidat = candidat
            candidature.offre = offre

            if nouveau_cv:
                candidature.cv_fichier = nouveau_cv
            elif cv_existant and cv_existant.fichier:
                candidature.cv_fichier = cv_existant.fichier

            candidature.save()

            # Notification automatique à l'entreprise
            Notification.objects.create(
                user=offre.entreprise,
                type='CANDIDATURE',
                message=(
                    f"Nouvelle candidature reçue de {candidat.prenom} {candidat.nom} "
                    f"pour votre offre « {offre.titre} »."
                )
            )

            # Notification de confirmation au candidat
            Notification.objects.create(
                user=candidat,
                type='CANDIDATURE',
                message=(
                    f"Votre candidature pour l'offre « {offre.titre} » chez {offre.entreprise.nomEntreprise} "
                    f"a bien été transmise."
                )
            )

            messages.success(request, f"Votre candidature pour « {offre.titre} » a été transmise avec succès !")
            return redirect('candidat:mes_candidatures')
    else:
        form = PostulerForm()

    return render(request, 'offre/postuler_form.html', {
        'offre': offre,
        'form': form,
        'cv_existant': cv_existant,
    })
