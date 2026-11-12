from functools import wraps
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.db.models import Count, Q
from django.utils import timezone

from entreprise.models import Entreprise
from offre.models import Offre
from candidature.models import Candidature, StatutCandidature
from notification.models import Notification
from offre.forms import OffreForm


def entreprise_required(view_func):
    """Décorateur restreignant l'accès aux utilisateurs de rôle Entreprise."""
    @wraps(view_func)
    @login_required
    def _wrapped_view(request, *args, **kwargs):
        if not getattr(request.user, 'is_entreprise', False) or not hasattr(request.user, 'entreprise'):
            messages.error(request, "Accès réservé aux entreprises.")
            return redirect('dashboard')
        return view_func(request, *args, **kwargs)
    return _wrapped_view


# ==========================================
# 1. GESTION DES OFFRES D'EMPLOI (CRUD)
# ==========================================

@entreprise_required
def mes_offres_view(request):
    """Liste de toutes les offres publiées par l'entreprise avec le nombre de candidatures."""
    entreprise = request.user.entreprise
    offres = Offre.objects.filter(entreprise=entreprise).annotate(
        candidats_count=Count('candidatures')
    ).order_by('-datePublication')

    q = request.GET.get('q', '').strip()
    if q:
        offres = offres.filter(
            Q(titre__icontains=q) |
            Q(description__icontains=q) |
            Q(localisation__icontains=q)
        )

    statut_filter = request.GET.get('statut', '')
    if statut_filter:
        offres = offres.filter(statut=statut_filter)

    return render(request, 'entreprise/mes_offres.html', {
        'offres': offres,
        'q': q,
        'statut_filter': statut_filter,
    })


@entreprise_required
def offre_create_view(request):
    """Créer une nouvelle offre d'emploi."""
    entreprise = request.user.entreprise

    if request.method == 'POST':
        form = OffreForm(request.POST)
        if form.is_valid():
            offre = form.save(commit=False)
            offre.entreprise = entreprise
            offre.save()
            form.save_m2m()  # Pour les compétences
            messages.success(request, f"L'offre d'emploi « {offre.titre} » a été publiée avec succès !")
            return redirect('entreprise:mes_offres')
        else:
            messages.error(request, "Veuillez vérifier les informations renseignées.")
    else:
        # Date d'expiration par défaut dans 30 jours
        initial_expiration = timezone.now().date() + timezone.timedelta(days=30)
        form = OffreForm(initial={'dateExpiration': initial_expiration, 'statut': 'ACTIVE'})

    return render(request, 'entreprise/offre_form.html', {
        'form': form,
        'title': "Créer une offre d'emploi",
        'button_text': "Publier l'offre",
    })


@entreprise_required
def offre_update_view(request, pk):
    """Modifier une offre d'emploi existante."""
    entreprise = request.user.entreprise
    offre = get_object_or_404(Offre, pk=pk, entreprise=entreprise)

    if request.method == 'POST':
        form = OffreForm(request.POST, instance=offre)
        if form.is_valid():
            form.save()
            messages.success(request, f"L'offre « {offre.titre} » a été mise à jour.")
            return redirect('entreprise:mes_offres')
        else:
            messages.error(request, "Veuillez corriger les erreurs dans le formulaire.")
    else:
        form = OffreForm(instance=offre)

    return render(request, 'entreprise/offre_form.html', {
        'form': form,
        'offre': offre,
        'title': f"Modifier : {offre.titre}",
        'button_text': "Enregistrer les modifications",
    })


@entreprise_required
def offre_delete_view(request, pk):
    """Supprimer une offre d'emploi."""
    entreprise = request.user.entreprise
    offre = get_object_or_404(Offre, pk=pk, entreprise=entreprise)

    if request.method == 'POST':
        titre = offre.titre
        offre.delete()
        messages.success(request, f"L'offre d'emploi « {titre} » a été supprimée.")
        return redirect('entreprise:mes_offres')

    return render(request, 'entreprise/offre_confirm_delete.html', {'offre': offre})


# ==========================================
# 2. GESTION DES CANDIDATURES REÇUES
# ==========================================

@entreprise_required
def candidatures_recues_view(request):
    """Liste de l'ensemble des candidats ayant postulé aux offres de l'entreprise."""
    entreprise = request.user.entreprise

    candidatures = Candidature.objects.filter(
        offre__entreprise=entreprise
    ).select_related('candidat', 'offre').order_by('-dateCandidature')

    # Filtre par offre
    offre_id = request.GET.get('offre', '')
    if offre_id.isdigit():
        candidatures = candidatures.filter(offre__id=int(offre_id))

    # Filtre par statut
    statut = request.GET.get('statut', '')
    if statut:
        candidatures = candidatures.filter(statut=statut)

    # Offres de l'entreprise pour le filtre
    mes_offres = Offre.objects.filter(entreprise=entreprise).order_by('titre')

    return render(request, 'entreprise/candidatures_recues.html', {
        'candidatures': candidatures,
        'mes_offres': mes_offres,
        'selected_offre_id': offre_id,
        'selected_statut': statut,
        'total_count': candidatures.count(),
    })


@entreprise_required
def candidature_detail_view(request, pk):
    """Consulter le profil complet d'un candidat ayant postulé, son CV et prendre une décision."""
    entreprise = request.user.entreprise
    candidature = get_object_or_404(
        Candidature.objects.select_related('candidat', 'offre__entreprise'),
        pk=pk,
        offre__entreprise=entreprise
    )

    candidat = candidature.candidat
    cv_doc = candidature.cv_document

    return render(request, 'entreprise/candidature_detail.html', {
        'candidature': candidature,
        'candidat': candidat,
        'cv_doc': cv_doc,
    })


@entreprise_required
def candidature_decision_view(request, pk):
    """Accepter ou refuser une candidature avec notification automatique envoyée au candidat."""
    entreprise = request.user.entreprise
    candidature = get_object_or_404(
        Candidature.objects.select_related('candidat', 'offre__entreprise'),
        pk=pk,
        offre__entreprise=entreprise
    )

    if request.method == 'POST':
        decision = request.POST.get('decision')

        if decision == 'ACCEPTER':
            candidature.statut = StatutCandidature.ACCEPTEE
            candidature.save()

            # Envoi automatique de notification au candidat
            Notification.objects.create(
                user=candidature.candidat,
                type='CANDIDATURE',
                message=(
                    f"Félicitations ! Votre candidature pour le poste « {candidature.offre.titre} » "
                    f"a été acceptée par l'entreprise {entreprise.nomEntreprise}."
                )
            )

            messages.success(
                request,
                f"La candidature de {candidature.candidat.prenom} {candidature.candidat.nom} a été acceptée. Une notification lui a été transmise."
            )

        elif decision == 'REFUSER':
            candidature.statut = StatutCandidature.REFUSEE
            candidature.save()

            # Envoi automatique de notification au candidat
            Notification.objects.create(
                user=candidature.candidat,
                type='CANDIDATURE',
                message=(
                    f"Votre candidature pour l'offre « {candidature.offre.titre} » n'a pas été retenue "
                    f"par l'entreprise {entreprise.nomEntreprise}."
                )
            )

            messages.info(
                request,
                f"La candidature de {candidature.candidat.prenom} {candidature.candidat.nom} a été refusée. Le candidat a été notifié."
            )

    return redirect('entreprise:candidatures_recues')
