from django.test import TestCase, Client
from django.urls import reverse

from user.models import User, Role
from notification.models import Notification


class NotificationTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            username='user_notif',
            email='notif@test.com',
            password='Password123!',
            role=Role.CANDIDAT
        )

        self.n1 = Notification.objects.create(
            user=self.user,
            type='CANDIDATURE',
            message='Première notification de test',
            lue=False
        )
        self.n2 = Notification.objects.create(
            user=self.user,
            type='FORMATION',
            message='Deuxième notification de test',
            lue=False
        )

    def test_notification_listing_and_context_processor(self):
        """Vérifie la liste et le context processor de compteurs non lus."""
        self.client.login(username='user_notif', password='Password123!')

        response = self.client.get(reverse('notification:liste'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Première notification de test')
        self.assertEqual(response.context['unread_notifications_count'], 2)

    def test_mark_single_notification_read(self):
        """Vérifie le marquage d'une notification comme lue."""
        self.client.login(username='user_notif', password='Password123!')

        response = self.client.get(reverse('notification:marquer_lue', kwargs={'pk': self.n1.pk}))
        self.assertEqual(response.status_code, 302)

        self.n1.refresh_from_db()
        self.assertTrue(self.n1.lue)

    def test_mark_all_notifications_read(self):
        """Vérifie le marquage de toutes les notifications comme lues."""
        self.client.login(username='user_notif', password='Password123!')

        response = self.client.post(reverse('notification:tout_marquer_lu'))
        self.assertEqual(response.status_code, 302)

        self.n1.refresh_from_db()
        self.n2.refresh_from_db()
        self.assertTrue(self.n1.lue)
        self.assertTrue(self.n2.lue)
