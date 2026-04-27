from datetime import timedelta

from ckeditor.fields import RichTextField
from django.conf import settings
from django.db import models
from django.utils.text import slugify


class Category(models.Model):
    MAIN_TYPE_CHOICES = [
        ("technology", "Technology"),
        ("cybersecurity", "Cybersecurity"),
        ("educational", "Educational"),
        ("global-news", "Global News"),
        ("science-research", "Science & Research"),
        ("finance-markets", "Finance & Markets"),
        ("health-wellness", "Health & Wellness"),
        ("personal-journal", "Personal Journal"),
    ]

    name = models.CharField(max_length=120)
    slug = models.SlugField(unique=True)
    parent = models.ForeignKey("self", blank=True, null=True, on_delete=models.CASCADE, related_name="children")
    main_type = models.CharField(max_length=40, choices=MAIN_TYPE_CHOICES)
    icon = models.CharField(max_length=4, blank=True)
    color = models.CharField(max_length=7, default="#E94560")
    description = models.TextField(blank=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Note(models.Model):
    CTF_PLATFORM_CHOICES = [
        ("HTB", "HTB"),
        ("THM", "THM"),
        ("PicoCTF", "PicoCTF"),
        ("Other", "Other"),
    ]
    CTF_DIFFICULTY_CHOICES = [
        ("Easy", "Easy"),
        ("Medium", "Medium"),
        ("Hard", "Hard"),
        ("Insane", "Insane"),
    ]
    CTF_STATUS_CHOICES = [
        ("In Progress", "In Progress"),
        ("Solved", "Solved"),
        ("Unsolved", "Unsolved"),
    ]

    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notes")
    title = models.CharField(max_length=220)
    slug = models.SlugField(unique=True, blank=True)
    body = RichTextField()
    category = models.ForeignKey(Category, blank=True, null=True, on_delete=models.SET_NULL, related_name="notes")
    cover_image = models.ImageField(upload_to="covers/", blank=True, null=True)
    is_protected = models.BooleanField(default=False)
    access_pin = models.CharField(max_length=128, blank=True)
    is_published = models.BooleanField(default=True)
    is_pinned = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    ctf_platform = models.CharField(max_length=20, choices=CTF_PLATFORM_CHOICES, blank=True)
    ctf_difficulty = models.CharField(max_length=20, choices=CTF_DIFFICULTY_CHOICES, blank=True)
    ctf_status = models.CharField(max_length=20, choices=CTF_STATUS_CHOICES, blank=True)
    ctf_flag = models.CharField(max_length=120, blank=True)
    ctf_tags = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ["-is_pinned", "-created_at"]

    def __str__(self):
        return self.title

    @property
    def reading_time(self):
        words = len((self.body or "").split())
        return max(1, words // 200)

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.title)[:50] or "note"
            slug = base_slug
            idx = 1
            while Note.objects.exclude(pk=self.pk).filter(slug=slug).exists():
                slug = f"{base_slug}-{idx}"
                idx += 1
            self.slug = slug
        super().save(*args, **kwargs)


class NoteImage(models.Model):
    note = models.ForeignKey(Note, on_delete=models.CASCADE, related_name="images")
    image = models.ImageField(upload_to="screenshots/")
    caption = models.CharField(max_length=220, blank=True)
    order = models.PositiveIntegerField(default=0)


class NoteDocument(models.Model):
    note = models.ForeignKey(Note, on_delete=models.CASCADE, related_name="documents")
    file = models.FileField(upload_to="documents/")
    original_name = models.CharField(max_length=255)
    file_size = models.PositiveIntegerField(default=0)
    file_type = models.CharField(max_length=20)
    caption = models.CharField(max_length=220, blank=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def get_file_icon(self):
        mapping = {
            "pdf": "file-text",
            "doc": "file-text",
            "docx": "file-text",
            "txt": "paperclip",
        }
        return mapping.get(self.file_type.lower(), "paperclip")

    def get_size_display(self):
        if self.file_size >= 1024 * 1024:
            return f"{self.file_size / (1024 * 1024):.1f} MB"
        return f"{self.file_size / 1024:.0f} KB"


class NoteView(models.Model):
    note = models.ForeignKey(Note, on_delete=models.CASCADE, related_name="views")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, blank=True, null=True, on_delete=models.SET_NULL)
    ip_address = models.CharField(max_length=64, blank=True)
    viewed_at = models.DateTimeField(auto_now_add=True)

    @classmethod
    def viewed_recently(cls, note, user, ip, now):
        qs = cls.objects.filter(note=note, viewed_at__gte=now - timedelta(hours=1))
        if user and user.is_authenticated:
            return qs.filter(user=user).exists()
        return qs.filter(ip_address=ip).exists()


class DocumentDownload(models.Model):
    document = models.ForeignKey(NoteDocument, on_delete=models.CASCADE, related_name="downloads")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, blank=True, null=True, on_delete=models.SET_NULL)
    downloaded_at = models.DateTimeField(auto_now_add=True)


class ScheduledNote(models.Model):
    note = models.OneToOneField(Note, on_delete=models.CASCADE, related_name="scheduled")
    publish_at = models.DateTimeField()
    published = models.BooleanField(default=False)


class AuditLog(models.Model):
    ACTION_CHOICES = [
        ("view", "View"),
        ("create", "Create"),
        ("edit", "Edit"),
        ("delete", "Delete"),
        ("download", "Download"),
        ("login", "Login"),
        ("logout", "Logout"),
    ]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, blank=True, null=True, on_delete=models.SET_NULL)
    action = models.CharField(max_length=20, choices=ACTION_CHOICES)
    target = models.CharField(max_length=255)
    ip_address = models.CharField(max_length=64, blank=True)
    timestamp = models.DateTimeField(auto_now_add=True)
    metadata = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ["-timestamp"]


class Badge(models.Model):
    name = models.CharField(max_length=120)
    icon = models.CharField(max_length=4)
    description = models.CharField(max_length=255)
    condition = models.CharField(max_length=120)

    def __str__(self):
        return self.name


class UserBadge(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="badges")
    badge = models.ForeignKey(Badge, on_delete=models.CASCADE)
    earned_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("user", "badge")
