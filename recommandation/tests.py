from datetime import date, timedelta
import io

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase
from django.urls import reverse

from candidat.models import Candidat
from competence.models import Competence
from entreprise.models import Entreprise
from offre.models import Offre
from user.models import Role

from .competences import (
    construire_dictionnaire_etendu,
    extraire_competences,
    nettoyer_texte,
)
from .extraction import (
    FileTooLargeError,
    InvalidFileTypeError,
    ScannedOrEmptyPDFError,
    extraire_texte_pdf,
)
from .recommandation import (
    NoActiveOffersError,
    NoSkillsDetectedError,
    recommander_offres_pour_pdf,
)


def generer_pdf_bytes(lignes: list[str]) -> bytes:
    """
    Génère un document PDF 1.4 valide en mémoire contenant les lignes de texte fournies,
    lisible par pdfplumber sans dépendance externe supplémentaire.
    """
    def _escape_pdf_str(s: str) -> str:
        # Encodage Latin-1 compatible Helvetica WinAnsiEncoding pour les caractères courants
        s_ascii = (
            s.replace('\\', '\\\\')
            .replace('(', '\\(')
            .replace(')', '\\)')
        )
        return s_ascii

    commands = ["BT", "/F1 11 Tf", "50 760 Td", "14 TL"]
    for idx, ligne in enumerate(lignes):
        escaped = _escape_pdf_str(ligne)
        if idx == 0:
            commands.append(f"({escaped}) Tj")
        else:
            commands.append(f"T* ({escaped}) Tj")
    commands.append("ET")
    stream_data = "\n".join(commands).encode('latin-1', errors='replace')

    objects = [
        b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n",
        b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n",
        (
            b"3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
            b"/Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>\nendobj\n"
        ),
        (
            f"4 0 obj\n<< /Length {len(stream_data)} >>\nstream\n".encode('ascii')
            + stream_data
            + b"\nendstream\nendobj\n"
        ),
        b"5 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n",
    ]

    pdf_buffer = io.BytesIO()
    pdf_buffer.write(b"%PDF-1.4\n")
    offsets = []
    for obj in objects:
        offsets.append(pdf_buffer.tell())
        pdf_buffer.write(obj)

    xref_pos = pdf_buffer.tell()
    pdf_buffer.write(f"xref\n0 {len(objects) + 1}\n".encode('ascii'))
    pdf_buffer.write(b"0000000000 65535 f \n")
    for off in offsets:
        pdf_buffer.write(f"{off:010d} 00000 n \n".encode('ascii'))

    pdf_buffer.write(
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode('ascii')
    )
    return pdf_buffer.getvalue()


class NettoyageEtCompetencesTests(TestCase):
    def test_nettoyage_preserve_termes_speciaux_et_retire_stopwords(self):
        texte = "Bonjour, je suis développeur C++, C# et .NET avec de l'expérience en CI/CD and Node.js!"
        nettoye = nettoyer_texte(texte)

        self.assertIn('c++', nettoye)
        self.assertIn('c#', nettoye)
        self.assertIn('.net', nettoye)
        self.assertIn('ci/cd', nettoye)
        self.assertIn('node.js', nettoye)
        # Stopwords FR/EN retirés
        self.assertNotIn('je', nettoye.split())
        self.assertNotIn('suis', nettoye.split())
        self.assertNotIn('and', nettoye.split())

    def test_extraction_competences_et_synonymes(self):
        texte = "Compétences : JS, py, k8s, postgres, C++, C#, .NET, ml."
        comps = extraire_competences(texte)

        self.assertIn('JavaScript', comps)
        self.assertIn('Python', comps)
        self.assertIn('Kubernetes', comps)
        self.assertIn('PostgreSQL', comps)
        self.assertIn('C++', comps)
        self.assertIn('C#', comps)
        self.assertIn('.NET', comps)
        self.assertIn('Machine Learning', comps)

    def test_dictionnaire_extensible_depuis_bdd(self):
        dico = construire_dictionnaire_etendu(competences_bdd=['Elixir', 'Python'])
        comps = extraire_competences("Développement backend en Elixir et py.", dictionnaire=dico)
        self.assertIn('Elixir', comps)
        self.assertIn('Python', comps)


