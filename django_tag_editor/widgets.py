import json
import re
from urllib.parse import quote

from django import forms
from django.db.models import Model, QuerySet
from django.db.models.manager import BaseManager
from django.utils.html import escape, format_html
from django.utils.safestring import mark_safe

from .tag_colors import tag_color_style


class TagEditorWidget(forms.Widget):
    """Use this widget on a Django text field to edit colored tags in a form.

    - Start with tag objects, a list of names or comma-separated text. Pass `queryset` to look up names from IDs.
    - Set `autocomplete_url` for suggestions. Set `create_url` to post each new name as JSON, for example
      `{"name": "shortlist"}`.
    - Add `create_redirect` to open a search for the saved tag. The creation view returns `success` and `tag_name`.

    Open the filtered list after creating a tag.

    ```python
    widget = TagEditorWidget(create_url="/tags/create/", create_redirect="/tags/")
    ```
    """

    template_name = ""  # We render manually

    @property
    def media(self):
        js = ["django_tag_editor/tag-color-hues.js", "django_tag_editor/tag-colors.js"]
        if self.autocomplete_url:
            js.append("django_record_picker/record-picker.js")
        return forms.Media(css={"all": ["django_tag_editor/tag-badges.css"]}, js=js)

    def __init__(self, attrs=None, *, queryset=None, autocomplete_url=None, create_url=None, create_redirect=None, single_name=False):
        if create_redirect and not create_url:
            raise ValueError("A redirect requires a tag creation URL.")
        self.queryset = queryset
        self.autocomplete_url = autocomplete_url
        self.create_url = create_url
        self.create_redirect = create_redirect
        self.single_name = single_name
        super().__init__(attrs)

    def _suggestions(self):
        return f'data-picker-suggestions="{self._escape(self.autocomplete_url)}"' if self.autocomplete_url else ""

    def _escape(self, value):
        # Escape HTML entities in the value.
        return escape(str(value)) if value else ""

    def _normalize_id(self, value):
        # Use letters, digits and underscores with a valid JavaScript identifier start.
        normalized = re.sub(r"[^A-Za-z0-9_]", "_", str(value))
        if not normalized or not re.match(r"[A-Za-z_]", normalized):
            normalized = f"t_{normalized}"
        return normalized

    def _json_for_inline_script(self, value):
        # Serialize JSON so it cannot close the surrounding inline <script> tag.
        return json.dumps(value).translate(
            {
                ord(">"): "\\u003E",
                ord("<"): "\\u003C",
                ord("&"): "\\u0026",
            },
        )

    def render(self, name, value, attrs=None, renderer=None):
        # Django can supply a related manager, a queryset, a list of tag names or IDs,
        # comma-separated names or no value. Normalize these before drawing the labels.
        tags = []
        if value:
            if isinstance(value, (BaseManager, QuerySet)):
                tags = sorted([tag.name for tag in value.all()])
            elif isinstance(value, (list, tuple)):
                if isinstance(value[0], Model):
                    tags = sorted(tag.name for tag in value)
                elif self.queryset is None:
                    tags = sorted(str(item) for item in value)
                else:
                    # Resolve posted IDs through the caller's scoped queryset.
                    tag_names = []
                    for v in value:
                        if isinstance(v, str) and not v.isdigit():
                            tag_names.append(v)
                        else:
                            try:
                                tag = self.queryset.get(pk=v)
                                tag_names.append(tag.name)
                            except (self.queryset.model.DoesNotExist, ValueError):
                                if isinstance(v, str):
                                    tag_names.append(v)
                    tags = sorted(tag_names)
            elif isinstance(value, str):
                tags = sorted([t.strip() for t in value.split(",") if t.strip()])

        attrs = self.build_attrs(self.attrs, attrs)
        widget_id_raw = attrs.get("id", name)
        widget_id = self._normalize_id(widget_id_raw)

        # Build pills HTML
        pills_html = ""
        for tag in tags:
            pills_html += f'''
                <span class="tag-pill" data-tag="{self._escape(tag)}" style="{tag_color_style(tag)}">
                    {self._escape(tag)}
                    <button type="button" class="tag-remove-btn" data-tag-name="{self._escape(tag)}" aria-label="Remove tag {self._escape(tag)}">&times;</button>
                </span>
            '''

        if self.single_name:
            name_attrs = f'name="{self._escape(name)}" maxlength="100" data-tag-merge-input'
        else:
            name_attrs = f'''onkeydown="handleTagKeydown_{widget_id}(event)"
                onkeypress="if({str(not self.create_redirect).lower()} && (event.key==='Enter' || event.keyCode===13 || event.key===' ' || event.code==='Space' || event.key==='Spacebar')){{event.preventDefault(); event.stopPropagation();}}"'''
        input_html = f'''<input type="text" id="{widget_id}_input" class="tag-inline-input" list="{widget_id}_datalist"
                 placeholder="{self._escape(attrs.get("placeholder", "Add tag..."))}"
                 aria-label="{self._escape(attrs.get("aria-label", "Add tag"))}" autocomplete="off"
                 {self._suggestions()} {name_attrs}>
                 <datalist id="{widget_id}_datalist"></datalist>'''
        if self.single_name:
            return mark_safe(f'<span class="tag-editor-container">{input_html}</span>')

        tags_json = self._json_for_inline_script(tags)
        create_redirect = self._json_for_inline_script(self.create_redirect)

        # Build the widget HTML
        html = f'''
        <div id="{widget_id}_container" class="tag-editor-container" onclick="focusTagInput_{widget_id}(event)">
            <div id="{widget_id}_pills" class="tag-pills">
                {pills_html}
            </div>
            {input_html}
            <input type="hidden" name="{self._escape(name)}" id="{widget_id}" value="{self._escape(",".join(tags))}">
        </div>

        {'<p class="tag-list-create-status" role="status"></p>' if self.create_redirect else ""}
        <script>
        (function() {{
            var createRedirect = {create_redirect};
            var createUrl = {self._json_for_inline_script(str(self.create_url) if self.create_url else None)};
            var currentTags_{widget_id} = {tags_json};

            window.focusTagInput_{widget_id} = function(event) {{
                if (event.target.classList.contains('tag-remove-btn')) return;
                document.getElementById('{widget_id}_input').focus();
            }};

            window.updateHiddenInput_{widget_id} = function() {{
                var hiddenInput = document.getElementById('{widget_id}');
                if (!hiddenInput) {{
                    return;
                }}
                hiddenInput.value = currentTags_{widget_id}.join(',');
                hiddenInput.dispatchEvent(new Event('input', {{ bubbles: true }}));
                hiddenInput.dispatchEvent(new Event('change', {{ bubbles: true }}));
            }};

            function normalizeTags_{widget_id}(value) {{
                var rawTags = Array.isArray(value) ? value : String(value || '').split(',');
                var seen = new Set();
                return rawTags
                    .map(function(tag) {{ return String(tag || '').trim(); }})
                    .filter(function(tag) {{
                        if (!tag) return false;
                        var normalized = tag.toLowerCase();
                        if (seen.has(normalized)) return false;
                        seen.add(normalized);
                        return true;
                    }})
                    .sort(function(a, b) {{
                        return a.toLowerCase().localeCompare(b.toLowerCase());
                    }});
            }}

            window.setTags_{widget_id} = function(value, options) {{
                currentTags_{widget_id} = normalizeTags_{widget_id}(value);
                rebuildPills_{widget_id}();
                if (!(options && options.skipHiddenUpdate)) {{
                    updateHiddenInput_{widget_id}();
                }}
            }};

            window.syncTagEditorFromHidden_{widget_id} = function() {{
                var hiddenInput = document.getElementById('{widget_id}');
                if (!hiddenInput) {{
                    return;
                }}
                setTags_{widget_id}(hiddenInput.value, {{ skipHiddenUpdate: true }});
            }};

            function buildApiHeaders() {{
                var headers = {{
                    'Content-Type': 'application/json',
                }};
                var csrfToken = getCSRFToken();
                if (csrfToken) headers['X-CSRFToken'] = csrfToken;
                return headers;
            }}

            function createTag(tagName) {{
                return fetch(createUrl, {{
                    method: 'POST',
                    headers: buildApiHeaders(),
                    body: JSON.stringify({{ name: tagName }})
                }});
            }}

            function createStandaloneTag(input, name) {{
                if (!name || input.readOnly) return;
                var status = document.querySelector('.tag-list-create-status');
                input.readOnly = true;
                status.textContent = '';
                createTag(name).then(async function(response) {{
                    if (!response.ok) throw new Error('Tag creation failed');
                    var data = await response.json();
                    if (!data.success || !data.tag_name) throw new Error('Tag creation failed');
                    var url = new URL(createRedirect, window.location.origin);
                    url.searchParams.set('q', data.tag_name);
                    window.location.assign(url.href);
                }}).catch(function() {{
                    input.readOnly = false;
                    status.textContent = 'Could not add the tag. Try again.';
                }});
            }}

            window.addTag_{widget_id} = function(tagName) {{
                tagName = tagName.trim();
                if (!tagName) return;

                // Check if tag already exists (case-insensitive)
                var exists = currentTags_{widget_id}.some(function(t) {{
                    return t.toLowerCase() === tagName.toLowerCase();
                }});
                if (exists) {{
                    document.getElementById('{widget_id}_input').value = '';
                    return;
                }}

                // Add to current tags
                currentTags_{widget_id}.push(tagName);
                currentTags_{widget_id} = normalizeTags_{widget_id}(currentTags_{widget_id});

                // Rebuild pills
                rebuildPills_{widget_id}();
                updateHiddenInput_{widget_id}();

                // Clear input
                document.getElementById('{widget_id}_input').value = '';

                // Create tag via API if it doesn't exist (fire and forget)
                if (createUrl) createTag(tagName).catch(function(err) {{
                    console.log('Tag creation note:', err);
                }});
            }};

            window.removeTag_{widget_id} = function(tagName) {{
                currentTags_{widget_id} = currentTags_{widget_id}.filter(function(t) {{
                    return t.toLowerCase() !== tagName.toLowerCase();
                }});
                rebuildPills_{widget_id}();
                updateHiddenInput_{widget_id}();
            }};

            window.rebuildPills_{widget_id} = function() {{
                var container = document.getElementById('{widget_id}_pills');
                container.innerHTML = '';
                currentTags_{widget_id}.forEach(function(tag) {{
                    var pill = document.createElement('span');
                    pill.className = 'tag-pill';
                    pill.setAttribute('data-tag', tag);
                    window.applyTagColor(pill, tag);

                    var tagText = document.createTextNode(tag);
                    pill.appendChild(tagText);

                    var removeBtn = document.createElement('button');
                    removeBtn.type = 'button';
                    removeBtn.className = 'tag-remove-btn';
                    removeBtn.setAttribute('data-tag-name', tag);
                    removeBtn.setAttribute('aria-label', 'Remove tag ' + tag);
                    removeBtn.innerHTML = '&times;';
                    pill.appendChild(removeBtn);

                    container.appendChild(pill);
                }});
            }};

            // Add event delegation for remove buttons
            document.getElementById('{widget_id}_pills').addEventListener('click', function(event) {{
                if (event.target.classList.contains('tag-remove-btn')) {{
                    var tagName = event.target.getAttribute('data-tag-name');
                    if (tagName) {{
                        removeTag_{widget_id}(tagName);
                    }}
                }}
            }});

            var hiddenInput = document.getElementById('{widget_id}');
            hiddenInput.addEventListener('change', syncTagEditorFromHidden_{widget_id});
            // A submit button can save a pasted list before Enter creates its
            // pills. Let the form save it without starting extra API requests.
            if (!createRedirect && hiddenInput.form) {{
                hiddenInput.form.addEventListener('submit', function() {{
                    var input = document.getElementById('{widget_id}_input');
                    if (!input.value.trim()) return;
                    setTags_{widget_id}(hiddenInput.value + ',' + input.value);
                    input.value = '';
                }});
            }}

            window.handleTagKeydown_{widget_id} = function(event) {{
                var input = event.target;
                var value = input.value.trim();
                var isSpace = event.key === ' ' || event.code === 'Space' || event.key === 'Spacebar';
                var isEnter = event.key === 'Enter' || event.keyCode === 13;
                var isComma = event.key === ',';

                if (createRedirect) {{
                    if (isEnter && !event.isComposing) {{
                        event.preventDefault();
                        event.stopPropagation();
                        createStandaloneTag(input, value);
                    }}
                    return;
                }}
                if (isEnter || isSpace || isComma) {{
                    event.preventDefault();
                    event.stopPropagation();
                    if (value) {{
                        // Treat commas and whitespace as tag boundaries.
                        value.split(/[\\s,]+/).forEach(function(tag) {{
                            addTag_{widget_id}(tag.trim());
                        }});
                    }}
                    return false;
                }} else if (event.key === 'Backspace' && !value && currentTags_{widget_id}.length > 0) {{
                    // Remove last tag on backspace when input is empty
                    var lastTag = currentTags_{widget_id}.pop();
                    rebuildPills_{widget_id}();
                    updateHiddenInput_{widget_id}();
                }}
            }};

            function getCSRFToken() {{
                var cookies = document.cookie.split(';');
                for (var i = 0; i < cookies.length; i++) {{
                    var cookie = cookies[i].trim();
                    if (cookie.startsWith('csrftoken=')) {{
                        return cookie.substring('csrftoken='.length);
                    }}
                }}
                // Fallback to hidden input
                var input = document.querySelector('input[name="csrfmiddlewaretoken"]');
                return input ? input.value : '';
            }}

            // The server already rendered the pills. Reconcile restored form
            // values only after the deferred tag color script has loaded.
            if (document.readyState === 'loading') {{
                document.addEventListener('DOMContentLoaded', syncTagEditorFromHidden_{widget_id}, {{ once: true }});
            }} else {{
                syncTagEditorFromHidden_{widget_id}();
            }}
        }})();
        </script>
        '''

        return mark_safe(html)


