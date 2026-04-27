from django.contrib.auth.signals import user_logged_in, user_logged_out
from django.db.models.signals import post_save
from django.dispatch import receiver
from ipware import get_client_ip

from notes.models import AuditLog
from .models import NotificationPreference, User, WritingStreak


@receiver(post_save, sender=User)
def create_user_defaults(sender, instance, created, **kwargs):
    if created:
        NotificationPreference.objects.create(user=instance)
        WritingStreak.objects.create(user=instance)


@receiver(user_logged_in)
def log_login(sender, request, user, **kwargs):
    ip, _ = get_client_ip(request)
    AuditLog.objects.create(
        user=user,
        action="login",
        target="account",
        ip_address=ip or "",
        metadata={"session_key": request.session.session_key or ""},
    )


@receiver(user_logged_out)
def log_logout(sender, request, user, **kwargs):
    if request is None:
        return
    ip, _ = get_client_ip(request)
    AuditLog.objects.create(
        user=user,
        action="logout",
        target="account",
        ip_address=ip or "",
        metadata={"session_key": request.session.session_key or ""},
    )
