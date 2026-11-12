from django.test import TestCase, Client
from django.urls import reverse
from datetime import date, timedelta

from user.models import Role
from entreprise.models import Entreprise
from candidat.models import Candidat
from offre.models import Offre
from candidature.models import Candidature, StatutCandidature
from notification.models import Notification


class EntrepriseManagementTests(TestCase):
    def setUp(self):
        self.client = Client()

        self.entreprise = Entreprise.objects.create_user(
            username='innovatech',
            email='recrutement@innovatech.com',
            password='Password123!',
            role=Role.ENTREPRISE,
            nomEntreprise='InnovaTech Labs',
            secteur='Intelligence Artificielle',
            adresse='Nantes'
        )

        self.candidat = Candidat.objects.create_user(
            username='candidat_nantes',
            email='candidat_nantes@test.com',
            password='Password123!',
            role=Role.CANDIDAT,
            nom='Girard',
            prenom='Lucie',
            telephone='0612345678',
            adresse='Nantes'
        )

        self.offre = Offre.objects.create(
            titre='Data Scientist NLP',
            description='Modélisation LLM et déploiement.',
            localisation='Nantes',
            typeContrat='CDI',
            niveauExperience='Intermédiaire (2-5 ans)',
            salaire=55000.00,
            dateExpiration=date.today() + timedelta(days=20),
            statut='ACTIVE',
            entreprise=self.entreprise
        )

        self.candidature = Candidature.objects.create(
            candidat=self.candidat,
            offre=self.offre,
            lettreMotivation='Spécialiste NLP et PyTorch.',
            statut=StatutCandidature.EN_ATTENTE
        )

    def test_offre_crud_by_entreprise(self):
        """Vérifie le CRUD complet des offres par l'entreprise."""
        self.client.login(username='innovatech', password='Password123!')

        # 1. Création
        create_resp = self.client.post(reverse('entreprise:offre_create'), {
            'titre': 'Ingénieur MLOps',
            'typeContrat': 'CDI',
            'localisation': 'Nantes',
            'niveauExperience': 'Senior (5+ ans)',
            'salaire': '62000.00',
            'dateExpiration': (date.today() + timedelta(days=45)).strftime('%Y-%m-%d'),
            'statut': 'ACTIVE',
            'description': 'Gestion des pipelines ML et Kubernetes.',
        })
        self.assertEqual(create_resp.status_code, 302)
        self.assertTrue(Offre.objects.filter(titre='Ingénieur MLOps', entreprise=self.entreprise).exists())

        # 2. Modification
        new_offre = Offre.objects.get(titre='Ingénieur MLOps')
        update_resp = self.client.post(reverse('entreprise:offre_update', kwargs={'pk': new_offre.pk}), {
            'titre': 'Lead MLOps & Cloud',
            'typeContrat': 'CDI',
            'localisation': 'Nantes',
            'niveauExperience': 'Senior (5+ ans)',
            'salaire': '68000.00',
            'dateExpiration': (date.today() + timedelta(days=45)).strftime('%Y-%m-%d'),
            'statut': 'ACTIVE',
            'description': 'Description mise à jour.',
        })
        self.assertEqual(update_resp.status_code, 302)
        new_offre.refresh_from_db()
        self.assertEqual(new_offre.titre, 'Lead MLOps & Cloud')

        # 3. Suppression
        del_resp = self.client.post(reverse('entreprise:offre_delete', kwargs={'pk': new_offre.pk}))
        self.assertEqual(del_resp.status_code, 302)
        self.assertFalse(Offre.objects.filter(pk=new_offre.pk).exists())

    def test_entreprise_accept_candidature_and_notifies_candidat(self):
        """Vérifie l'acceptation d'une candidature et l'envoi de la notification."""
        self.client.login(username='innovatech', password='Password123!')

        response = self.client.post(
            reverse('entreprise:candidature_decision', kwargs={'pk': self.candidature.pk}),
            {'decision': 'ACCEPTER'}
        )
        self.assertEqual(response.status_code, 302)

        self.candidature.refresh_from_db()
        self.assertEqual(self.candidature.statut, StatutCandidature.ACCEPTEE)

        # Notification reçue par le candidat
        notif = Notification.objects.filter(user=self.candidat, type='CANDIDATURE')
        self.assertTrue(notif.exists())
        self.assertIn('acceptée', notif.first().message)

    def test_entreprise_refuse_candidature_and_notifies_candidat(self):
        """Vérifie le refus d'une candidature et l'envoi de la notification."""
        self.client.login(username='innovatech', password='Password123!')

        response = self.client.post(
            reverse('entreprise:candidature_decision', kwargs={'pk': self.candidature.pk}),
            {'decision': 'REFUSER'}
        )
        self.assertEqual(response.status_code, 302)

        self.candidature.refresh_from_db()
        self.assertEqual(self.candidature.statut, StatutCandidature.REFUSEE)

        # Notification reçue par le candidat
        notif = Notification.objects.filter(user=self.candidat, type='CANDIDATURE')
        self.assertTrue(notif.exists())
        self.assertIn('pas été retenue', notif.first().message)
