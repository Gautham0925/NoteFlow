from django.core.management.base import BaseCommand
from django.utils import timezone

from accounts.models import Notification, NotificationPreference
from notes.models import Note


class Command(BaseCommand):
    help = "Send daily writing reminders"

    def handle(self, *args, **options):
        today = timezone.localdate()
        for pref in NotificationPreference.objects.select_related("user").filter(daily_reminder=True):
            wrote_today = Note.objects.filter(author=pref.user, created_at__date=today).exists()
            if not wrote_today:
                Notification.objects.create(
                    user=pref.user,
                    type="reminder",
                    message="Time to write! Keep your streak alive.",
                )
        self.stdout.write(self.style.SUCCESS("Daily reminders sent."))
