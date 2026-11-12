from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from offre.models import Offre
from .forms import OffreForm
from django.shortcuts import get_object_or_404
from django.views.decorators.http import require_POST
from django.utils import timezone


@login_required
def creer_offre_view(request):
    # Seules les entreprises peuvent créer des offres.
    if not request.user.is_entreprise:
        raise PermissionDenied(
            "Seules les entreprises peuvent créer des offres."
        )

    entreprise = getattr(request.user, 'entreprise', None)

    if entreprise is None:
        messages.error(
            request,
            "Votre profil entreprise n'est pas configuré."
        )
        return redirect('dashboard')

    if request.method == 'POST':
        form = OffreForm(request.POST)

        if form.is_valid():
            offre = form.save(commit=False)
            offre.entreprise = entreprise
            offre.save()
            form.save_m2m()

            messages.success(
                request,
                "Votre offre a été créée avec succès !"
            )
            return redirect('dashboard')
    else:
        form = OffreForm()

    return render(
        request,
        'offre/creer_offre.html',
        {'form': form}
    )



@login_required
def mes_offres_view(request):
    if not request.user.is_entreprise:
        raise PermissionDenied(
            "Seules les entreprises peuvent consulter leurs offres."
        )

    entreprise = getattr(request.user, 'entreprise', None)

    if entreprise is None:
        messages.error(
            request,
            "Votre profil entreprise n'est pas configuré."
        )
        return redirect('dashboard')

    # Actualiser le statut des offres dont la date d'expiration est passée
    Offre.objects.filter(
        dateExpiration__lt=timezone.localdate(),
        statut='ACTIVE'
    ).update(statut='EXPIREE')

    # Récupérer les offres de l'entreprise connectée
    offres = Offre.objects.filter(
        entreprise=entreprise
    ).order_by('-datePublication')

    return render(request, 'offre/mes_offres.html', {
        'offres': offres,
    })


@login_required
def modifier_offre_view(request, offre_id):
    if not request.user.is_entreprise:
        raise PermissionDenied

    entreprise = getattr(request.user, 'entreprise', None)

    if entreprise is None:
        messages.error(request, "Votre profil entreprise n'est pas configuré.")
        return redirect('dashboard')

    offre = get_object_or_404(
        Offre,
        pk=offre_id,
        entreprise=entreprise
    )

    if request.method == 'POST':
        form = OffreForm(request.POST, instance=offre)

        if form.is_valid():
            form.save()
            messages.success(request, "L'offre a été modifiée avec succès.")
            return redirect('mes_offres')
    else:
        form = OffreForm(instance=offre)

    return render(request, 'offre/creer_offre.html', {
        'form': form,
        'mode_modification': True,
    })


@login_required
@require_POST
def supprimer_offre_view(request, offre_id):
    if not request.user.is_entreprise:
        raise PermissionDenied

    entreprise = getattr(request.user, 'entreprise', None)

    if entreprise is None:
        messages.error(request, "Votre profil entreprise n'est pas configuré.")
        return redirect('dashboard')

    offre = get_object_or_404(
        Offre,
        pk=offre_id,
        entreprise=entreprise
    )

    offre.delete()
    messages.success(request, "L'offre a été supprimée avec succès.")

    return redirect('mes_offres')