class ExtractionPDFTests(TestCase):
    def test_extraction_pdf_valide_et_anonymisation_pii(self):
        pdf_bytes = generer_pdf_bytes([
            "Alice Dupont - alice.dupont@gmail.com - +33 6 12 34 56 78",
            "https://linkedin.com/in/alicedupont",
            "Developpeur Python Django PostgreSQL Docker JS",
        ])
        fichier = SimpleUploadedFile("cv_alice.pdf", pdf_bytes, content_type="application/pdf")
        texte = extraire_texte_pdf(fichier)

        self.assertIn("Python", texte)
        self.assertIn("Django", texte)
        # Données personnelles masquées
        self.assertNotIn("alice.dupont@gmail.com", texte)
        self.assertNotIn("12 34 56 78", texte)
        self.assertNotIn("linkedin.com", texte)

    def test_erreur_fichier_non_pdf(self):
        fichier_txt = SimpleUploadedFile("cv.txt", b"Python Django", content_type="text/plain")
        with self.assertRaises(InvalidFileTypeError):
            extraire_texte_pdf(fichier_txt)

        faux_pdf = SimpleUploadedFile("faux.pdf", b"NOT_A_PDF_HEADER", content_type="application/pdf")
        with self.assertRaises(InvalidFileTypeError):
            extraire_texte_pdf(faux_pdf)

    def test_erreur_fichier_trop_volumineux(self):
        pdf_bytes = generer_pdf_bytes(["Developpeur Python Django"])
        fichier = SimpleUploadedFile("gros_cv.pdf", pdf_bytes, content_type="application/pdf")
        with self.assertRaises(FileTooLargeError):
            extraire_texte_pdf(fichier, max_size_bytes=50)

    def test_erreur_pdf_scanne_sans_texte(self):
        pdf_vide_bytes = generer_pdf_bytes([])
        fichier = SimpleUploadedFile("scan.pdf", pdf_vide_bytes, content_type="application/pdf")
        with self.assertRaises(ScannedOrEmptyPDFError):
            extraire_texte_pdf(fichier)


