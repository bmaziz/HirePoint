from django.test import TestCase, Client
from django.urls import reverse
from datetime import date, timedelta

from user.models import Role
from formateur.models import Formateur
from candidat.models import Candidat
from formation.models import Formation
from inscription.models import Inscription
from notification.models import Notification


class FormationAndInscriptionTests(TestCase):
    def setUp(self):
        self.client = Client()

        self.formateur = Formateur.objects.create_user(
            username='formateur_expert',
            email='expert@formation.fr',
            password='Password123!',
            role=Role.FORMATEUR,
            nom='Rousseau',
            prenom='Antoine',
            specialite='Architecture Cloud & Sécurité'
        )

        self.formation = Formation.objects.create(
            titre='Certification AWS Solutions Architect',
            description='Préparation complète à l\'examen SAA-C03.',
            domaine='Cloud Computing',
            niveau='Avancé',
            duree=40,
            dateDebut=date.today() + timedelta(days=10),
            dateFin=date.today() + timedelta(days=20),
            nombrePlaces=15,
            lieu='En ligne',
            formateur=self.formateur
        )

        self.candidat = Candidat.objects.create_user(
            username='candidat_cloud',
            email='candidat_cloud@test.fr',
            password='Password123!',
            role=Role.CANDIDAT,
            nom='Lemoine',
            prenom='Thomas',
            telephone='0611223344',
            adresse='Bordeaux'
        )

    def test_formation_catalog_and_search(self):
        """Vérifie le catalogue public et la recherche par domaine et mot-clé."""
        response = self.client.get(reverse('formation:liste'), {'q': 'AWS'})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Certification AWS Solutions Architect')

    def test_formation_detail(self):
        """Vérifie la consultation de la fiche de formation."""
        response = self.client.get(reverse('formation:detail', kwargs={'pk': self.formation.pk}))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Antoine Rousseau')
        self.assertContains(response, '40 heures')

    def test_candidat_inscription_flow(self):
        """Vérifie l'inscription d'un candidat et la notification du formateur."""
        self.client.login(username='candidat_cloud', password='Password123!')

        response = self.client.post(reverse('formation:inscrire', kwargs={'pk': self.formation.pk}))
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, reverse('candidat:mes_formations'))

        # Inscription enregistrée
        self.assertTrue(Inscription.objects.filter(candidat=self.candidat, formation=self.formation).exists())

        # Notification formateur
        notif_formateur = Notification.objects.filter(user=self.formateur, type='FORMATION')
        self.assertTrue(notif_formateur.exists())
        self.assertIn('Nouvelle inscription', notif_formateur.first().message)

        # Notification candidat
        notif_candidat = Notification.objects.filter(user=self.candidat, type='FORMATION')
        self.assertTrue(notif_candidat.exists())
