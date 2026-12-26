"""
API JSON du système de recommandation d'offres par IA.

Protège les données personnelles :
- Authentification requise et rôle Candidat obligatoire.
- Aucune donnée personnelle extraite (email, téléphone, texte brut du CV) n'est renvoyée ni journalisée.
"""

from django.http import JsonResponse
from django.urls import reverse
from django.views.decorators.http import require_POST

from .extraction import (
    CVExtractionError,
    FileTooLargeError,
    InvalidFileTypeError,
    ScannedOrEmptyPDFError,
)
from .recommandation import (
    NoActiveOffersError,
    NoSkillsDetectedError,
    RecommendationError,
    recommander_offres_pour_pdf,
)


@require_POST
def api_recommander_offres(request):
    """
    Endpoint JSON POST /recommandation/api/recommander/

    Paramètres acceptés (multipart/form-data) :
    - cv : fichier PDF téléversé
    - OU utiliser_cv_profil=1 : utilise le CV déjà enregistré sur le profil du candidat connecté
    - limite (optionnel) : entier positif pour limiter le nombre de résultats
    """
    if not request.user.is_authenticated:
        return JsonResponse(
            {'status': 'error', 'code': 'unauthenticated', 'message': "Authentification requise."},
            status=401,
        )

    if not getattr(request.user, 'is_candidat', False) or not hasattr(request.user, 'candidat'):
        return JsonResponse(
            {'status': 'error', 'code': 'forbidden', 'message': "Accès réservé aux comptes Candidat."},
            status=403,
        )

    candidat = request.user.candidat
    fichier_cv = request.FILES.get('cv') or request.FILES.get('fichier_cv')
    utiliser_cv_profil = request.POST.get('utiliser_cv_profil') in ('1', 'true', 'True', 'oui')

    if not fichier_cv and utiliser_cv_profil:
        cv_obj = getattr(candidat, 'cv', None)
        if not cv_obj or not cv_obj.fichier:
            return JsonResponse(
                {
                    'status': 'error',
                    'code': 'no_profile_cv',
                    'message': "Aucun CV n'est actuellement enregistré sur votre profil.",
                },
                status=400,
            )
        fichier_cv = cv_obj.fichier

    if not fichier_cv:
        return JsonResponse(
            {
                'status': 'error',
                'code': 'missing_file',
                'message': "Veuillez fournir un fichier CV au format PDF.",
            },
            status=400,
        )

    limite = None
    limite_raw = request.POST.get('limite', '').strip()
    if limite_raw.isdigit() and int(limite_raw) > 0:
        limite = int(limite_raw)

    try:
        resultat = recommander_offres_pour_pdf(fichier_cv, limite=limite)
    except FileTooLargeError as exc:
        return JsonResponse(
            {'status': 'error', 'code': 'file_too_large', 'message': str(exc)},
            status=413,
        )
    except InvalidFileTypeError as exc:
        return JsonResponse(
            {'status': 'error', 'code': 'invalid_file_type', 'message': str(exc)},
            status=400,
        )
    except ScannedOrEmptyPDFError as exc:
        return JsonResponse(
            {'status': 'error', 'code': 'scanned_or_empty_pdf', 'message': str(exc)},
            status=422,
        )
    except NoSkillsDetectedError as exc:
        return JsonResponse(
            {'status': 'error', 'code': 'no_skills_detected', 'message': str(exc)},
            status=422,
        )
    except NoActiveOffersError as exc:
        return JsonResponse(
            {'status': 'error', 'code': 'no_active_offers', 'message': str(exc)},
            status=404,
        )
    except (CVExtractionError, RecommendationError) as exc:
        return JsonResponse(
            {'status': 'error', 'code': 'recommendation_error', 'message': str(exc)},
            status=400,
        )

    # Sérialisation sécurisée (aucune donnée personnelle du CV exposée)
    offres_serialisees = []
    for item in resultat['recommandations']:
        offre = item['offre']
        offres_serialisees.append({
            'offre_id': offre.pk,
            'titre': offre.titre,
            'entreprise': offre.entreprise.nomEntreprise,
            'localisation': offre.localisation,
            'type_contrat': offre.typeContrat,
            'niveau_experience': offre.niveauExperience,
            'salaire': float(offre.salaire) if offre.salaire is not None else None,
            'url_detail': reverse('offre:detail', kwargs={'pk': offre.pk}),
            'score_pourcentage': item['score_pourcentage'],
            'competences_correspondantes': item['competences_correspondantes'],
            'competences_manquantes': item['competences_manquantes'],
        })

    return JsonResponse({
        'status': 'ok',
        'competences_detectees': resultat['competences_cv'],
        'nombre_offres_analysees': resultat['nombre_offres_analysees'],
        'recommandations': offres_serialisees,
    })
