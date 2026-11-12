from functools import wraps
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.exceptions import PermissionDenied

from candidat.models import Candidat
from cv.models import CV
from diplome.models import Diplome
from experience.models import Experience
from candidature.models import Candidature
from inscription.models import Inscription
from certification.models import Certification
from notification.models import Notification

from .forms import CVUploadForm, DiplomeForm, ExperienceForm


def candidat_required(view_func):
    """Décorateur restreignant l'accès aux utilisateurs de rôle Candidat."""
    @wraps(view_func)
    @login_required
    def _wrapped_view(request, *args, **kwargs):
        if not getattr(request.user, 'is_candidat', False) or not hasattr(request.user, 'candidat'):
            messages.error(request, "Accès réservé aux candidats.")
            return redirect('dashboard')
        return view_func(request, *args, **kwargs)
    return _wrapped_view


# ==========================================
# 1. GESTION DU CV (PDF)
# ==========================================

@candidat_required
def cv_manage_view(request):
    """Permet au candidat de consulter, ajouter, remplacer ou supprimer son CV au format PDF."""
    candidat = request.user.candidat
    cv_instance = getattr(candidat, 'cv', None)

    if request.method == 'POST':
        action = request.POST.get('action')

        if action == 'delete' and cv_instance:
            cv_instance.fichier.delete(save=False)
            cv_instance.delete()
            messages.success(request, "Votre CV a été supprimé avec succès.")
            return redirect('candidat:cv_manage')

        form = CVUploadForm(request.POST, request.FILES, instance=cv_instance)
        if form.is_valid():
            cv = form.save(commit=False)
            cv.candidat = candidat
            cv.save()
            messages.success(request, "Votre CV a été enregistré avec succès au format PDF.")
            return redirect('candidat:cv_manage')
        else:
            messages.error(request, "Erreur lors de l'enregistrement de votre CV. Vérifiez le format (PDF obligatoire, max 10 Mo).")
    else:
        form = CVUploadForm(instance=cv_instance)

    return render(request, 'candidat/cv_manage.html', {
        'candidat': candidat,
        'cv': cv_instance,
        'form': form,
    })


# ==========================================
# 2. GESTION DES DIPLÔMES
# ==========================================

@candidat_required
def diplome_create_view(request):
    """Ajouter un diplôme au profil candidat."""
    candidat = request.user.candidat
    if request.method == 'POST':
        form = DiplomeForm(request.POST)
        if form.is_valid():
            diplome = form.save(commit=False)
            diplome.candidat = candidat
            diplome.save()
            messages.success(request, "Diplôme ajouté avec succès.")
            return redirect('profile')
    else:
        form = DiplomeForm()
    return render(request, 'candidat/diplome_form.html', {'form': form, 'title': 'Ajouter un Diplôme'})


@candidat_required
def diplome_delete_view(request, pk):
    """Supprimer un diplôme."""
    candidat = request.user.candidat
    diplome = get_object_or_404(Diplome, pk=pk, candidat=candidat)
    if request.method == 'POST':
        diplome.delete()
        messages.success(request, "Diplôme supprimé avec succès.")
    return redirect('profile')


# ==========================================
# 3. GESTION DES EXPÉRIENCES
# ==========================================

@candidat_required
def experience_create_view(request):
    """Ajouter une expérience professionnelle au profil candidat."""
    candidat = request.user.candidat
    if request.method == 'POST':
        form = ExperienceForm(request.POST)
        if form.is_valid():
            experience = form.save(commit=False)
            experience.candidat = candidat
            experience.save()
            messages.success(request, "Expérience professionnelle ajoutée avec succès.")
            return redirect('profile')
    else:
        form = ExperienceForm()
    return render(request, 'candidat/experience_form.html', {'form': form, 'title': 'Ajouter une Expérience'})


@candidat_required
def experience_delete_view(request, pk):
    """Supprimer une expérience."""
    candidat = request.user.candidat
    experience = get_object_or_404(Experience, pk=pk, candidat=candidat)
    if request.method == 'POST':
        experience.delete()
        messages.success(request, "Expérience supprimée avec succès.")
    return redirect('profile')


# ==========================================
# 4. SUIVI DES CANDIDATURES
# ==========================================

@candidat_required
def mes_candidatures_view(request):
    """Permet au candidat de suivre en temps réel l'état de l'ensemble de ses candidatures."""
    candidat = request.user.candidat
    candidatures = Candidature.objects.filter(
        candidat=candidat
    ).select_related('offre__entreprise').order_by('-dateCandidature')

    statut_filter = request.GET.get('statut', '')
    if statut_filter:
        candidatures = candidatures.filter(statut=statut_filter)

    return render(request, 'candidat/mes_candidatures.html', {
        'candidatures': candidatures,
        'statut_filter': statut_filter,
    })


@candidat_required
def candidature_annuler_view(request, pk):
    """Permet au candidat de retirer une candidature en attente."""
    candidat = request.user.candidat
    candidature = get_object_or_404(Candidature, pk=pk, candidat=candidat)

    if candidature.statut != 'EN ATTENTE':
        messages.error(request, "Vous ne pouvez pas annuler une candidature déjà traitée.")
        return redirect('candidat:mes_candidatures')

    if request.method == 'POST':
        offre_titre = candidature.offre.titre
        candidature.delete()
        messages.success(request, f"Votre candidature pour l'offre « {offre_titre} » a été retirée.")

    return redirect('candidat:mes_candidatures')


# ==========================================
# 5. SUIVI DES FORMATIONS & CERTIFICATIONS
# ==========================================

@candidat_required
def mes_formations_view(request):
    """Affiche la liste des formations auxquelles le candidat s'est inscrit."""
    candidat = request.user.candidat
    inscriptions = Inscription.objects.filter(
        candidat=candidat
    ).select_related('formation__formateur').order_by('-dateInscription')

    return render(request, 'candidat/mes_formations.html', {
        'inscriptions': inscriptions,
    })


@candidat_required
def mes_certifications_view(request):
    """Permet au candidat de consulter et télécharger ses certifications officielles."""
    candidat = request.user.candidat
    certifications = Certification.objects.filter(
        inscription__candidat=candidat
    ).select_related('inscription__formation__formateur').order_by('-dateObtention')

    return render(request, 'candidat/mes_certifications.html', {
        'certifications': certifications,
    })
