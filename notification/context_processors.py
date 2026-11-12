def notifications_unread(request):
    """Injecte le nombre de notifications non lues dans tous les templates."""
    if request.user.is_authenticated:
        try:
            from .models import Notification
            count = Notification.objects.filter(user=request.user, lue=False).count()
            return {'unread_notifications_count': count}
        except Exception:
            return {'unread_notifications_count': 0}
    return {'unread_notifications_count': 0}

