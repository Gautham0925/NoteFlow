from .models import Notification


def notifications_context(request):
    if not request.user.is_authenticated:
        return {"unread_count": 0, "latest_notifications": []}
    latest = Notification.objects.filter(user=request.user).order_by("-created_at")[:10]
    unread = Notification.objects.filter(user=request.user, is_read=False).count()
    return {"unread_count": unread, "latest_notifications": latest}
