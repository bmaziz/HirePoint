"""
Module d'extraction sécurisée de texte depuis un CV au format PDF.

Gère :
- La validation stricte du format (extension .pdf + signature %PDF-) et de la taille.
- L'extraction de texte en mémoire via pdfplumber (sans écriture temporaire sur disque).
- La détection des PDF scannés ou vides (sans texte sélectionnable).
- L'anonymisation immédiate des données personnelles (emails, téléphones, URLs personnelles).
"""

import io
import re
import pdfplumber


MAX_PDF_SIZE_BYTES = 5 * 1024 * 1024  # 5 Mo


class CVExtractionError(Exception):
    """Erreur de base lors de l'extraction d'un CV."""


class InvalidFileTypeError(CVExtractionError):
    """Le fichier fourni n'est pas un PDF valide."""


class FileTooLargeError(CVExtractionError):
    """Le fichier dépasse la taille maximale autorisée."""


class ScannedOrEmptyPDFError(CVExtractionError):
    """Le PDF ne contient pas de texte extractible (document scanné ou vide)."""


def valider_fichier_pdf(fichier, max_size_bytes: int = MAX_PDF_SIZE_BYTES) -> None:
    """Valide l'extension, la taille et l'en-tête binaire (%PDF-) d'un fichier uploadé."""
    if fichier is None:
        raise InvalidFileTypeError("Aucun fichier n'a été fourni.")

    nom = getattr(fichier, 'name', '') or ''
    if not nom.lower().endswith('.pdf'):
        raise InvalidFileTypeError("Format invalide : seuls les fichiers au format PDF (.pdf) sont acceptés.")

    taille = getattr(fichier, 'size', None)
    if taille is None:
        pos = fichier.tell()
        fichier.seek(0, io.SEEK_END)
        taille = fichier.tell()
        fichier.seek(pos)

    if taille <= 0:
        raise InvalidFileTypeError("Le fichier PDF fourni est vide.")

    if taille > max_size_bytes:
        max_mo = max_size_bytes / (1024 * 1024)
        raise FileTooLargeError(f"Fichier trop volumineux : la taille maximale autorisée est de {max_mo:.0f} Mo.")

    # Vérification de la signature magique PDF
    pos = fichier.tell()
    fichier.seek(0)
    header = fichier.read(5)
    fichier.seek(pos)

    if header != b'%PDF-':
        raise InvalidFileTypeError("Le contenu du fichier ne correspond pas à un document PDF valide.")


def anonymiser_donnees_personnelles(texte: str) -> str:
    """Masque les données personnelles sensibles (emails, téléphones, liens personnels) avant traitement NLP."""
    if not texte:
        return ''

    # Masquer les adresses e-mail
    texte = re.sub(
        r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b',
        ' ',
        texte,
    )

    # Masquer les numéros de téléphone (formats internationaux et locaux)
    texte = re.sub(
        r'(?:\+?\d{1,3}[\s.-]?)?(?:\(?\d{1,4}\)?[\s.-]?){2,5}\d{2,4}',
        lambda m: ' ' if sum(c.isdigit() for c in m.group(0)) >= 8 else m.group(0),
        texte,
    )

    # Masquer les URLs personnelles (LinkedIn, GitHub, portfolios)
    texte = re.sub(r'https?://\S+|www\.\S+', ' ', texte)

    return texte


def extraire_texte_pdf(fichier, max_size_bytes: int = MAX_PDF_SIZE_BYTES) -> str:
    """
    Extrait et anonymise le texte d'un fichier PDF en mémoire avec pdfplumber.

    Lève InvalidFileTypeError, FileTooLargeError ou ScannedOrEmptyPDFError en cas de problème.
    """
    valider_fichier_pdf(fichier, max_size_bytes=max_size_bytes)

    pos = fichier.tell()
    fichier.seek(0)
    contenu_bytes = fichier.read()
    fichier.seek(pos)

    try:
        pages_texte = []
        with pdfplumber.open(io.BytesIO(contenu_bytes)) as pdf:
            for page in pdf.pages:
                page_txt = page.extract_text() or ''
                if page_txt.strip():
                    pages_texte.append(page_txt)
    except Exception as exc:
        raise InvalidFileTypeError("Impossible de lire ce fichier PDF (fichier corrompu ou protégé).") from exc

    texte_brut = "\n".join(pages_texte).strip()

    # Vérifier qu'il y a suffisamment de caractères alphanumériques (détection de PDF scanné/image)
    caracteres_utiles = re.findall(r'[A-Za-zÀ-ÿ0-9]', texte_brut)
    if len(caracteres_utiles) < 20:
        raise ScannedOrEmptyPDFError(
            "Aucun texte exploitable n'a été détecté dans ce PDF. "
            "Il s'agit probablement d'un document scanné (image) sans couche texte."
        )

    return anonymiser_donnees_personnelles(texte_brut)
