from django.test import TestCase, Client
from django.urls import reverse
from django.core.files.uploadedfile import SimpleUploadedFile
from datetime import date, timedelta

from user.models import Role
from candidat.models import Candidat
from entreprise.models import Entreprise
from offre.models import Offre
from candidature.models import Candidature
from notification.models import Notification


class OffreAndCandidatureTests(TestCase):
    def setUp(self):
        self.client = Client()

        # Entreprise
        self.entreprise = Entreprise.objects.create_user(
            username='techcorp',
            email='contact@techcorp.fr',
            password='Password123!',
            role=Role.ENTREPRISE,
            nomEntreprise='TechCorp Solutions',
            secteur='Technologies',
            adresse='Paris'
        )

        # Offre
        self.offre = Offre.objects.create(
            titre='Ingénieur DevOps Python',
            description='Poste CI/CD, Docker, Kubernetes et AWS.',
            localisation='Paris',
            typeContrat='CDI',
            niveauExperience='Senior (5+ ans)',
            salaire=60000.00,
            dateExpiration=date.today() + timedelta(days=30),
            statut='ACTIVE',
            entreprise=self.entreprise
        )

        # Candidat
        self.candidat = Candidat.objects.create_user(
            username='candidat_devops',
            email='devops@test.fr',
            password='Password123!',
            role=Role.CANDIDAT,
            nom='Bernard',
            prenom='Paul',
            telephone='0600000000',
            adresse='Paris'
        )

    def test_offre_listing_and_search(self):
        """Vérifie la recherche et le filtrage des offres."""
        response = self.client.get(reverse('offre:liste'), {'q': 'DevOps'})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Ingénieur DevOps Python')

        # Recherche sans résultat
        resp_empty = self.client.get(reverse('offre:liste'), {'q': 'Dentiste'})
        self.assertEqual(resp_empty.status_code, 200)
        self.assertNotContains(resp_empty, 'Ingénieur DevOps Python')

    def test_offre_detail(self):
        """Vérifie l'affichage de la fiche d'une offre."""
        response = self.client.get(reverse('offre:detail', kwargs={'pk': self.offre.pk}))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'TechCorp Solutions')
        self.assertContains(response, '60000')

    def test_candidat_postuler_with_cv(self):
        """Vérifie l'envoi d'une candidature avec CV et la création des notifications."""
        self.client.login(username='candidat_devops', password='Password123!')

        cv_file = SimpleUploadedFile("cv_paul.pdf", b"%PDF-1.4 devops cv", content_type="application/pdf")

        response = self.client.post(reverse('offre:postuler', kwargs={'pk': self.offre.pk}), {
            'lettreMotivation': 'Très motivé par votre stack Kubernetes.',
            'nouveau_cv': cv_file,
        })
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, reverse('candidat:mes_candidatures'))

        # Vérifie en BDD
        candidature = Candidature.objects.get(candidat=self.candidat, offre=self.offre)
        self.assertEqual(candidature.statut, 'EN ATTENTE')
        self.assertIn('Kubernetes', candidature.lettreMotivation)

        # Vérifie la notification à l'entreprise
        notif_entreprise = Notification.objects.filter(user=self.entreprise, type='CANDIDATURE')
        self.assertTrue(notif_entreprise.exists())
