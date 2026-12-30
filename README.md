# django-tag-editor

[![Tests](https://github.com/ArchiveBox/django-tag-editor/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/ArchiveBox/django-tag-editor/actions/workflows/tests.yml)
![Django 5.2+](https://img.shields.io/badge/Django-5.2%2B-0C4B33?logo=django&logoColor=white)
![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-306998?logo=python&logoColor=white)

🏷️ Edit tags in a Django form or directly in a list. Each tag keeps the same color as you move between views. Related words share a hue from the [bundled palette](django_tag_editor/static/django_tag_editor/tag-color-hues.js). Other tags get a color from their name.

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

Add `"django_tag_editor"` to `INSTALLED_APPS` and render `{{ form.media }}` with your form.

```python
from django import forms
from django_tag_editor.widgets import TagEditorWidget


class TagForm(forms.Form):
    tags = forms.CharField(required=False, widget=TagEditorWidget())
```

Press Enter, Space or comma to add a tag. Press Backspace in the empty input to remove the last tag. The field submits a comma-separated string. For initial values you can also pass a queryset of objects with a `name` field.

![Editing tags inline alongside a read-only row](docs/images/inline.png)

Use `InlineTagEditorWidget` to save changes immediately. Render the widget once per row and include `{{ widget.media }}` and `{% csrf_token %}` once per page.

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

The widget appends each tag’s primary key to `tag_url`. It posts JSON with `tag_name` to add a tag and `tag_id` to remove one. Return `{"success": true}` with the saved `tag_id` and `tag_name` on addition. Use `editable=False` for read-only rows and enforce permissions in both views.

For optional autocomplete, install [django-record-picker](https://github.com/ArchiveBox/django-record-picker).

```sh
uv add git+https://github.com/ArchiveBox/django-record-picker.git
```

Add `"django_record_picker"` to `INSTALLED_APPS` and pass `autocomplete_url="/tags/"` to either widget. The [working form and list views](tests/urls.py) use django-taggit to save tags and return `choices` with an `id` and `name` for each match to `q`.
