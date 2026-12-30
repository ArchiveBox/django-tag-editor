# django-tag-editor

[![Tests](https://github.com/ArchiveBox/django-tag-editor/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/ArchiveBox/django-tag-editor/actions/workflows/tests.yml)
![Django 5.2+](https://img.shields.io/badge/Django-5.2%2B-0C4B33?logo=django&logoColor=white)
![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-306998?logo=python&logoColor=white)

🏷️ A tag is a label you can attach to several records. Suppose you’re reviewing which actions people can take on user accounts. You can tag both “Can add user” and “Can delete user” with `authentication`, then click that tag to see those permissions together.

A comma-separated text box works for a few labels. When you edit a whole table, it helps to see each label separately and remove one with a click.

Each tag keeps its color across forms and table rows. Related words share a hue from the [bundled palette](django_tag_editor/static/django_tag_editor/tag-color-hues.js). Other tags get a color from their name.

![Adding tags to a Django permission](docs/images/tags.png)

```sh
uv add git+https://github.com/ArchiveBox/django-tag-editor.git
```

```mermaid
flowchart LR
    A["Tag name"] --> B["Stable color"]
    B --> C["Form field"]
    B --> D["Inline editor"]
```

In a Django web project, add `"django_tag_editor"` to the `INSTALLED_APPS` list in `settings.py`. A Django field handles submitted data. Its **widget** controls how people edit that data in the browser.

```python
from django import forms
from django_tag_editor.widgets import TagEditorWidget


class TagForm(forms.Form):
    tags = forms.CharField(required=False, widget=TagEditorWidget())
```

Pass a `TagForm()` instance to your [page template](tests/templates/tags.html) as `form`. Include `{{ form.media }}` to load the styles and scripts, then `{{ form.tags }}` to show the editor.

Press Enter, Space or comma to add a tag. Backspace in the empty input removes the last tag. After `form.is_valid()` succeeds, your code can save `form.cleaned_data["tags"]` as comma-separated text or split it into individual names.

![Editing tags inline alongside a read-only row](docs/images/inline.png)

For immediate saves, render an `InlineTagEditorWidget` per row. Here `permission.pk` is the row’s database ID and `tags` holds its existing tag objects. Include `{{ widget.media }}` and Django’s request protection token, `{% csrf_token %}`, once per page.

```python
from django_tag_editor.widgets import InlineTagEditorWidget

widget = InlineTagEditorWidget(
    object_id=permission.pk,
    add_url=f"/permissions/{permission.pk}/add/",
    remove_url=f"/permissions/{permission.pk}/remove/",
    tag_url="?tag=",
)
editor = widget.render("tags", tags)
```

Clicking a tag follows `tag_url` with the tag ID appended. Edits send JSON with `tag_name` to add a tag or `tag_id` to remove one. Return `{"success": true}` and include the saved `tag_id` and `tag_name` on addition. Use `editable=False` for read-only rows and check permissions on the server for both actions.

Remove `authentication` from “Can add user” and click the remaining `authentication` tag. The example now shows only the permission to delete a user.

![The permissions table filtered to the remaining authentication tag](docs/images/filtered.png)

For optional autocomplete, install [django-record-picker](https://github.com/ArchiveBox/django-record-picker).

```sh
uv add git+https://github.com/ArchiveBox/django-record-picker.git
```

Add `"django_record_picker"` to `INSTALLED_APPS` and pass `autocomplete_url="/tags/"` to either widget. The server receives the search text as `q` and returns `choices` with an `id` and `name` for each match.

The [working example](tests/urls.py) uses [django-taggit on PyPI](https://pypi.org/project/django-taggit/) ([GitHub](https://github.com/django-commons/django-taggit)) to store tags and their links to records. See [Django’s widget guide](https://docs.djangoproject.com/en/5.2/ref/forms/widgets/) for how forms render controls and [ArchiveBox’s snapshot list](https://github.com/ArchiveBox/ArchiveBox/blob/dev/archivebox/core/admin_snapshots.py) for editable and read-only tags on saved web pages.
