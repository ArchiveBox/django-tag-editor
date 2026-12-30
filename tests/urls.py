import json

from django import forms
from django.contrib.auth.models import Permission
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import path
from django.views.decorators.http import require_POST
from taggit.models import Tag, TaggedItem

from django_tag_editor.widgets import InlineTagEditorWidget, TagEditorWidget


class TagForm(forms.Form):
    tags = forms.CharField(required=False, widget=TagEditorWidget())


def edit(request):
    permission = Permission.objects.get(codename="delete_user")
    tags = TaggedItem.tags_for(Permission, permission)
    form = TagForm(request.POST or None, initial={"tags": tags})
    if form.is_valid():
        links = TaggedItem.objects.filter(**TaggedItem.lookup_kwargs(permission))
        names = form.cleaned_data["tags"].split(",")
        links.exclude(tag__name__in=names).delete()
        for name in filter(None, names):
            tag, _ = Tag.objects.get_or_create(name=name)
            links.get_or_create(tag=tag, **TaggedItem.lookup_kwargs(permission))
        return redirect("/permissions/")
    return render(request, "tags.html", {"form": form, "permission": permission})


def permissions(request):
    rows = []
    items = Permission.objects.filter(content_type__model="user").order_by("pk")
    if tag_id := request.GET.get("tag"):
        links = TaggedItem.objects.filter(content_type__model="permission", tag_id=tag_id)
        items = items.filter(pk__in=links.values("object_id"))
    media = forms.Media()
    for item in items:
        tags = TaggedItem.tags_for(Permission, item)
        widget = InlineTagEditorWidget(
            object_id=item.pk,
            editable=item.codename != "delete_user",
            tag_url="?tag=",
            add_url=f"/permissions/{item.pk}/add/",
            remove_url=f"/permissions/{item.pk}/remove/",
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
    item = get_object_or_404(Permission.objects.exclude(codename="delete_user"), pk=pk)
    data = json.loads(request.body)
    if action == "add":
        tag, _ = Tag.objects.get_or_create(name=data["tag_name"])
        TaggedItem.objects.get_or_create(tag=tag, **TaggedItem.lookup_kwargs(item))
        return JsonResponse({"success": True, "tag_id": tag.pk, "tag_name": tag.name})
    TaggedItem.objects.filter(tag_id=data["tag_id"], **TaggedItem.lookup_kwargs(item)).delete()
    return JsonResponse({"success": True})


urlpatterns = [
    path("", edit),
    path("permissions/", permissions),
    path("tags/", suggestions),
    path("permissions/<int:pk>/<str:action>/", update),
]
