from django.db.models import Count

from .models import Category


def sidebar_categories(request):
    roots = Category.objects.filter(parent__isnull=True).annotate(note_count=Count("notes")).order_by("name")
    tree = []
    for root in roots:
        children = root.children.all().annotate(note_count=Count("notes")).order_by("name")
        total = root.note_count + sum(child.note_count for child in children)
        tree.append({"root": root, "children": children, "total": total})
    return {"sidebar_categories": tree}
