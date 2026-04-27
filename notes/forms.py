from django import forms
from django.contrib.auth.hashers import make_password
from django.core.exceptions import ValidationError

from .models import Category, Note


class MultipleFileInput(forms.ClearableFileInput):
    allow_multiple_selected = True


class NoteForm(forms.ModelForm):
    main_category = forms.ChoiceField(required=False)
    screenshot_images = forms.FileField(required=False, widget=MultipleFileInput())
    document_files = forms.FileField(required=False, widget=MultipleFileInput())
    schedule_publish = forms.BooleanField(required=False)
    publish_at = forms.DateTimeField(required=False, widget=forms.DateTimeInput(attrs={"type": "datetime-local"}))

    class Meta:
        model = Note
        fields = [
            "title",
            "body",
            "category",
            "cover_image",
            "is_protected",
            "access_pin",
            "is_published",
            "is_pinned",
            "ctf_platform",
            "ctf_difficulty",
            "ctf_status",
            "ctf_flag",
            "ctf_tags",
        ]
        widgets = {
            "access_pin": forms.PasswordInput(render_value=True),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        roots = Category.objects.filter(parent__isnull=True).order_by("name")
        self.fields["main_category"].choices = [("", "Select main category")] + [(c.slug, c.name) for c in roots]
        self.fields["category"].queryset = Category.objects.filter(parent__isnull=False).order_by("name")
        self.fields["category"].required = False
        self.fields["is_published"].required = False
        self.fields["is_pinned"].required = False

    def clean_access_pin(self):
        pin = self.cleaned_data.get("access_pin", "")
        is_protected = self.cleaned_data.get("is_protected")
        if is_protected:
            if not pin or not pin.isdigit() or len(pin) < 4 or len(pin) > 6:
                raise ValidationError("PIN must be 4-6 digits.")
            return make_password(pin)
        return ""

    def clean_document_files(self):
        files = self.files.getlist("document_files")
        allowed = {"pdf", "doc", "docx", "txt"}
        for f in files:
            ext = f.name.rsplit(".", 1)[-1].lower() if "." in f.name else ""
            if ext not in allowed:
                raise ValidationError("Only pdf/doc/docx/txt files are allowed.")
            if f.size > 20 * 1024 * 1024:
                raise ValidationError("Each file must be <= 20MB.")
        return files
