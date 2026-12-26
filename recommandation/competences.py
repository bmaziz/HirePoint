"""
Module de nettoyage de texte (FR/EN) et d'identification des compétences avec gestion des synonymes.

Préserve les termes techniques sensibles à la ponctuation (C++, C#, .NET, Node.js, CI/CD, etc.)
et permet l'extension dynamique du dictionnaire via la base de données ou des règles personnalisées.
"""

import re
from typing import Dict, Iterable, List, Optional, Set


STOPWORDS_FR: Set[str] = {
    'alors', 'au', 'aucuns', 'aussi', 'autre', 'avant', 'avec', 'avoir', 'bon',
    'car', 'ce', 'cela', 'ces', 'ceux', 'chaque', 'ci', 'comme', 'comment',
    'dans', 'des', 'du', 'dedans', 'dehors', 'depuis', 'devrait', 'doit', 'donc',
    'dos', 'droite', 'début', 'elle', 'elles', 'en', 'encore', 'es', 'essai', 'est',
    'et', 'eu', 'fait', 'faites', 'fois', 'font', 'force', 'haut', 'hors', 'ici',
    'il', 'ils', 'je', 'juste', 'la', 'le', 'les', 'leur', 'là', 'ma',
    'maintenant', 'mais', 'mes', 'mine', 'moins', 'mon', 'mot', 'même', 'ni',
    'nommés', 'notre', 'nous', 'nouveaux', 'ont', 'ou', 'où', 'par', 'parce', 'parole',
    'pas', 'personnes', 'peut', 'peu', 'pièce', 'plupart', 'pour', 'pourquoi',
    'quand', 'que', 'quel', 'quelle', 'quelles', 'quels', 'qui', 'sa', 'sans',
    'ses', 'seulement', 'si', 'sien', 'sommes', 'son', 'sont', 'sous', 'soyez', 'suis', 'sujet',
    'sur', 'ta', 'tandis', 'tellement', 'tels', 'tes', 'ton', 'tous', 'tout',
    'trop', 'très', 'tu', 'valeur', 'voie', 'voient', 'vont', 'votre', 'vous',
    'vu', 'ça', 'étaient', 'état', 'étions', 'été', 'être', 'êtes', 'un', 'une', 'de',
    'à', 'ai', 'as', 'aux', 'avons', 'avez', 'd', 'l', 'n', 's', 'y', 'se', 'ne', 'plus', 'afin', 'entre',
    'chez', 'vers', 'ans', 'année', 'années', 'mois', 'jour', 'jours', 'poste',
    'profil', 'expérience', 'expériences', 'formation', 'formations', 'mission',
    'missions', 'compétence', 'compétences', 'projet', 'projets', 'équipe',
}

STOPWORDS_EN: Set[str] = {
    'a', 'about', 'above', 'after', 'again', 'against', 'all', 'am', 'an', 'and',
    'any', 'are', 'as', 'at', 'be', 'because', 'been', 'before', 'being',
    'below', 'between', 'both', 'but', 'by', 'can', 'did', 'do', 'does',
    'doing', 'don', 'down', 'during', 'each', 'few', 'for', 'from', 'further',
    'had', 'has', 'have', 'having', 'he', 'her', 'here', 'hers', 'herself',
    'him', 'himself', 'his', 'how', 'i', 'if', 'in', 'into', 'is', 'it', 'its',
    'itself', 'just', 'me', 'more', 'most', 'my', 'myself', 'no', 'nor', 'not',
    'now', 'of', 'off', 'on', 'once', 'only', 'or', 'other', 'our', 'ours',
    'ourselves', 'out', 'over', 'own', 's', 'same', 'she', 'should', 'so',
    'some', 'such', 't', 'than', 'that', 'the', 'their', 'theirs', 'them',
    'themselves', 'then', 'there', 'these', 'they', 'this', 'those', 'through',
    'to', 'too', 'under', 'until', 'up', 'very', 'was', 'we', 'were', 'what',
    'when', 'where', 'which', 'while', 'who', 'whom', 'why', 'will', 'with',
    'you', 'your', 'yours', 'yourself', 'yourselves', 'experience', 'skills',
    'role', 'team', 'work', 'working', 'years', 'year', 'project', 'projects',
}

