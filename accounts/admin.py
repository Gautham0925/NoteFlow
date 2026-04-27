from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import Notification, NotificationPreference, User, WritingStreak


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (("Profile", {"fields": ("avatar", "bio", "created_at")}),)
    readonly_fields = ("created_at",)


admin.site.register(Notification)
admin.site.register(NotificationPreference)
admin.site.register(WritingStreak)
