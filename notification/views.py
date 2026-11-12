from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import Notification


@login_required
def notification_list_view(request):
    """Consulter l'ensemble de ses notifications avec filtres lues / non-lues."""
    notifications = Notification.objects.filter(user=request.user).order_by('-dateCreation')

    filtre = request.GET.get('filtre', '')
    if filtre == 'non-lues':
        notifications = notifications.filter(lue=False)
    elif filtre == 'lues':
        notifications = notifications.filter(lue=True)

    unread_count = Notification.objects.filter(user=request.user, lue=False).count()

    return render(request, 'notification/notification_list.html', {
        'notifications': notifications,
        'unread_count': unread_count,
        'filtre': filtre,
    })


@login_required
def notification_mark_read_view(request, pk):
    """Marquer une notification comme lue."""
    notification = get_object_or_404(Notification, pk=pk, user=request.user)
    notification.lue = True
    notification.save()
    messages.success(request, "Notification marquée comme lue.")
    next_url = request.GET.get('next')
    if next_url:
        return redirect(next_url)
    return redirect('notification:liste')


@login_required
def notification_mark_all_read_view(request):
    """Marquer toutes ses notifications comme lues."""
    if request.method == 'POST':
        Notification.objects.filter(user=request.user, lue=False).update(lue=True)
        messages.success(request, "Toutes vos notifications ont été marquées comme lues.")
    return redirect('notification:liste')