STOPWORDS = STOPWORDS_FR | STOPWORDS_EN

# Dictionnaire extensible : Nom canonique -> Liste de synonymes / alias (en minuscules)
DICTIONNAIRE_COMPETENCES: Dict[str, List[str]] = {
    'Python': ['python', 'py', 'python3'],
    'JavaScript': ['javascript', 'js', 'ecmascript', 'es6'],
    'TypeScript': ['typescript', 'ts'],
    'Java': ['java', 'jee', 'j2ee'],
    'C++': ['c++', 'cpp'],
    'C#': ['c#', 'csharp'],
    '.NET': ['.net', 'dotnet', 'asp.net', '.net core'],
    'C': ['c'],
    'PHP': ['php', 'php8'],
    'Ruby': ['ruby', 'rails', 'ruby on rails'],
    'Go': ['golang', 'go'],
    'Rust': ['rust'],
    'Swift': ['swift'],
    'Kotlin': ['kotlin'],
    'SQL': ['sql', 'pl/sql', 'tsql'],
    'R': ['r'],
    'Bash': ['bash', 'shell', 'zsh'],
    'Django': ['django', 'drf', 'django rest framework'],
    'Flask': ['flask'],
    'FastAPI': ['fastapi'],
    'React': ['react', 'reactjs', 'react.js'],
    'Angular': ['angular', 'angularjs'],
    'Vue.js': ['vue', 'vuejs', 'vue.js'],
    'Next.js': ['nextjs', 'next.js'],
    'Node.js': ['nodejs', 'node.js', 'node'],
    'Express.js': ['express', 'expressjs', 'express.js'],
    'Spring Boot': ['spring boot', 'springboot', 'spring'],
    'Laravel': ['laravel'],
    'Symfony': ['symfony'],
    'HTML': ['html', 'html5'],
    'CSS': ['css', 'css3'],
    'Tailwind CSS': ['tailwind', 'tailwindcss', 'tailwind css'],
    'Bootstrap': ['bootstrap'],
    'Machine Learning': ['machine learning', 'ml', 'apprentissage automatique'],
    'Deep Learning': ['deep learning', 'dl', 'apprentissage profond'],
    'Intelligence Artificielle': ['intelligence artificielle', 'ia', 'ai', 'artificial intelligence'],
    'Data Science': ['data science', 'science des données'],
    'NLP': ['nlp', 'traitement automatique du langage', 'natural language processing'],
    'Scikit-learn': ['scikit-learn', 'sklearn'],
    'TensorFlow': ['tensorflow', 'tf'],
    'PyTorch': ['pytorch'],
    'Pandas': ['pandas'],
    'NumPy': ['numpy'],
    'Power BI': ['power bi', 'powerbi'],
    'Tableau': ['tableau'],
    'PostgreSQL': ['postgresql', 'postgres', 'psql'],
    'MySQL': ['mysql'],
    'SQLite': ['sqlite'],
    'MongoDB': ['mongodb', 'mongo'],
    'Redis': ['redis'],
    'Elasticsearch': ['elasticsearch', 'elastic'],
    'Docker': ['docker', 'conteneurisation'],
    'Kubernetes': ['kubernetes', 'k8s'],
    'AWS': ['aws', 'amazon web services'],
    'Azure': ['azure', 'microsoft azure'],
    'GCP': ['gcp', 'google cloud', 'google cloud platform'],
    'Git': ['git', 'github', 'gitlab'],
    'CI/CD': ['ci/cd', 'cicd', 'jenkins', 'github actions', 'gitlab ci'],
    'Terraform': ['terraform'],
    'Linux': ['linux', 'ubuntu', 'debian'],
    'Ansible': ['ansible'],
    'Agile': ['agile', 'scrum', 'kanban'],
    'REST API': ['rest', 'api rest', 'rest api', 'restful'],
    'GraphQL': ['graphql'],
    'Cybersécurité': ['cybersécurité', 'cybersecurite', 'cybersecurity', 'owasp', 'sécurité informatique'],
    'Tests unitaires': ['pytest', 'unittest', 'jest', 'tests unitaires', 'tdd'],
    'UI/UX': ['ui/ux', 'figma', 'ux', 'ui'],
}

