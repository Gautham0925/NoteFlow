from datetime import timedelta

from django.db.models import Count, Max
from django.utils import timezone
from ipware import get_client_ip

from accounts.models import Notification, WritingStreak
from .models import AuditLog, Badge, Note, NoteDocument, NoteView, UserBadge


def create_audit_log(request, action, target, metadata=None, user=None):
    ip, _ = get_client_ip(request)
    AuditLog.objects.create(
        user=user if user is not None else (request.user if request.user.is_authenticated else None),
        action=action,
        target=target,
        ip_address=ip or "",
        metadata=metadata or {},
    )


def update_writing_streak(user):
    today = timezone.localdate()
    yesterday = today - timedelta(days=1)
    streak, _ = WritingStreak.objects.get_or_create(user=user)

    if streak.last_written == today:
        return streak
    if streak.last_written == yesterday:
        streak.current_streak += 1
    else:
        streak.current_streak = 1

    streak.last_written = today
    streak.longest_streak = max(streak.longest_streak, streak.current_streak)
    streak.streak_at_risk = False
    streak.save()
    return streak


def evaluate_badges(user):
    notes_count = Note.objects.filter(author=user).count()
    ctf_notes_count = Note.objects.filter(author=user, ctf_status="Solved").count()
    docs_uploaded = NoteDocument.objects.filter(note__author=user).count()
    streak = WritingStreak.objects.filter(user=user).first()
    current_streak = streak.current_streak if streak else 0
    max_views = (
        NoteView.objects.filter(note__author=user)
        .values("note")
        .annotate(c=Count("id"))
        .aggregate(Max("c"))
        .get("c__max")
        or 0
    )

    metrics = {
        "notes_count": notes_count,
        "ctf_notes_count": ctf_notes_count,
        "docs_uploaded": docs_uploaded,
        "current_streak": current_streak,
        "max_views": max_views,
    }

    for badge in Badge.objects.all():
        try:
            awarded = eval(badge.condition, {"__builtins__": {}}, metrics)
        except Exception:
            awarded = False
        if awarded and not UserBadge.objects.filter(user=user, badge=badge).exists():
            UserBadge.objects.create(user=user, badge=badge)
            Notification.objects.create(
                user=user,
                type="badge",
                message=f"Badge unlocked: {badge.name}",
            )
