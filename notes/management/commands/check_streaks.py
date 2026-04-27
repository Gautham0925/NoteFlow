from django.core.management.base import BaseCommand
from django.utils import timezone

from accounts.models import Notification, WritingStreak
from notes.models import Note


class Command(BaseCommand):
    help = "Mark streaks at risk after 18:00"

    def handle(self, *args, **options):
        now = timezone.localtime()
        if now.hour < 18:
            self.stdout.write("Skipping. It is before 18:00.")
            return

        today = now.date()
        for streak in WritingStreak.objects.select_related("user").all():
            wrote_today = Note.objects.filter(author=streak.user, created_at__date=today).exists()
            if not wrote_today:
                streak.streak_at_risk = True
                streak.save(update_fields=["streak_at_risk"])
                Notification.objects.create(
                    user=streak.user,
                    type="streak",
                    message="⚠️ Your streak is at risk!",
                )
        self.stdout.write(self.style.SUCCESS("Streak checks completed."))
