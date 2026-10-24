
from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied

from offre.models import Offre

from .forms import OffreForm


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
        raise PermissionDenied("Seules les entreprises peuvent consulter leurs offres.")

    entreprise = getattr(request.user, 'entreprise', None)

    if entreprise is None:
        messages.error(request, "Votre profil entreprise n'est pas configuré.")
        return redirect('dashboard')

    offres = Offre.objects.filter(
        entreprise=entreprise
    ).order_by('-datePublication')

    return render(request, 'offre/mes_offres.html', {
        'offres': offres,
    })


