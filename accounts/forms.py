from django import forms
from django.contrib.auth import authenticate
from django.contrib.auth.forms import PasswordChangeForm
from django.core.exceptions import ValidationError

from .models import User


class RegisterForm(forms.ModelForm):
    full_name = forms.CharField(max_length=150)
    password1 = forms.CharField(widget=forms.PasswordInput)
    password2 = forms.CharField(widget=forms.PasswordInput)

    class Meta:
        model = User
        fields = ["full_name", "email", "username", "password1", "password2"]

    def clean_email(self):
        email = self.cleaned_data["email"].lower()
        if User.objects.filter(email=email).exists():
            raise ValidationError("Email already in use.")
        return email

    def clean(self):
        cleaned = super().clean()
        if cleaned.get("password1") != cleaned.get("password2"):
            self.add_error("password2", "Passwords must match.")
        return cleaned

    def save(self, commit=True):
        user = super().save(commit=False)
        full_name = self.cleaned_data["full_name"].strip()
        first, _, last = full_name.partition(" ")
        user.first_name = first
        user.last_name = last
        user.email = self.cleaned_data["email"].lower()
        user.set_password(self.cleaned_data["password1"])
        if commit:
            user.save()
        return user


class LoginForm(forms.Form):
    username_or_email = forms.CharField(label="Username or Email")
    password = forms.CharField(widget=forms.PasswordInput)
    remember_me = forms.BooleanField(required=False)

    def clean(self):
        cleaned = super().clean()
        value = cleaned.get("username_or_email")
        password = cleaned.get("password")
        if not value or not password:
            return cleaned

        user = None
        if "@" in value:
            try:
                user_obj = User.objects.get(email__iexact=value)
                user = authenticate(username=user_obj.username, password=password)
            except User.DoesNotExist:
                user = None
        else:
            user = authenticate(username=value, password=password)

        if user is None:
            raise ValidationError("Invalid credentials.")
        cleaned["user"] = user
        return cleaned


class ProfileEditForm(forms.ModelForm):
    full_name = forms.CharField(max_length=150, required=False)

    class Meta:
        model = User
        fields = ["full_name", "username", "email", "bio", "avatar"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["full_name"].initial = f"{self.instance.first_name} {self.instance.last_name}".strip()

    def save(self, commit=True):
        user = super().save(commit=False)
        full_name = self.cleaned_data.get("full_name", "").strip()
        first, _, last = full_name.partition(" ")
        user.first_name = first
        user.last_name = last
        if commit:
            user.save()
        return user


class OTPVerifyForm(forms.Form):
    token = forms.CharField(max_length=12, min_length=6)


class BackupCodeForm(forms.Form):
    code = forms.CharField(max_length=32)


class CustomPasswordChangeForm(PasswordChangeForm):
    pass
