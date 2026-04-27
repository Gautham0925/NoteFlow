from django.urls import path

from . import views

app_name = "notes"

urlpatterns = [
    path("", views.NoteListView.as_view(), name="list"),
    path("note/new/", views.NoteCreateView.as_view(), name="create"),
    path("note/<slug:slug>/", views.NoteDetailView.as_view(), name="detail"),
    path("note/<slug:slug>/edit/", views.NoteUpdateView.as_view(), name="edit"),
    path("note/<slug:slug>/delete/", views.NoteDeleteView.as_view(), name="delete"),
    path("category/<slug:slug>/", views.CategoryNotesView.as_view(), name="category"),
    path("knowledge-graph/", views.knowledge_graph_view, name="knowledge_graph"),
    path("api/knowledge-graph/", views.knowledge_graph_api, name="knowledge_graph_api"),
    path("api/stats/", views.stats_api, name="stats_api"),
    path("api/insights/", views.insights_api, name="insights_api"),
    path("news/feed-data/", views.news_feed_data, name="news_feed_data"),
    path("news/", views.news_feed_view, name="news_feed"),
    path("documents/<int:pk>/view/", views.document_view, name="document_view"),
    path("documents/<int:pk>/download/", views.document_download, name="document_download"),
]
