# django-tag-editor

[![Tests](https://github.com/ArchiveBox/django-tag-editor/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/ArchiveBox/django-tag-editor/actions/workflows/tests.yml)
![Django 5.2+](https://img.shields.io/badge/Django-5.2%2B-0C4B33?logo=django&logoColor=white)
![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-306998?logo=python&logoColor=white)

🏷️ Edit tags in a Django form or directly in a table. Save the whole form at once or save individual changes as you edit several rows. Each tag keeps the same color across views, making shared labels easy to spot.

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

```mermaid
flowchart LR
    A["Tag name"] --> B["Stable color"]
    B --> C["Form field"]
    B --> D["Inline editor"]
```

- **Enter**, **Space** or **comma** adds a tag. **Backspace** in an empty input removes the last tag.
- `form.cleaned_data["tags"]` contains the validated names as comma-separated text.
- Related words share a hue from the [bundled palette](https://github.com/ArchiveBox/django-tag-editor/blob/main/django_tag_editor/static/django_tag_editor/tag-color-hues.js).

![Django and Flask share the shortlist tag alongside Requests and pytest](https://raw.githubusercontent.com/ArchiveBox/django-tag-editor/main/docs/images/inline.png)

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

- `add_url` receives JSON with `tag_name`. Return `{"success": true, "tag_id": 1, "tag_name": "python"}` with the saved ID and name.
- `remove_url` receives `tag_id`. Return `{"success": true}` after removal.
- `editable=False` hides editing controls. Both endpoints must check permissions.
- `tag_url` links each tag to a filtered view by appending the tag ID.

![The shortlist after removing Flask](https://raw.githubusercontent.com/ArchiveBox/django-tag-editor/main/docs/images/filtered.png)

- **Optional autocomplete** · [django-record-picker](https://github.com/ArchiveBox/django-record-picker)
  - `settings.py` · `INSTALLED_APPS += ["django_record_picker"]`
  - `forms.py` · `TagEditorWidget(autocomplete_url="/tags/")`
  - The endpoint receives `q` and returns `choices` with `id` and `name` for each match.

  ```sh
  uv add git+https://github.com/ArchiveBox/django-record-picker.git
  ```

[Django widgets](https://docs.djangoproject.com/en/5.2/ref/forms/widgets/) · django-taggit ([PyPI](https://pypi.org/project/django-taggit/), [GitHub](https://github.com/django-commons/django-taggit))

## API Reference

[`add_url` and `remove_url`](#add_url-and-remove_url) · [`autocomplete_url`](#autocomplete_url) · [`TagEditorWidget`](#tageditorwidget) · [`InlineTagEditorWidget`](#inlinetageditorwidget)

### `add_url` and `remove_url`

Give each editable row its own [POST routes](https://github.com/ArchiveBox/django-tag-editor/blob/main/tests/urls.py). Include the widget's media and `{% csrf_token %}`
in the [page template](https://github.com/ArchiveBox/django-tag-editor/blob/main/tests/templates/tags.html). Check access to the record before saving.

- `add_url` receives JSON with `tag_name`. Return `success`, `tag_id` and `tag_name` for the saved tag.
- `remove_url` receives JSON with `tag_id`. Return `success` after removing the association.

The [inline editor](https://github.com/ArchiveBox/django-tag-editor/blob/main/django_tag_editor/static/django_tag_editor/admin-inline-tags.js) updates the row when `success` is true.

### `autocomplete_url`

The picker sends a GET request with the typed text in `q`. Return a JSON object with `choices`, each with an `id` and a `name`.
For clickable tags, set `tag_url` to a filter URL ending in `?tag=`. The editor appends the tag ID.

### `TagEditorWidget`

[`from django_tag_editor.widgets import TagEditorWidget`](https://github.com/ArchiveBox/django-tag-editor/blob/main/django_tag_editor/widgets.py#L14)

Use this widget on a Django text field to edit colored tags in a form.

Django displays the current tag names. As tags change, the browser updates a comma-separated field that your form
validates and saves on submit. Set `autocomplete_url` for suggestions or `create_url` to save new tags as they are added.

```python
TagEditorWidget(
    attrs=None, *, queryset=None, autocomplete_url=None, create_url=None,
    create_redirect=None, single_name=False,
)
```

### `InlineTagEditorWidget`

[`from django_tag_editor.widgets import InlineTagEditorWidget`](https://github.com/ArchiveBox/django-tag-editor/blob/main/django_tag_editor/widgets.py#L367)

Use one editor per table row to save changes without submitting a form.

Pass the record's `object_id` and render its current tags. The browser posts a tag name to `add_url` or a tag ID to
`remove_url`. Your views check permissions and save each change. Set `editable=False` for a read-only row.

```python
InlineTagEditorWidget(
    attrs=None, *, object_id=None, editable=True, add_url=None,
    remove_url=None, tag_url=None, autocomplete_url=None,
)
```