class InlineTagEditorWidget(TagEditorWidget):
    """Use one editor per table row to save changes without submitting a form.

    Pass the record's `object_id` and render its current tags. The browser posts a tag name to `add_url` or a tag
    ID to
    `remove_url`. The Django views check permissions and save each change. Set `editable=False` for a read-only row.

    Read-only rows can still link to a filtered list.

    ```python
    widget = InlineTagEditorWidget(object_id=record.pk, editable=False, tag_url="?tag=")
    editor = widget.render("tags", tags)
    ```
    """

    class Media:
        js = ("django_tag_editor/admin-inline-tags.js",)

    def __init__(self, attrs=None, *, object_id=None, editable=True, add_url=None, remove_url=None, tag_url=None, autocomplete_url=None):
        super().__init__(attrs, autocomplete_url=autocomplete_url)
        if editable and not (add_url and remove_url):
            raise ValueError("Editable tags require add_url and remove_url.")
        self.object_id = object_id
        self.editable = editable
        self.add_url = add_url
        self.remove_url = remove_url
        self.tag_url = tag_url

    def render(self, name, value, attrs=None, renderer=None):
        # Return HTML for the row's tags. Pass model objects with a `name` and primary key, or plain names for a read-only row.
        # Manager.all() uses prefetched rows. QuerySet.all() would discard
        # those same rows and run another query for each editor on the page.
        if isinstance(value, BaseManager):
            value = value.all()
        if isinstance(value, QuerySet) or (isinstance(value, (list, tuple)) and value and isinstance(value[0], Model)):
            tags = ((tag.name, tag.pk) for tag in sorted(value, key=lambda tag: tag.name.lower()))
        elif not self.editable and isinstance(value, (list, tuple)):
            # Preserve the supplied order and commas inside individual names.
            tags = ((name, None) for name in value)
        else:
            tags = ()

        widget_id_raw = f"inline_tags_{self.object_id}" if self.object_id else (attrs.get("id", name) if attrs else name)
        widget_id = self._normalize_id(widget_id_raw)

        # Each pill already carries the tag identity. The editor reads those
        # pills on interaction, so the list needs no duplicate JSON for editing.
        pills = []
        for label, pk in tags:
            tag_name = self._escape(label)
            remove_button = (
                f'<button type="button" class="tag-remove-btn" aria-label="Remove tag {tag_name}">&times;</button>' if self.editable else ""
            )
            link = f'<span class="tag-link" title="{tag_name}">{tag_name}</span>'
            if self.tag_url and pk is not None:
                url = self._escape(str(self.tag_url) + quote(str(pk), safe=""))
                link = f'<a href="{url}" class="tag-link" title="{tag_name}">{tag_name}</a>'
            identity = f' data-tag="{tag_name}" data-tag-id="{self._escape(pk)}"' if pk is not None else ""
            pills.append(
                f'<span class="tag-pill"{identity} style="{tag_color_style(label)}">{link}{remove_button}</span>',
            )

        input_html = ""
        if self.editable:
            input_html = (
                f'<input type="text" id="{widget_id}_input" class="tag-inline-input-sm" list="{widget_id}_datalist" '
                f'aria-label="Add tag" placeholder="+" autocomplete="off" data-1p-ignore data-inline-tag-input="1" {self._suggestions()}>'
                f'<datalist id="{widget_id}_datalist"></datalist>'
            )

        readonly_class = "" if self.editable else " readonly"
        html = (
            f'<span class="tags-inline-editor"><span id="{widget_id}_container" class="tag-editor-inline{readonly_class}" '
            f'data-object-id="{self._escape(self.object_id)}" '
            f'data-add-url="{self._escape(self.add_url)}" data-remove-url="{self._escape(self.remove_url)}" '
            f'data-tag-url="{self._escape(self.tag_url)}" data-readonly="{int(not self.editable)}">'
            f'<span id="{widget_id}_pills" class="tag-pills-inline">{"".join(pills)}</span>{input_html}</span></span>'
        )
        return mark_safe(html)


def tag_rename_input(name, change_url, rename_url, max_length):
    return format_html(
        '<span class="tag-inline-cell" data-tag-rename-url="{}">'
        '<a class="tag-inline-name" href="{}">{}</a>'
        '<button type="button" class="tag-inline-pencil" aria-label="Rename tag {}" title="Rename tag">'
        '<svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2" '
        'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
        '<path d="m15 5 4 4M4 20l4.5-1 11-11a2.8 2.8 0 0 0-4-4l-11 11L4 20Z"/></svg></button>'
        '<input class="tag-inline-input" type="text" maxlength="{}" aria-label="Tag name" autocomplete="off" hidden>'
        '<span class="tag-inline-error" role="alert" hidden></span></span>',
        rename_url,
        change_url,
        name,
        name,
        max_length,
    )
