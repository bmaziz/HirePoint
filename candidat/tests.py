from django.test import TestCase, Client
from django.urls import reverse
from django.core.files.uploadedfile import SimpleUploadedFile
from datetime import date

from user.models import Role
from candidat.models import Candidat
from cv.models import CV
from diplome.models import Diplome
from experience.models import Experience
from entreprise.models import Entreprise
from offre.models import Offre
from candidature.models import Candidature


class CandidatFeaturesTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.candidat = Candidat.objects.create_user(
            username='candidat_unit',
            email='candidat_unit@test.com',
            password='Password123!',
            role=Role.CANDIDAT,
            nom='Martin',
            prenom='Claire',
            telephone='0611223344',
            adresse='Lyon'
        )

    def test_cv_upload_and_delete(self):
        """Vérifie l'ajout, la consultation et la suppression d'un CV au format PDF."""
        self.client.login(username='candidat_unit', password='Password123!')

        # Téléversement d'un PDF
        pdf_content = b"%PDF-1.4 test cv content"
        uploaded_cv = SimpleUploadedFile("mon_cv.pdf", pdf_content, content_type="application/pdf")

        response = self.client.post(reverse('candidat:cv_manage'), {'fichier': uploaded_cv})
        self.assertEqual(response.status_code, 302)

        self.assertTrue(CV.objects.filter(candidat=self.candidat).exists())

        # Suppression du CV
        delete_response = self.client.post(reverse('candidat:cv_manage'), {'action': 'delete'})
        self.assertEqual(delete_response.status_code, 302)
        self.assertFalse(CV.objects.filter(candidat=self.candidat).exists())

    def test_diplome_crud(self):
        """Vérifie l'ajout et la suppression de diplômes."""
        self.client.login(username='candidat_unit', password='Password123!')

        # Ajout
        response = self.client.post(reverse('candidat:diplome_create'), {
            'titre': 'Master Informatique',
            'etablissement': 'Université de Lyon',
            'dateObtention': '2024-06-30',
        })
        self.assertEqual(response.status_code, 302)
        diplome = Diplome.objects.get(candidat=self.candidat)
        self.assertEqual(diplome.titre, 'Master Informatique')

        # Suppression
        del_resp = self.client.post(reverse('candidat:diplome_delete', kwargs={'pk': diplome.pk}))
        self.assertEqual(del_resp.status_code, 302)
        self.assertFalse(Diplome.objects.filter(pk=diplome.pk).exists())

    def test_experience_crud(self):
        """Vérifie l'ajout et la suppression d'expériences."""
        self.client.login(username='candidat_unit', password='Password123!')

        # Ajout
        response = self.client.post(reverse('candidat:experience_create'), {
            'poste': 'Développeur Django',
            'entreprise': 'WebTech',
            'description': 'Conception API REST',
            'dateDebut': '2023-01-01',
            'dateFin': '2024-01-01',
        })
        self.assertEqual(response.status_code, 302)
        exp = Experience.objects.get(candidat=self.candidat)
        self.assertEqual(exp.poste, 'Développeur Django')

        # Suppression
        del_resp = self.client.post(reverse('candidat:experience_delete', kwargs={'pk': exp.pk}))
        self.assertEqual(del_resp.status_code, 302)
        self.assertFalse(Experience.objects.filter(pk=exp.pk).exists())
