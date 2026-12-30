import json

from django import forms
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import path
from django.views.decorators.http import require_POST
from projects.models import Project
from taggit.models import Tag, TaggedItem

from django_tag_editor.widgets import InlineTagEditorWidget, TagEditorWidget


class TagForm(forms.Form):
    tags = forms.CharField(required=False, widget=TagEditorWidget())


def edit(request):
    project = Project.objects.get(name="Django")
    tags = TaggedItem.tags_for(Project, project)
    form = TagForm(request.POST or None, initial={"tags": tags})
    if form.is_valid():
        links = TaggedItem.objects.filter(**TaggedItem.lookup_kwargs(project))
        names = form.cleaned_data["tags"].split(",")
        links.exclude(tag__name__in=names).delete()
        for name in filter(None, names):
            tag, _ = Tag.objects.get_or_create(name=name)
            links.get_or_create(tag=tag, **TaggedItem.lookup_kwargs(project))
        return redirect("/projects/")
    return render(request, "tags.html", {"form": form, "project": project})


def projects(request):
    rows = []
    items = Project.objects.all().order_by("pk")
    if tag_id := request.GET.get("tag"):
        links = TaggedItem.objects.filter(content_type__model="project", tag_id=tag_id)
        items = items.filter(pk__in=links.values("object_id"))
    media = forms.Media()
    for item in items:
        tags = TaggedItem.tags_for(Project, item)
        widget = InlineTagEditorWidget(
            object_id=item.pk,
            editable=item.name != "Django",
            tag_url="?tag=",
            add_url=f"/projects/{item.pk}/add/",
            remove_url=f"/projects/{item.pk}/remove/",
            autocomplete_url="/tags/",
        )
        media = widget.media
        rows.append((item, widget.render("tags", tags)))
    return render(request, "tags.html", {"rows": rows, "media": media})


def suggestions(request):
    tags = Tag.objects.filter(name__icontains=request.GET["q"]).values("id", "name")[:10]
    return JsonResponse({"choices": list(tags)})


@require_POST
def update(request, pk, action):
    item = get_object_or_404(Project.objects.exclude(name="Django"), pk=pk)
    data = json.loads(request.body)
    if action == "add":
        tag, _ = Tag.objects.get_or_create(name=data["tag_name"])
        TaggedItem.objects.get_or_create(tag=tag, **TaggedItem.lookup_kwargs(item))
        return JsonResponse({"success": True, "tag_id": tag.pk, "tag_name": tag.name})
    TaggedItem.objects.filter(tag_id=data["tag_id"], **TaggedItem.lookup_kwargs(item)).delete()
    return JsonResponse({"success": True})


urlpatterns = [
    path("", edit),
    path("projects/", projects),
    path("tags/", suggestions),
    path("projects/<int:pk>/<str:action>/", update),
]
