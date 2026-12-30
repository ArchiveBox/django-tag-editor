"""### `add_url` and `remove_url`

Give each editable row its own [POST routes](tests/urls.py). Include the widget's media and `{% csrf_token %}`
in the [page template](tests/templates/tags.html). Check access to the record before saving.

- `add_url` receives JSON with `tag_name`. Return `success`, `tag_id` and `tag_name` for the saved tag.
- `remove_url` receives JSON with `tag_id`. Return `success` after removing the association.

The [inline editor](django_tag_editor/static/django_tag_editor/admin-inline-tags.js) updates the row when `success` is true.

### `autocomplete_url`

The picker sends a GET request with the typed text in `q`. Return a JSON object with `choices`, each with an `id` and a `name`.
For clickable tags, set `tag_url` to a filter URL ending in `?tag=`. The editor appends the tag ID.
"""
