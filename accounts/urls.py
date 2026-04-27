from django.contrib.auth import views as auth_views
from django.urls import path

from . import views

app_name = "accounts"

urlpatterns = [
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("register/", views.register_view, name="register"),
    path("profile/", views.profile_view, name="profile"),
    path("profile/edit/", views.profile_edit_view, name="profile_edit"),
    path("sessions/", views.sessions_view, name="sessions"),
    path("sessions/revoke/<str:session_key>/", views.revoke_session_view, name="revoke_session"),
    path("audit-log/", views.audit_log_view, name="audit_log"),
    path("2fa/setup/", views.twofa_setup_view, name="twofa_setup"),
    path("2fa/verify/", views.twofa_verify_view, name="twofa_verify"),
    path("2fa/backup-codes/download/", views.download_backup_codes, name="download_backup_codes"),
    path("password/change/", auth_views.PasswordChangeView.as_view(template_name="registration/password_change_form.html"), name="password_change"),
    path("password/change/done/", auth_views.PasswordChangeDoneView.as_view(template_name="registration/password_change_done.html"), name="password_change_done"),
    path("password/reset/", auth_views.PasswordResetView.as_view(template_name="registration/password_reset_form.html"), name="password_reset"),
    path("password/reset/done/", auth_views.PasswordResetDoneView.as_view(template_name="registration/password_reset_done.html"), name="password_reset_done"),
    path("reset/<uidb64>/<token>/", auth_views.PasswordResetConfirmView.as_view(template_name="registration/password_reset_confirm.html"), name="password_reset_confirm"),
    path("reset/done/", auth_views.PasswordResetCompleteView.as_view(template_name="registration/password_reset_complete.html"), name="password_reset_complete"),
    path("notifications/mark-read/", views.mark_notifications_read, name="mark_notifications_read"),
]
