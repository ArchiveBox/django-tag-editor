# django-tag-editor

[![Tests](https://github.com/ArchiveBox/django-tag-editor/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/ArchiveBox/django-tag-editor/actions/workflows/tests.yml)
![Django 5.2+](https://img.shields.io/badge/Django-5.2%2B-0C4B33?logo=django&logoColor=white)
![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-306998?logo=python&logoColor=white)

🏷️ **Add, remove and organize tags directly in Django forms and tables.**

- Reuse existing tags with autocomplete.
- Paste several tags at once.
- Identify tags by color and click to see matching records.
- Rename tags and merge duplicates in Django admin.

![Tagging Django with python, shortlist and web](https://raw.githubusercontent.com/ArchiveBox/django-tag-editor/main/docs/images/tags.png)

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

4. **[Form template](https://github.com/ArchiveBox/django-tag-editor/blob/main/tests/templates/tags.html)**

   ```html
   {{ form.media }}
   <form method="post">
     {% csrf_token %}
     {{ form.tags }}
     <button type="submit">Save tags</button>
   </form>
   ```

- **Enter**, **Space** or **comma** adds a tag. **Backspace** in an empty field removes the last tag.
- `form.cleaned_data["tags"]` contains comma-separated names. [Save the names with django-taggit](https://github.com/ArchiveBox/django-tag-editor/blob/main/tests/urls.py).
- Related words share a hue from the [bundled palette](https://github.com/ArchiveBox/django-tag-editor/blob/main/django_tag_editor/static/django_tag_editor/tag-color-hues.js).

![Django has read-only tags. Flask, Requests and pytest have inline add and remove controls.](https://raw.githubusercontent.com/ArchiveBox/django-tag-editor/main/docs/images/inline.png)

1. **`views.py` · optional [inline editing](https://github.com/ArchiveBox/django-tag-editor/blob/main/tests/urls.py)**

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

- Pass tag objects with a name and primary key for editable rows. For read-only rows, pass a list of names and `editable=False`.
- `tag_url` links each tag to a filtered view by appending the tag ID.

![The shortlist after removing Flask](https://raw.githubusercontent.com/ArchiveBox/django-tag-editor/main/docs/images/filtered.png)

- **Optional autocomplete** · [django-record-picker](https://github.com/ArchiveBox/django-record-picker)
  - `settings.py` · `INSTALLED_APPS += ["django_record_picker"]`
  - `forms.py` · `TagEditorWidget(autocomplete_url="/tags/")`
  - The endpoint receives `q` and returns `choices` with `id` and `name` for each match.

  ```sh
  uv add django-record-picker
  ```

[Django widgets](https://docs.djangoproject.com/en/5.2/ref/forms/widgets/) · django-taggit ([PyPI](https://pypi.org/project/django-taggit/), [GitHub](https://github.com/django-commons/django-taggit))

- **Rename** · [Render a pencil beside a tag name](https://github.com/ArchiveBox/ArchiveBox/blob/dev/archivebox/core/admin_tags.py) with `tag_rename_input` and the [rename controls](https://github.com/ArchiveBox/django-tag-editor/blob/main/django_tag_editor/static/django_tag_editor/admin-tag-rename.js). Enter posts the new name. Escape cancels.
- **Merge** · [Use a single name field](https://github.com/ArchiveBox/ArchiveBox/blob/dev/archivebox/templates/admin/core/tag/native_change_list.html) with `TagEditorWidget(single_name=True)` and the [merge controls](https://github.com/ArchiveBox/django-tag-editor/blob/main/django_tag_editor/static/django_tag_editor/admin-tag-merge.js).

## API Reference

[`add_url` and `remove_url`](#add_url-and-remove_url) · [`autocomplete_url`](#autocomplete_url) · [`tag_color_style`](#tag_color_style) · [`TagEditorWidget`](#tageditorwidget) · [`InlineTagEditorWidget`](#inlinetageditorwidget) · [`tag_rename_input`](#tag_rename_input)

### `add_url` and `remove_url`

Give each editable row its own [POST routes](https://github.com/ArchiveBox/django-tag-editor/blob/main/tests/urls.py). Include the widget's media and `{% csrf_token %}`
in the [page template](https://github.com/ArchiveBox/django-tag-editor/blob/main/tests/templates/tags.html). Check access to the record before saving.

- `add_url` receives JSON with `tag_name`. Return `success`, `tag_id` and `tag_name` for the saved tag.
- `remove_url` receives JSON with `tag_id`. Return `success` after removing the association.

The [inline editor](https://github.com/ArchiveBox/django-tag-editor/blob/main/django_tag_editor/static/django_tag_editor/admin-inline-tags.js) updates the row when `success` is true.

### `autocomplete_url`

The picker sends a GET request with the typed text in `q`. Return a JSON object with `choices`, each with an
`id` and a `name`.
For clickable tags, set `tag_url` to a filter URL ending in `?tag=`. The editor appends the tag ID.

### `tag_color_style`

[`from django_tag_editor.tag_colors import tag_color_style`](https://github.com/ArchiveBox/django-tag-editor/blob/main/django_tag_editor/tag_colors.py#L23)

```python
def tag_color_style(name: str) -> str: ...
```

Return the CSS properties `--tag-bg`, `--tag-border` and `--tag-fg` for a badge. Supply the same
tag name in exported pages and Django templates to match the editor’s light and dark colors.

### `TagEditorWidget`

[`from django_tag_editor.widgets import TagEditorWidget`](https://github.com/ArchiveBox/django-tag-editor/blob/main/django_tag_editor/widgets.py#L14)

```python
class TagEditorWidget(forms.Widget):
    @property
    def media(self): ...

    def __init__(self, attrs=None, *, queryset=None, autocomplete_url=None, create_url=None, create_redirect=None, single_name=False): ...

    def render(self, name, value, attrs=None, renderer=None): ...
```

Use this widget on a Django text field to edit colored tags in a form.

- Start with tag objects, a list of names or comma-separated text. Pass `queryset` to look up names from IDs.
- Set `autocomplete_url` for suggestions. Set `create_url` to post each new name as JSON, for example
  `{"name": "shortlist"}`.
- Add `create_redirect` to open a search for the saved tag. The creation view returns `success` and `tag_name`.

Open the filtered list after creating a tag.

```python
widget = TagEditorWidget(create_url="/tags/create/", create_redirect="/tags/")
```

### `InlineTagEditorWidget`

[`from django_tag_editor.widgets import InlineTagEditorWidget`](https://github.com/ArchiveBox/django-tag-editor/blob/main/django_tag_editor/widgets.py#L375)

```python
class InlineTagEditorWidget(TagEditorWidget):
    def __init__(
        self, attrs=None, *, object_id=None, editable=True, add_url=None, remove_url=None, tag_url=None, autocomplete_url=None
    ): ...

    def render(self, name, value, attrs=None, renderer=None): ...
```

Use one editor per table row to save changes without submitting a form.

Pass the record's `object_id` and render its current tags. The browser posts a tag name to `add_url` or a tag
ID to
`remove_url`. The Django views check permissions and save each change. Set `editable=False` for a read-only row.

Read-only rows can still link to a filtered list.

```python
widget = InlineTagEditorWidget(object_id=record.pk, editable=False, tag_url="?tag=")
editor = widget.render("tags", tags)
```

### `tag_rename_input`

[`from django_tag_editor.widgets import tag_rename_input`](https://github.com/ArchiveBox/django-tag-editor/blob/main/django_tag_editor/widgets.py#L454)

```python
def tag_rename_input(name, change_url, rename_url, max_length): ...
```
