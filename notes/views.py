from datetime import datetime, timedelta
from itertools import combinations

import feedparser
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.core.cache import cache
from django.core.exceptions import PermissionDenied
from django.db.models import Count, Q
from django.http import FileResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse, reverse_lazy
from django.utils import timezone
from django.views.decorators.http import require_GET
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView
from ipware import get_client_ip

from .forms import NoteForm
from .models import Category, DocumentDownload, Note, NoteDocument, NoteImage, NoteView, ScheduledNote
from .services import create_audit_log, evaluate_badges


class NoteListView(LoginRequiredMixin, ListView):
    model = Note
    template_name = "notes/list.html"
    context_object_name = "notes"
    paginate_by = 18

    def get_queryset(self):
        qs = Note.objects.filter(author=self.request.user, is_published=True).select_related("category")
        q = self.request.GET.get("q")
        if q:
            qs = qs.filter(Q(title__icontains=q) | Q(body__icontains=q))
        return qs.order_by("-is_pinned", "-created_at")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        from accounts.models import WritingStreak

        today = timezone.localdate()
        user = self.request.user
        streak = WritingStreak.objects.filter(user=user).first()

        week_count = Note.objects.filter(author=user, created_at__date__gte=today - timedelta(days=7)).count()
        month_count = Note.objects.filter(author=user, created_at__date__gte=today - timedelta(days=30)).count()
        total_views = NoteView.objects.filter(note__author=user).count()

        most_viewed = (
            Note.objects.filter(author=user)
            .annotate(view_count=Count("views"))
            .order_by("-view_count", "-created_at")[:5]
        )
        on_this_day = Note.objects.filter(
            author=user,
            created_at__month=today.month,
            created_at__day=today.day,
        ).exclude(created_at__year=today.year)

        context.update(
            {
                "streak": streak,
                "week_count": week_count,
                "month_count": month_count,
                "total_views": total_views,
                "most_viewed": most_viewed,
                "on_this_day": on_this_day,
                "search_query": self.request.GET.get("q", ""),
            }
        )
        return context


class NoteDetailView(LoginRequiredMixin, DetailView):
    model = Note
    slug_field = "slug"
    template_name = "notes/detail.html"
    context_object_name = "note"

    def dispatch(self, request, *args, **kwargs):
        self.object = self.get_object()
        if self.object.author != request.user:
            raise PermissionDenied

        if self.object.is_protected and not request.session.get(f"note_{self.object.id}_unlocked"):
            if request.method == "POST":
                pin = request.POST.get("pin", "")
                from django.contrib.auth.hashers import check_password

                if check_password(pin, self.object.access_pin):
                    request.session[f"note_{self.object.id}_unlocked"] = True
                    return redirect("notes:detail", slug=self.object.slug)
                messages.error(request, "Invalid PIN.")
            return render(request, "notes/pin_gate.html", {"note": self.object})
        return super().dispatch(request, *args, **kwargs)

    def get(self, request, *args, **kwargs):
        response = super().get(request, *args, **kwargs)
        ip, _ = get_client_ip(request)
        now = timezone.now()
        if not NoteView.viewed_recently(self.object, request.user, ip or "", now):
            NoteView.objects.create(note=self.object, user=request.user, ip_address=ip or "")
        create_audit_log(request, "view", f"note:{self.object.slug}")
        return response

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        note = self.object
        related = Note.objects.filter(author=self.request.user, category=note.category).exclude(id=note.id)[:3]
        context["related_notes"] = related
        context["documents"] = note.documents.all()
        context["images"] = note.images.all().order_by("order")
        context["is_labs"] = note.category and note.category.slug == "labs-solving"
        context["ctf_tag_list"] = [x.strip() for x in (note.ctf_tags or "").split(",") if x.strip()]
        return context


