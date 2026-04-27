import base64
import csv
from io import BytesIO

import qrcode
from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.sessions.models import Session
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST
from django_otp.plugins.otp_static.models import StaticDevice, StaticToken
from django_otp.plugins.otp_totp.models import TOTPDevice
from django_ratelimit.decorators import ratelimit
from django_ratelimit.exceptions import Ratelimited
from ipware import get_client_ip
from user_agents import parse as parse_user_agent

from notes.models import AuditLog, Note, NoteDocument, UserBadge

from .forms import LoginForm, OTPVerifyForm, ProfileEditForm, RegisterForm
from .models import Notification, User, WritingStreak


def register_view(request):
    if request.method == "POST":
        form = RegisterForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Account created. Please sign in.")
            return redirect("accounts:login")
    else:
        form = RegisterForm()
    return render(request, "accounts/register.html", {"form": form})


@ratelimit(key="ip", rate="5/m", block=True)
def _login_submit(request):
    form = LoginForm(request.POST)
    if form.is_valid():
        user = form.cleaned_data["user"]
        remember_me = form.cleaned_data.get("remember_me", False)

        has_2fa = user.totpdevice_set.filter(confirmed=True).exists()
        if has_2fa:
            request.session["pending_2fa_user_id"] = user.id
            request.session["pending_2fa_remember"] = remember_me
            return redirect("accounts:twofa_verify")

        login(request, user)
        if not remember_me:
            request.session.set_expiry(0)

        ip, _ = get_client_ip(request)
        request.session["ip_address"] = ip or ""
        request.session["device_user_agent"] = request.META.get("HTTP_USER_AGENT", "")
        return redirect("/")
    return render(request, "accounts/login.html", {"form": form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect("/")
    if request.method == "POST":
        try:
            return _login_submit(request)
        except Ratelimited:
            messages.error(request, "Too many attempts. Wait 60s.")
    form = LoginForm()
    return render(request, "accounts/login.html", {"form": form})


@login_required
def logout_view(request):
    logout(request)
    return redirect("accounts:login")


@login_required
def profile_view(request):
    user = request.user
    streak = WritingStreak.objects.filter(user=user).first()
    notes = Note.objects.filter(author=user).order_by("-created_at")[:6]
    docs_uploaded = NoteDocument.objects.filter(note__author=user).count()
    earned = UserBadge.objects.filter(user=user).select_related("badge")
    earned_badge_ids = {x.badge_id for x in earned}

    from notes.models import Badge

    locked = Badge.objects.exclude(id__in=earned_badge_ids)
    context = {
        "notes_count": user.notes.count(),
        "docs_uploaded": docs_uploaded,
        "streak": streak,
        "notes": notes,
        "earned_badges": earned,
        "locked_badges": locked,
    }
    return render(request, "accounts/profile.html", context)


@login_required
def profile_edit_view(request):
    if request.method == "POST":
        form = ProfileEditForm(request.POST, request.FILES, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "Profile updated.")
            return redirect("accounts:profile")
    else:
        form = ProfileEditForm(instance=request.user)
    return render(request, "accounts/profile_edit.html", {"form": form})


@login_required
def sessions_view(request):
    sessions = []
    all_sessions = Session.objects.filter(expire_date__gte=timezone.now())
    current_key = request.session.session_key

    for s in all_sessions:
        data = s.get_decoded()
        if str(data.get("_auth_user_id")) == str(request.user.id):
            ua = parse_user_agent(data.get("device_user_agent", ""))
            device = "Mobile" if ua.is_mobile else "Desktop"
            browser = ua.browser.family or "Unknown"
            sessions.append(
                {
                    "session_key": s.session_key,
                    "device": device,
                    "browser": browser,
                    "ip_address": data.get("ip_address", ""),
                    "last_active": s.expire_date,
                    "current": s.session_key == current_key,
                }
            )

    if request.method == "POST" and request.POST.get("revoke_all") == "1":
        keys_to_delete = []
        for s in all_sessions:
            if s.session_key == current_key:
                continue
            data = s.get_decoded()
            if str(data.get("_auth_user_id")) == str(request.user.id):
                keys_to_delete.append(s.session_key)
        Session.objects.filter(session_key__in=keys_to_delete).delete()
        messages.success(request, "All other sessions revoked.")
        return redirect("accounts:sessions")

    return render(request, "accounts/sessions.html", {"sessions": sessions})


@login_required
def revoke_session_view(request, session_key):
    if request.method == "POST":
        session_obj = Session.objects.filter(session_key=session_key).first()
        if session_obj:
            data = session_obj.get_decoded()
            if str(data.get("_auth_user_id")) == str(request.user.id):
                session_obj.delete()
                messages.success(request, "Session revoked.")
    return redirect("accounts:sessions")


@login_required
def audit_log_view(request):
    logs = AuditLog.objects.filter(user=request.user)
    action = request.GET.get("action")
    start = request.GET.get("start")
    end = request.GET.get("end")

    if action:
        logs = logs.filter(action=action)
    if start:
        logs = logs.filter(timestamp__date__gte=start)
    if end:
        logs = logs.filter(timestamp__date__lte=end)

    if request.GET.get("export") == "csv":
        response = HttpResponse(content_type="text/csv")
        response["Content-Disposition"] = "attachment; filename=audit_log.csv"
        writer = csv.writer(response)
        writer.writerow(["Timestamp", "Action", "Target", "IP"])
        for row in logs[:5000]:
            writer.writerow([row.timestamp, row.action, row.target, row.ip_address])
        return response

    from django.core.paginator import Paginator

    paginator = Paginator(logs, 50)
    page_obj = paginator.get_page(request.GET.get("page"))
    return render(request, "accounts/audit_log.html", {"page_obj": page_obj})


@login_required
def twofa_setup_view(request):
    step = int(request.GET.get("step", 1))
    device, _ = TOTPDevice.objects.get_or_create(user=request.user, name="default", defaults={"confirmed": False})

    if request.method == "POST":
        if step == 1:
            return redirect("/accounts/2fa/setup/?step=2")
        if step == 2:
            token = request.POST.get("token", "")
            if device.verify_token(token):
                device.confirmed = True
                device.save()
                static_device, _ = StaticDevice.objects.get_or_create(user=request.user, name="backup")
                StaticToken.objects.filter(device=static_device).delete()
                codes = []
                for _ in range(8):
                    code = User.objects.make_random_password(length=10)
                    StaticToken.objects.create(device=static_device, token=code)
                    codes.append(code)
                request.session["backup_codes"] = codes
                return redirect("/accounts/2fa/setup/?step=3")
            messages.error(request, "Invalid code. Try again.")
        if step == 3:
            messages.success(request, "Two-factor authentication enabled.")
            return redirect("accounts:profile")

    qr = qrcode.make(device.config_url)
    buffer = BytesIO()
    qr.save(buffer, format="PNG")
    encoded = base64.b64encode(buffer.getvalue()).decode()

    context = {
        "step": step,
        "qr_base64": encoded,
        "secret_key": device.bin_key.hex()[:32],
        "backup_codes": request.session.get("backup_codes", []),
    }
    return render(request, "accounts/2fa_setup.html", context)


def twofa_verify_view(request):
    pending_user_id = request.session.get("pending_2fa_user_id")
    if not pending_user_id:
        return redirect("accounts:login")
    user = get_object_or_404(User, id=pending_user_id)

    if request.method == "POST":
        token = request.POST.get("token", "").strip()
        valid = any(d.verify_token(token) for d in user.totpdevice_set.filter(confirmed=True))
        if not valid:
            static_device = StaticDevice.objects.filter(user=user).first()
            if static_device:
                static_token = StaticToken.objects.filter(device=static_device, token=token).first()
                if static_token:
                    valid = True
                    static_token.delete()

        if valid:
            login(request, user)
            if not request.session.get("pending_2fa_remember"):
                request.session.set_expiry(0)
            request.session.pop("pending_2fa_user_id", None)
            request.session.pop("pending_2fa_remember", None)
            ip, _ = get_client_ip(request)
            request.session["ip_address"] = ip or ""
            request.session["device_user_agent"] = request.META.get("HTTP_USER_AGENT", "")
            return redirect("/")

        messages.error(request, "Invalid OTP or backup code.")

    return render(request, "accounts/2fa_verify.html", {"form": OTPVerifyForm()})


@login_required
@require_POST
def mark_notifications_read(request):
    Notification.objects.filter(user=request.user, is_read=False).update(is_read=True)
    return JsonResponse({"status": "ok"})


@login_required
def download_backup_codes(request):
    codes = request.session.get("backup_codes", [])
    response = HttpResponse(content_type="text/plain")
    response["Content-Disposition"] = "attachment; filename=noteflow-backup-codes.txt"
    response.write("\n".join(codes))
    return response
