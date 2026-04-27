from django.core.management.base import BaseCommand
from django.utils import timezone

from accounts.models import Notification, User
from notes.models import Note


class Command(BaseCommand):
    help = "Send on this day notifications"

    def handle(self, *args, **options):
        today = timezone.localdate()
        for user in User.objects.all():
            notes = Note.objects.filter(
                author=user,
                created_at__month=today.month,
                created_at__day=today.day,
            ).exclude(created_at__year=today.year)
            for note in notes:
                Notification.objects.create(
                    user=user,
                    type="on_this_day",
                    message=f'📅 On this day: You wrote "{note.title}"',
                )
        self.stdout.write(self.style.SUCCESS("On this day notifications sent."))