class NoteCreateView(LoginRequiredMixin, CreateView):
    model = Note
    template_name = "notes/form.html"
    form_class = NoteForm

    def get_initial(self):
        initial = super().get_initial()
        if self.request.GET.get("title"):
            initial["title"] = self.request.GET.get("title")
            source_url = self.request.GET.get("source_url", "")
            initial["body"] = f"<p>Source: <a href=\"{source_url}\">{source_url}</a></p>" if source_url else ""
        return initial

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["subcategories"] = Category.objects.filter(parent__isnull=False).select_related("parent").order_by("name")
        return context

    def form_valid(self, form):
        form.instance.author = self.request.user
        response = super().form_valid(form)
        self._save_related_assets(self.object)
        self._handle_schedule(self.object)
        evaluate_badges(self.request.user)
        create_audit_log(self.request, "create", f"note:{self.object.slug}")
        messages.success(self.request, "Note saved.")
        return response

    def _save_related_assets(self, note):
        for idx, img in enumerate(self.request.FILES.getlist("screenshot_images")):
            caption = self.request.POST.getlist("screenshot_captions")
            text = caption[idx] if idx < len(caption) else ""
            NoteImage.objects.create(note=note, image=img, caption=text, order=idx)

        for idx, doc in enumerate(self.request.FILES.getlist("document_files")):
            captions = self.request.POST.getlist("document_captions")
            caption = captions[idx] if idx < len(captions) else ""
            ext = doc.name.rsplit(".", 1)[-1].lower() if "." in doc.name else ""
            NoteDocument.objects.create(
                note=note,
                file=doc,
                original_name=doc.name,
                file_size=doc.size,
                file_type=ext,
                caption=caption,
            )

    def _handle_schedule(self, note):
        if self.request.POST.get("schedule_publish"):
            dt = self.request.POST.get("publish_at")
            if dt:
                parsed = datetime.fromisoformat(dt)
                aware = timezone.make_aware(parsed) if timezone.is_naive(parsed) else parsed
                note.is_published = False
                note.save(update_fields=["is_published"])
                ScheduledNote.objects.update_or_create(note=note, defaults={"publish_at": aware, "published": False})

    def get_success_url(self):
        return reverse("notes:detail", kwargs={"slug": self.object.slug})


class NoteUpdateView(LoginRequiredMixin, UserPassesTestMixin, UpdateView):
    model = Note
    slug_field = "slug"
    template_name = "notes/form.html"
    form_class = NoteForm

    def test_func(self):
        return self.get_object().author == self.request.user

    def form_valid(self, form):
        response = super().form_valid(form)
        self._save_related_assets(self.object)
        self._handle_schedule(self.object)
        evaluate_badges(self.request.user)
        create_audit_log(self.request, "edit", f"note:{self.object.slug}")
        messages.success(self.request, "Note updated.")
        return response

    def get_initial(self):
        initial = super().get_initial()
        if self.object.category and self.object.category.parent:
            initial["main_category"] = self.object.category.parent.slug
        return initial

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["subcategories"] = Category.objects.filter(parent__isnull=False).select_related("parent").order_by("name")
        return context

    def _save_related_assets(self, note):
        for idx, img in enumerate(self.request.FILES.getlist("screenshot_images")):
            caption = self.request.POST.getlist("screenshot_captions")
            text = caption[idx] if idx < len(caption) else ""
            NoteImage.objects.create(note=note, image=img, caption=text, order=note.images.count() + idx)

        for idx, doc in enumerate(self.request.FILES.getlist("document_files")):
            captions = self.request.POST.getlist("document_captions")
            caption = captions[idx] if idx < len(captions) else ""
            ext = doc.name.rsplit(".", 1)[-1].lower() if "." in doc.name else ""
            NoteDocument.objects.create(
                note=note,
                file=doc,
                original_name=doc.name,
                file_size=doc.size,
                file_type=ext,
                caption=caption,
            )

    def _handle_schedule(self, note):
        if self.request.POST.get("schedule_publish"):
            dt = self.request.POST.get("publish_at")
            if dt:
                parsed = datetime.fromisoformat(dt)
                aware = timezone.make_aware(parsed) if timezone.is_naive(parsed) else parsed
                note.is_published = False
                note.save(update_fields=["is_published"])
                ScheduledNote.objects.update_or_create(note=note, defaults={"publish_at": aware, "published": False})
        else:
            ScheduledNote.objects.filter(note=note, published=False).delete()

    def get_success_url(self):
        return reverse("notes:detail", kwargs={"slug": self.object.slug})


class NoteDeleteView(LoginRequiredMixin, UserPassesTestMixin, DeleteView):
    model = Note
    slug_field = "slug"
    template_name = "notes/delete_confirm.html"
    success_url = reverse_lazy("notes:list")

    def test_func(self):
        return self.get_object().author == self.request.user

    def form_valid(self, form):
        create_audit_log(self.request, "delete", f"note:{self.get_object().slug}")
        messages.success(self.request, "Note deleted.")
        return super().form_valid(form)


