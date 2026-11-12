from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q

from .models import Formation
from inscription.models import Inscription
from notification.models import Notification


def formation_list_view(request):
    """Catalogue public des formations disponibles avec recherche et filtres."""
    formations = Formation.objects.select_related('formateur').order_by('-dateDebut')

    # Recherche par mot-clé
    q = request.GET.get('q', '').strip()
    if q:
        formations = formations.filter(
            Q(titre__icontains=q) |
            Q(description__icontains=q) |
            Q(domaine__icontains=q) |
            Q(objectifs__icontains=q) |
            Q(formateur__nom__icontains=q) |
            Q(formateur__prenom__icontains=q)
        )

    # Filtre par domaine
    domaine = request.GET.get('domaine', '').strip()
    if domaine:
        formations = formations.filter(domaine__icontains=domaine)

    # Filtre par niveau
    niveau = request.GET.get('niveau', '').strip()
    if niveau:
        formations = formations.filter(niveau__icontains=niveau)

    # Filtre par lieu / mode
    lieu = request.GET.get('lieu', '').strip()
    if lieu:
        formations = formations.filter(lieu__icontains=lieu)

    domaines_disponibles = Formation.objects.values_list('domaine', flat=True).distinct().order_by('domaine')

    return render(request, 'formation/formation_list.html', {
        'formations': formations,
        'q': q,
        'selected_domaine': domaine,
        'selected_niveau': niveau,
        'selected_lieu': lieu,
        'domaines_disponibles': domaines_disponibles,
        'total_count': formations.count(),
    })


def formation_detail_view(request, pk):
    """Détail d'une formation, objectifs pédagogiques, formateur et statut d'inscription."""
    formation = get_object_or_404(Formation.objects.select_related('formateur'), pk=pk)

    inscription_existante = None
    peut_sinscrire = False

    if request.user.is_authenticated and getattr(request.user, 'is_candidat', False) and hasattr(request.user, 'candidat'):
        inscription_existante = Inscription.objects.filter(
            candidat=request.user.candidat,
            formation=formation
        ).first()
        peut_sinscrire = (inscription_existante is None) and (not formation.est_complete)

    return render(request, 'formation/formation_detail.html', {
        'formation': formation,
        'inscription_existante': inscription_existante,
        'peut_sinscrire': peut_sinscrire,
    })


@login_required
def formation_inscrire_view(request, pk):
    """Permet au candidat connecté de s'inscrire à une formation."""
    if not getattr(request.user, 'is_candidat', False) or not hasattr(request.user, 'candidat'):
        messages.error(request, "Seuls les candidats peuvent s'inscrire aux formations.")
        return redirect('formation:detail', pk=pk)

    candidat = request.user.candidat
    formation = get_object_or_404(Formation, pk=pk)

    # Vérification des doublons
    if Inscription.objects.filter(candidat=candidat, formation=formation).exists():
        messages.info(request, "Vous êtes déjà inscrit à cette formation.")
        return redirect('formation:detail', pk=pk)

    # Vérification de capacité
    if formation.est_complete:
        messages.error(request, "Cette formation est déjà complète.")
        return redirect('formation:detail', pk=pk)

    if request.method == 'POST':
        # Création de l'inscription
        inscription = Inscription.objects.create(
            candidat=candidat,
            formation=formation,
            statut='EN ATTENTE'
        )

        # Notification automatique au Formateur
        Notification.objects.create(
            user=formation.formateur,
            type='FORMATION',
            message=(
                f"Nouvelle inscription de {candidat.prenom} {candidat.nom} "
                f"à votre formation « {formation.titre} »."
            )
        )

        # Notification automatique au Candidat
        Notification.objects.create(
            user=candidat,
            type='FORMATION',
            message=(
                f"Votre inscription à la formation « {formation.titre} » animée par "
                f"{formation.formateur.prenom} {formation.formateur.nom} a bien été enregistrée (en attente de confirmation)."
            )
        )

        messages.success(request, f"Votre inscription à la formation « {formation.titre} » a été prise en compte avec succès !")
        return redirect('candidat:mes_formations')

    return render(request, 'formation/inscrire_confirm.html', {'formation': formation})