class RecommandationIAIntegrationTests(TestCase):
    def setUp(self):
        self.client = Client()

        self.candidat = Candidat.objects.create_user(
            username='cand_ia',
            email='cand_ia@test.fr',
            password='Password123!',
            role=Role.CANDIDAT,
            nom='Durand',
            prenom='Luc',
            telephone='0601020304',
            adresse='Paris',
        )
        self.entreprise = Entreprise.objects.create_user(
            username='ent_ia',
            email='ent_ia@test.fr',
            password='Password123!',
            role=Role.ENTREPRISE,
            nomEntreprise='TechIA Corp',
            secteur='IT',
            adresse='Paris',
        )

        # Compétences en BDD
        self.comp_python = Competence.objects.create(nom='Python')
        self.comp_django = Competence.objects.create(nom='Django')
        self.comp_docker = Competence.objects.create(nom='Docker')
        self.comp_k8s = Competence.objects.create(nom='Kubernetes')
        self.comp_js = Competence.objects.create(nom='JavaScript')
        self.comp_react = Competence.objects.create(nom='React')
        self.comp_cpp = Competence.objects.create(nom='C++')
        self.comp_csharp = Competence.objects.create(nom='C#')
        self.comp_dotnet = Competence.objects.create(nom='.NET')

        exp_date = date.today() + timedelta(days=30)

        # Offre 1 : Python / Django (active)
        self.offre_python = Offre.objects.create(
            titre='Developpeur Backend Python Django',
            description='Conception API REST avec Python, Django, PostgreSQL, Docker et Kubernetes.',
            localisation='Paris',
            typeContrat='CDI',
            niveauExperience='Intermédiaire (2-5 ans)',
            dateExpiration=exp_date,
            statut='ACTIVE',
            entreprise=self.entreprise,
        )
        self.offre_python.competences.add(self.comp_python, self.comp_django, self.comp_docker, self.comp_k8s)

        # Offre 2 : Frontend JS / React (active)
        self.offre_js = Offre.objects.create(
            titre='Developpeur Frontend JavaScript React',
            description='Creation interfaces web modernes en JavaScript et React.',
            localisation='Lyon',
            typeContrat='CDI',
            niveauExperience='Junior (0-2 ans)',
            dateExpiration=exp_date,
            statut='ACTIVE',
            entreprise=self.entreprise,
        )
        self.offre_js.competences.add(self.comp_js, self.comp_react)

        # Offre 3 : C++ / C# / .NET (active)
        self.offre_dotnet = Offre.objects.create(
            titre='Architecte .NET C# et C++',
            description='Developpement systemes critiques en C++, C# et .NET.',
            localisation='Toulouse',
            typeContrat='CDI',
            niveauExperience='Senior (5+ ans)',
            dateExpiration=exp_date,
            statut='ACTIVE',
            entreprise=self.entreprise,
        )
        self.offre_dotnet.competences.add(self.comp_cpp, self.comp_csharp, self.comp_dotnet)

        # Offre 4 : Clôturée (ne doit PAS apparaître)
        self.offre_cloturee = Offre.objects.create(
            titre='Developpeur Python Senior Cloture',
            description='Python Django Docker PostgreSQL',
            localisation='Paris',
            typeContrat='CDI',
            niveauExperience='Senior (5+ ans)',
            dateExpiration=exp_date,
            statut='CLOTUREE',
            entreprise=self.entreprise,
        )
        self.offre_cloturee.competences.add(self.comp_python, self.comp_django)

    def test_classement_tfidf_cv_python_et_exclusion_offres_cloturees(self):
        pdf_bytes = generer_pdf_bytes([
            "Profil : Developpeur Backend Senior",
            "Competences : Python, Django, PostgreSQL, Docker, JS, REST API",
            "Realisation d'applications web scalables et conteneurisees.",
        ])
        fichier = SimpleUploadedFile("cv_python.pdf", pdf_bytes, content_type="application/pdf")

        res = recommander_offres_pour_pdf(fichier)

        self.assertEqual(res['nombre_offres_analysees'], 3)
        titres_retournes = [r['offre'].titre for r in res['recommandations']]
        self.assertNotIn('Developpeur Python Senior Cloture', titres_retournes)

        # L'offre Python/Django doit être classée en premier
        top = res['recommandations'][0]
        self.assertEqual(top['offre'], self.offre_python)
        self.assertGreater(top['score_pourcentage'], res['recommandations'][1]['score_pourcentage'])
        self.assertIn('Python', top['competences_correspondantes'])
        self.assertIn('Django', top['competences_correspondantes'])
        self.assertIn('Docker', top['competences_correspondantes'])
        self.assertIn('Kubernetes', top['competences_manquantes'])

    def test_classement_tfidf_cv_dotnet_cpp(self):
        pdf_bytes = generer_pdf_bytes([
            "Ingenieur Logiciel Systeme",
            "Expertise en C++, C#, .NET, architecture applicative haute performance.",
        ])
        fichier = SimpleUploadedFile("cv_dotnet.pdf", pdf_bytes, content_type="application/pdf")

        res = recommander_offres_pour_pdf(fichier)
        top = res['recommandations'][0]

        self.assertEqual(top['offre'], self.offre_dotnet)
        self.assertIn('C++', top['competences_correspondantes'])
        self.assertIn('C#', top['competences_correspondantes'])
        self.assertIn('.NET', top['competences_correspondantes'])
        self.assertEqual(top['competences_manquantes'], [])

    def test_erreur_aucune_competence_detectee(self):
        pdf_bytes = generer_pdf_bytes([
            "Bonjour je suis tres motive et dynamique avec un bon esprit d equipe.",
            "Disponible immediatement pour tout entretien.",
        ])
        fichier = SimpleUploadedFile("cv_sans_skills.pdf", pdf_bytes, content_type="application/pdf")

        with self.assertRaises(NoSkillsDetectedError):
            recommander_offres_pour_pdf(fichier)

    def test_erreur_aucune_offre_active(self):
        Offre.objects.update(statut='CLOTUREE')
        pdf_bytes = generer_pdf_bytes(["Developpeur Python Django Docker"])
        fichier = SimpleUploadedFile("cv_python.pdf", pdf_bytes, content_type="application/pdf")

        with self.assertRaises(NoActiveOffersError):
            recommander_offres_pour_pdf(fichier)

    def test_api_securite_et_reponse_json(self):
        pdf_bytes = generer_pdf_bytes([
            "luc.durand@email.com - 06 11 22 33 44",
            "Developpeur Python Django Docker",
        ])

        # 1. Non authentifié -> 401
        resp_anon = self.client.post(
            reverse('recommandation:api_recommander'),
            {'cv': SimpleUploadedFile("cv.pdf", pdf_bytes, content_type="application/pdf")},
        )
        self.assertEqual(resp_anon.status_code, 401)

        # 2. Entreprise -> 403
        self.client.login(username='ent_ia', password='Password123!')
        resp_ent = self.client.post(
            reverse('recommandation:api_recommander'),
            {'cv': SimpleUploadedFile("cv.pdf", pdf_bytes, content_type="application/pdf")},
        )
        self.assertEqual(resp_ent.status_code, 403)
        self.client.logout()

        # 3. Candidat authentifié -> 200 JSON sans PII
        self.client.login(username='cand_ia', password='Password123!')
        resp_ok = self.client.post(
            reverse('recommandation:api_recommander'),
            {'cv': SimpleUploadedFile("cv.pdf", pdf_bytes, content_type="application/pdf")},
        )
        self.assertEqual(resp_ok.status_code, 200)
        data = resp_ok.json()
        self.assertEqual(data['status'], 'ok')
        self.assertEqual(data['recommandations'][0]['offre_id'], self.offre_python.pk)
        self.assertNotIn('luc.durand@email.com', resp_ok.content.decode('utf-8'))
        self.assertNotIn('06 11 22 33 44', resp_ok.content.decode('utf-8'))

    def test_interface_ui_recommandation(self):
        self.client.login(username='cand_ia', password='Password123!')

        # GET
        resp_get = self.client.get(reverse('recommandation:index'))
        self.assertEqual(resp_get.status_code, 200)

        # POST avec CV valide
        pdf_bytes = generer_pdf_bytes(["Developpeur Python Django PostgreSQL Docker"])
        resp_post = self.client.post(
            reverse('recommandation:index'),
            {
                'mode': 'upload',
                'fichier_cv': SimpleUploadedFile("cv.pdf", pdf_bytes, content_type="application/pdf"),
            },
        )
        self.assertEqual(resp_post.status_code, 200)
        self.assertContains(resp_post, 'Developpeur Backend Python Django')
        self.assertContains(resp_post, 'Kubernetes')

        # POST avec PDF scanné (vide) -> message d'erreur affiché
        pdf_vide = generer_pdf_bytes([])
        resp_err = self.client.post(
            reverse('recommandation:index'),
            {
                'mode': 'upload',
                'fichier_cv': SimpleUploadedFile("scan.pdf", pdf_vide, content_type="application/pdf"),
            },
        )
        self.assertEqual(resp_err.status_code, 200)
        self.assertContains(resp_err, 'document scanné')
