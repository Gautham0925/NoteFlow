from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    avatar = models.ImageField(upload_to="avatars/", blank=True, null=True)
    bio = models.TextField(max_length=300, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)


class NotificationPreference(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    daily_reminder = models.BooleanField(default=True)
    reminder_time = models.TimeField(blank=True, null=True)
    streak_alert = models.BooleanField(default=True)
    on_this_day = models.BooleanField(default=True)


class Notification(models.Model):
    TYPE_CHOICES = [
        ("streak", "Streak"),
        ("reminder", "Reminder"),
        ("on_this_day", "On This Day"),
        ("published", "Published"),
        ("badge", "Badge"),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE)
    type = models.CharField(max_length=30, choices=TYPE_CHOICES)
    message = models.TextField()
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]


class WritingStreak(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    current_streak = models.PositiveIntegerField(default=0)
    longest_streak = models.PositiveIntegerField(default=0)
    last_written = models.DateField(blank=True, null=True)
    streak_at_risk = models.BooleanField(default=False)
