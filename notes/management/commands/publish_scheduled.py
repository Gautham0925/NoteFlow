from django.core.management.base import BaseCommand
from django.utils import timezone

from accounts.models import Notification
from notes.models import ScheduledNote


class Command(BaseCommand):
    help = "Publish scheduled notes"

    def handle(self, *args, **options):
        now = timezone.now()
        scheduled = ScheduledNote.objects.select_related("note", "note__author").filter(publish_at__lte=now, published=False)
        for item in scheduled:
            item.note.is_published = True
            item.note.save(update_fields=["is_published"])
            item.published = True
            item.save(update_fields=["published"])
            Notification.objects.create(
                user=item.note.author,
                type="published",
                message=f'Your note "{item.note.title}" is now live!',
            )
        self.stdout.write(self.style.SUCCESS("Scheduled notes processed."))
