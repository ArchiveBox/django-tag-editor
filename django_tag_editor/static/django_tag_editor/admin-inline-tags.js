(function() {
    function getCSRFToken() {
        var cookies = document.cookie.split(';');
        for (var i = 0; i < cookies.length; i++) {
            var cookie = cookies[i].trim();
            if (cookie.startsWith('csrftoken=')) {
                return cookie.substring('csrftoken='.length);
            }
        }
        var input = document.querySelector('input[name="csrfmiddlewaretoken"]');
        return input ? input.value : '';
    }

    function buildApiHeaders() {
        var headers = {
            'Content-Type': 'application/json'
        };
        var csrfToken = getCSRFToken();
        if (csrfToken) headers['X-CSRFToken'] = csrfToken;
        return headers;
    }

    function insertTag(el, id, name) {
        const container = el.querySelector('.tag-pills-inline');
        if (!container || container.querySelector(`[data-tag-id="${CSS.escape(String(id))}"]`)) return;
        const pill = document.createElement('span');
        pill.className = 'tag-pill';
        pill.dataset.tag = name;
        pill.dataset.tagId = id;
        window.applyTagColor(pill, name);

        const link = document.createElement(el.dataset.tagUrl ? 'a' : 'span');
        if (el.dataset.tagUrl) link.href = el.dataset.tagUrl + encodeURIComponent(id);
        link.className = 'tag-link';
        link.textContent = link.title = name;
        const remove = document.createElement('button');
        remove.type = 'button';
        remove.className = 'tag-remove-btn';
        remove.setAttribute('aria-label', 'Remove tag ' + name);
        remove.textContent = '×';
        pill.append(link, remove);

        // Read the live list when the save completes so overlapping edits
        // preserve each other's pills and keep untouched links focused.
        const next = Array.from(container.children).find(existing =>
            name.toLowerCase().localeCompare(existing.dataset.tag.toLowerCase()) < 0
        );
        container.insertBefore(pill, next || null);
    }

    function saveTag(el, url, data) {
        // Some APIs take the object ID in the body and require their own auth header.
        const headers = buildApiHeaders();
        el.dispatchEvent(new CustomEvent('tag-request', { bubbles: true, detail: { url, headers, data } }));
        return fetch(url, { method: 'POST', headers, body: JSON.stringify(data) });
    }

    function addTag(el, tagName) {
        tagName = String(tagName || '').trim();
        if (!tagName) return;

        var exists = Array.from(el.querySelectorAll('.tag-pill')).some(function(pill) {
            return pill.dataset.tag.toLowerCase() === tagName.toLowerCase();
        });
        if (exists) return;

        saveTag(el, el.dataset.addUrl, { tag_name: tagName })
        .then(function(response) { return response.json(); })
        .then(function(data) {
            if (data.success) {
                insertTag(el, data.tag_id, data.tag_name);
            }
        })
        .catch(function(err) {
            console.error('Error adding tag:', err);
        });
    }

    function removeTag(el, tagId) {
        saveTag(el, el.dataset.removeUrl, { tag_id: tagId })
        .then(function(response) { return response.json(); })
        .then(function(data) {
            if (data.success) {
                el.querySelector(`.tag-pill[data-tag-id="${CSS.escape(String(tagId))}"]`)?.remove();
            }
        })
        .catch(function(err) {
            console.error('Error removing tag:', err);
        });
    }

    function handleContainerClick(event) {
        var target = event.target;
        var container = target.closest('.tag-editor-inline');
        if (!container) return;

        if (target.classList.contains('tag-remove-btn')) {
            event.stopPropagation();
            event.preventDefault();
            var tagId = target.closest('.tag-pill').dataset.tagId;
            if (tagId) removeTag(container, tagId);
            return;
        }

        if (!target.classList.contains('tag-link')) {
            var input = container.querySelector('input.tag-inline-input-sm');
            if (input) input.focus();
        }
    }

    function handleInputKeydown(event) {
        var input = event.target;
        if (!input || !input.matches('input.tag-inline-input-sm')) return;
        var container = input.closest('.tag-editor-inline');
        if (!container) return;

        var value = input.value.trim();
        if (event.key === 'Enter' || event.keyCode === 13 || event.key === ' ' || event.key === ',') {
            event.preventDefault();
            if (value) {
                value.split(',').forEach(function(tag) { addTag(container, tag.trim()); });
                input.value = '';
            }
        }
    }

    function handleInputFocus(event) {
        var input = event.target;
        if (!input || !input.matches('input.tag-inline-input-sm')) return;
        input.placeholder = 'add tag...';
    }

    function handleInputBlur(event) {
        var input = event.target;
        if (!input || !input.matches('input.tag-inline-input-sm')) return;
        input.placeholder = '+';
    }

    function init() {
        document.addEventListener('click', handleContainerClick);
        document.addEventListener('keydown', handleInputKeydown);
        document.addEventListener('focusin', handleInputFocus);
        document.addEventListener('focusout', handleInputBlur);
        document.addEventListener('tag-deleted', function(event) {
            const id = String(event.detail);
            document.querySelectorAll(`.tag-editor-inline .tag-pill[data-tag-id="${CSS.escape(id)}"]`).forEach(pill => {
                pill.remove();
            });
        });
    }

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', init);
    } else {
        init();
    }
})();

// The form can be replaced by streamed results. Let the browser focus
// the field as it opens. A queued toggle event can steal focus back after
// the user has already moved to a row editor.
document.addEventListener('beforetoggle', event => {
    if (event.newState === 'open' && event.target.matches('.actions-tags-with-buttons')) {
        event.target.querySelector('.tag-inline-input')?.setAttribute('autofocus', '');
    }
}, true);
