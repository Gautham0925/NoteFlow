from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import Note
from .services import evaluate_badges, update_writing_streak


@receiver(post_save, sender=Note)
def note_post_save(sender, instance, created, **kwargs):
    if created:
        update_writing_streak(instance.author)
        evaluate_badges(instance.author)