class CategoryNotesView(LoginRequiredMixin, ListView):
    model = Note
    context_object_name = "notes"
    template_name = "notes/category.html"

    def get_queryset(self):
        self.category = get_object_or_404(Category, slug=self.kwargs["slug"])
        categories = [self.category]
        categories.extend(self.category.children.all())
        return Note.objects.filter(author=self.request.user, category__in=categories).order_by("-is_pinned", "-created_at")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["category"] = self.category
        if self.category.slug == "labs-solving":
            labs_qs = Note.objects.filter(author=self.request.user, category=self.category)
            solved = labs_qs.filter(ctf_status="Solved").count()
            in_progress = labs_qs.filter(ctf_status="In Progress").count()
            unsolved = labs_qs.filter(ctf_status="Unsolved").count()
            platform_counts = labs_qs.values("ctf_platform").annotate(c=Count("id"))
            context["labs_stats"] = {
                "total": labs_qs.count(),
                "solved": solved,
                "in_progress": in_progress,
                "unsolved": unsolved,
                "platform_counts": platform_counts,
            }
        return context


@login_required
def document_view(request, pk):
    document = get_object_or_404(NoteDocument, pk=pk)
    if document.note.author != request.user:
        raise PermissionDenied
    create_audit_log(request, "view", f"document:{document.id}")
    return FileResponse(document.file.open("rb"), as_attachment=False, filename=document.original_name)


@login_required
def document_download(request, pk):
    document = get_object_or_404(NoteDocument, pk=pk)
    if document.note.author != request.user:
        raise PermissionDenied
    DocumentDownload.objects.create(document=document, user=request.user)
    create_audit_log(request, "download", f"document:{document.id}")
    return FileResponse(document.file.open("rb"), as_attachment=True, filename=document.original_name)


@login_required
@require_GET
def knowledge_graph_api(request):
    notes = list(
        Note.objects.filter(author=request.user)
        .annotate(view_count=Count("views"))
        .values("id", "title", "slug", "category__slug", "category__color", "ctf_tags", "view_count")
    )

    nodes = []
    for n in notes:
        nodes.append(
            {
                "id": n["id"],
                "title": n["title"],
                "slug": n["slug"],
                "category": n["category__slug"] or "uncategorized",
                "color": n["category__color"] or "#E94560",
                "view_count": n["view_count"],
            }
        )

    tags = {n["id"]: {x.strip().lower() for x in (n["ctf_tags"] or "").split(",") if x.strip()} for n in notes}
    category = {n["id"]: n["category__slug"] for n in notes}

    links = []
    for a, b in combinations([n["id"] for n in notes], 2):
        if category.get(a) and category.get(a) == category.get(b):
            links.append({"source": a, "target": b, "type": "same_category"})
        elif tags[a].intersection(tags[b]):
            links.append({"source": a, "target": b, "type": "shared_tags"})

    return JsonResponse({"nodes": nodes, "links": links})


@login_required
def knowledge_graph_view(request):
    return render(request, "knowledge_graph.html")


@login_required
def news_feed_view(request):
    tab = request.GET.get("tab", "all")
    cache_key = f"news_feed_{tab}"
    items = cache.get(cache_key)

    feeds = {
        "technology": [
            "https://feeds.feedburner.com/oreilly/radar",
            "https://hnrss.org/frontpage",
        ],
        "cybersecurity": [
            "https://krebsonsecurity.com/feed/",
            "https://isc.sans.edu/rssfeed_full.xml",
        ],
        "global-news": [
            "https://feeds.reuters.com/reuters/topNews",
        ],
    }

    if items is None:
        items = []
        selected = feeds
        if tab in feeds:
            selected = {tab: feeds[tab]}
        for name, urls in selected.items():
            for url in urls:
                parsed = feedparser.parse(url)
                for entry in parsed.entries[:10]:
                    items.append(
                        {
                            "source": name.replace("-", " ").title(),
                            "title": entry.get("title", "Untitled"),
                            "link": entry.get("link", "#"),
                            "published": entry.get("published", ""),
                            "summary": entry.get("summary", ""),
                        }
                    )
        cache.set(cache_key, items, timeout=60 * 30)

    if not items:
        messages.error(request, "Unable to load feed. Try again later.")

    return render(request, "news/feed.html", {"items": items, "tab": tab})
