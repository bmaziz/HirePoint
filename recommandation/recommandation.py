"""
Moteur de recommandation d'offres d'emploi par IA (TF-IDF + Similarité Cosinus).

Compare le profil extrait d'un CV (texte nettoyé + compétences canoniques) aux seules
offres d'emploi actives en combinant leur titre, leur description et leurs compétences requises.
"""

from typing import Any, Dict, List, Optional
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from competence.models import Competence
from offre.models import Offre

from .competences import (
    construire_dictionnaire_etendu,
    extraire_competences,
    nettoyer_texte,
)
from .extraction import extraire_texte_pdf


class RecommendationError(Exception):
    """Erreur métier lors du calcul de recommandations."""


class NoSkillsDetectedError(RecommendationError):
    """Aucune compétence technique ou métier reconnue dans le CV."""


class NoActiveOffersError(RecommendationError):
    """Aucune offre d'emploi active disponible pour la comparaison."""


def _obtenir_dictionnaire_complet() -> Dict[str, List[str]]:
    """Construit le dictionnaire étendu en incluant les compétences de la base de données."""
    try:
        noms_bdd = list(Competence.objects.values_list('nom', flat=True))
    except Exception:
        noms_bdd = []
    return construire_dictionnaire_etendu(competences_bdd=noms_bdd)


def _normaliser_nom_competence(nom: str, dictionnaire: Dict[str, List[str]]) -> str:
    """Retourne le nom canonique d'une compétence si un alias correspond."""
    nom_clean = (nom or '').strip()
    nom_lower = nom_clean.lower()
    for canonique, aliases in dictionnaire.items():
        if nom_lower == canonique.lower() or nom_lower in [a.lower() for a in aliases]:
            return canonique
    return nom_clean


def _preparer_document_offre(offre: Offre, dictionnaire: Dict[str, List[str]]) -> Dict[str, Any]:
    """Prépare le texte nettoyé et l'ensemble des compétences requises d'une offre active."""
    comps_m2m = [
        _normaliser_nom_competence(c.nom, dictionnaire)
        for c in offre.competences.all()
    ]
    texte_brut = f"{offre.titre} {offre.titre} {offre.description} {' '.join(comps_m2m)}"
    comps_texte = extraire_competences(f"{offre.titre} {offre.description}", dictionnaire=dictionnaire)

    toutes_comps = sorted(set(comps_m2m) | set(comps_texte), key=str.lower)

    # Enrichir le document nettoyé avec les noms canoniques pour un matching optimal des synonymes
    doc_nettoye = nettoyer_texte(f"{texte_brut} {' '.join(toutes_comps)}")

    return {
        'offre': offre,
        'doc_nettoye': doc_nettoye,
        'competences_requises': toutes_comps,
    }


def recommander_offres_pour_texte(
    texte_cv: str,
    offres_queryset=None,
    dictionnaire: Optional[Dict[str, List[str]]] = None,
    limite: Optional[int] = None,
) -> Dict[str, Any]:
    """
    Calcule les recommandations d'offres actives à partir du texte déjà extrait d'un CV.

    Retourne un dictionnaire contenant :
    - competences_cv : liste des compétences identifiées dans le CV
    - nombre_offres_analysees : nombre d'offres actives évaluées
    - recommandations : liste triée par score décroissant
    """
    dico = dictionnaire or _obtenir_dictionnaire_complet()
    competences_cv = extraire_competences(texte_cv, dictionnaire=dico)

    if not competences_cv:
        raise NoSkillsDetectedError(
            "Aucune compétence reconnue n'a pu être identifiée dans ce CV. "
            "Vérifiez que votre CV mentionne clairement vos compétences techniques ou métier."
        )

    if offres_queryset is None:
        offres_qs = (
            Offre.objects.filter(statut='ACTIVE')
            .select_related('entreprise')
            .prefetch_related('competences')
        )
    else:
        offres_qs = offres_queryset.filter(statut='ACTIVE')

    offres = list(offres_qs)
    if not offres:
        raise NoActiveOffersError(
            "Aucune offre d'emploi active n'est actuellement disponible sur la plateforme."
        )

    # Préparation du document CV (texte nettoyé + compétences canoniques pour aligner les synonymes)
    doc_cv = nettoyer_texte(f"{texte_cv} {' '.join(competences_cv)}")
    if not doc_cv:
        doc_cv = " ".join(c.lower() for c in competences_cv)

    offres_preparees = [_preparer_document_offre(o, dico) for o in offres]
    corpus = [doc_cv] + [item['doc_nettoye'] or 'offre' for item in offres_preparees]

    # Vectorisation TF-IDF en conservant les tokens spéciaux (c++, c#, .net, etc.)
    vectoriseur = TfidfVectorizer(
        tokenizer=str.split,
        token_pattern=None,
        lowercase=False,
        ngram_range=(1, 2),
    )
    matrice_tfidf = vectoriseur.fit_transform(corpus)
    scores_cosinus = cosine_similarity(matrice_tfidf[0:1], matrice_tfidf[1:]).flatten()

    set_cv = set(competences_cv)
    resultats: List[Dict[str, Any]] = []

    for item, score in zip(offres_preparees, scores_cosinus):
        req = item['competences_requises']
        set_req = set(req)

        correspondantes = sorted(set_cv & set_req, key=str.lower)
        manquantes = sorted(set_req - set_cv, key=str.lower)
        score_pourcentage = round(max(0.0, min(1.0, float(score))) * 100, 1)

        resultats.append({
            'offre': item['offre'],
            'score_pourcentage': score_pourcentage,
            'competences_correspondantes': correspondantes,
            'competences_manquantes': manquantes,
        })

    # Classement par score décroissant, puis par nombre de compétences correspondantes
    resultats.sort(
        key=lambda r: (r['score_pourcentage'], len(r['competences_correspondantes'])),
        reverse=True,
    )

    if limite is not None and limite > 0:
        resultats = resultats[:limite]

    return {
        'competences_cv': competences_cv,
        'nombre_offres_analysees': len(offres),
        'recommandations': resultats,
    }


def recommander_offres_pour_pdf(
    fichier_pdf,
    offres_queryset=None,
    limite: Optional[int] = None,
) -> Dict[str, Any]:
    """Pipeline complet : validation/extraction PDF -> anonymisation -> compétences -> TF-IDF."""
    texte_anonymise = extraire_texte_pdf(fichier_pdf)
    return recommander_offres_pour_texte(
        texte_cv=texte_anonymise,
        offres_queryset=offres_queryset,
        limite=limite,
    )
