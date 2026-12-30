# django-tag-editor

[![Tests](https://github.com/ArchiveBox/django-tag-editor/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/ArchiveBox/django-tag-editor/actions/workflows/tests.yml)
![Django 5.2+](https://img.shields.io/badge/Django-5.2%2B-0C4B33?logo=django&logoColor=white)
![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-306998?logo=python&logoColor=white)

🏷️ Edit tags in a Django form or directly in a table. Save the whole form at once or save individual changes as you edit several rows. Each tag keeps the same color across views, making shared labels easy to spot.

![Tagging Django with python, shortlist and web](docs/images/tags.png)

1. **Install**

   ```sh
   uv add git+https://github.com/ArchiveBox/django-tag-editor.git
   ```

2. **`settings.py`**

   ```python
   INSTALLED_APPS += ["django_tag_editor"]
   ```

3. **`forms.py`**

   ```python
   from django import forms
   from django_tag_editor.widgets import TagEditorWidget


   class TagForm(forms.Form):
       tags = forms.CharField(required=False, widget=TagEditorWidget())
   ```

4. **[Form template](tests/templates/tags.html)**

   ```html
   {{ form.media }}
   <form method="post">
     {% csrf_token %}
     {{ form.tags }}
     <button type="submit">Save tags</button>
   </form>
   ```

```mermaid
flowchart LR
    A["Tag name"] --> B["Stable color"]
    B --> C["Form field"]
    B --> D["Inline editor"]
```

- **Enter**, **Space** or **comma** adds a tag. **Backspace** in an empty input removes the last tag.
- `form.cleaned_data["tags"]` contains the validated names as comma-separated text.
- Related words share a hue from the [bundled palette](django_tag_editor/static/django_tag_editor/tag-color-hues.js).

![Django and Flask share the shortlist tag alongside Requests and pytest](docs/images/inline.png)

1. **`views.py` · optional [inline editing](tests/urls.py)**

   ```python
   from django_tag_editor.widgets import InlineTagEditorWidget

   widget = InlineTagEditorWidget(
       object_id=record.pk,
       add_url=add_url,
       remove_url=remove_url,
       tag_url="?tag=",
   )
   editor = widget.render("tags", tags)
   ```

2. **Table template**

   ```html
   {{ widget.media }}
   {% csrf_token %}
   {{ editor }}
   ```

- `add_url` receives JSON with `tag_name`. Return `{"success": true, "tag_id": 1, "tag_name": "python"}` with the saved ID and name.
- `remove_url` receives `tag_id`. Return `{"success": true}` after removal.
- `editable=False` hides editing controls. Both endpoints must check permissions.
- `tag_url` links each tag to a filtered view by appending the tag ID.

![The shortlist after removing Flask](docs/images/filtered.png)

- **Optional autocomplete** · [django-record-picker](https://github.com/ArchiveBox/django-record-picker)
  - `settings.py` · `INSTALLED_APPS += ["django_record_picker"]`
  - `forms.py` · `TagEditorWidget(autocomplete_url="/tags/")`
  - The endpoint receives `q` and returns `choices` with `id` and `name` for each match.

  ```sh
  uv add git+https://github.com/ArchiveBox/django-record-picker.git
  ```

[Django widgets](https://docs.djangoproject.com/en/5.2/ref/forms/widgets/) · [ArchiveBox inline tags](https://github.com/ArchiveBox/ArchiveBox/blob/dev/archivebox/core/admin_snapshots.py) · django-taggit ([PyPI](https://pypi.org/project/django-taggit/), [GitHub](https://github.com/django-commons/django-taggit))
