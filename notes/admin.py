from django.contrib import admin

from .models import (
    AuditLog,
    Badge,
    Category,
    DocumentDownload,
    Note,
    NoteDocument,
    NoteImage,
    NoteView,
    ScheduledNote,
    UserBadge,
)


admin.site.register(Category)
admin.site.register(Note)
admin.site.register(NoteImage)
admin.site.register(NoteDocument)
admin.site.register(NoteView)
admin.site.register(DocumentDownload)
admin.site.register(ScheduledNote)
admin.site.register(AuditLog)
admin.site.register(Badge)
admin.site.register(UserBadge)