# Tokeniser en préservant C++, C#, .NET, Node.js, CI/CD, scikit-learn, etc.
_TOKEN_REGEX = re.compile(r'(?:\.[a-z0-9]+|[a-z0-9à-ÿ]+(?:[.#+/-][a-z0-9à-ÿ]+)*[+#]*)')
_SINGLE_CHAR_SKILLS = {'c', 'r'}


def tokeniser_texte(texte: str) -> List[str]:
    """
    Met en minuscules, nettoie la ponctuation sans abîmer C++, C#, .NET, Node.js, CI/CD
    et retire les mots vides (FR/EN).
    """
    if not texte:
        return []

    texte_lower = texte.lower()
    tokens_bruts = _TOKEN_REGEX.findall(texte_lower)

    tokens_propres = []
    for tok in tokens_bruts:
        if tok in STOPWORDS:
            continue
        if len(tok) == 1 and tok not in _SINGLE_CHAR_SKILLS:
            continue
        tokens_propres.append(tok)

    return tokens_propres


def nettoyer_texte(texte: str) -> str:
    """Retourne le texte nettoyé sous forme de chaîne de tokens séparés par des espaces."""
    return " ".join(tokeniser_texte(texte))


def construire_dictionnaire_etendu(
    competences_bdd: Optional[Iterable[str]] = None,
    dictionnaire_base: Optional[Dict[str, List[str]]] = None,
) -> Dict[str, List[str]]:
    """
    Fusionne le dictionnaire de base avec les compétences enregistrées en base de données
    (ou fournies dynamiquement) pour garantir l'extensibilité.
    """
    dico: Dict[str, List[str]] = {
        k: list(v) for k, v in (dictionnaire_base or DICTIONNAIRE_COMPETENCES).items()
    }
    if not competences_bdd:
        return dico

    noms_existants_lower = {k.lower(): k for k in dico}
    for nom in competences_bdd:
        nom_clean = (nom or '').strip()
        if not nom_clean:
            continue
        nom_lower = nom_clean.lower()
        if nom_lower not in noms_existants_lower:
            dico[nom_clean] = [nom_lower]
            noms_existants_lower[nom_lower] = nom_clean
    return dico


def _contient_sequence(tokens: List[str], alias_tokens: List[str]) -> bool:
    """Vérifie si alias_tokens apparaît comme sous-séquence contiguë dans tokens."""
    n = len(alias_tokens)
    if n == 0 or n > len(tokens):
        return False
    if n == 1:
        return alias_tokens[0] in tokens
    for i in range(len(tokens) - n + 1):
        if tokens[i:i + n] == alias_tokens:
            return True
    return False


def extraire_competences(
    texte: str,
    dictionnaire: Optional[Dict[str, List[str]]] = None,
) -> List[str]:
    """
    Identifie les compétences présentes dans un texte en gérant les synonymes.

    Retourne une liste triée de noms canoniques de compétences détectées.
    """
    if not texte:
        return []

    dico = dictionnaire or DICTIONNAIRE_COMPETENCES
    # Pour la détection d'alias, on garde aussi les tokens bruts (hors ponctuation)
    # afin qu'un alias contenant un mot courant ne soit pas cassé.
    tokens = _TOKEN_REGEX.findall(texte.lower())
    if not tokens:
        return []

    detectees: List[str] = []
    for nom_canonique, alias_list in dico.items():
        trouve = False
        for alias in alias_list:
            alias_tokens = _TOKEN_REGEX.findall(alias.lower())
            if _contient_sequence(tokens, alias_tokens):
                trouve = True
                break
        if trouve:
            detectees.append(nom_canonique)

    return sorted(detectees, key=str.lower)
