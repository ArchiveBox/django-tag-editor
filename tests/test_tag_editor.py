import os
from pathlib import Path

from playwright.sync_api import expect, sync_playwright
from projects.models import Project
from taggit.models import Tag, TaggedItem

from django_tag_editor.widgets import TagEditorWidget


def test_tags(live_server):
    # Use project names from github.com/django/django, pallets/flask,
    # psf/requests and pytest-dev/pytest without depending on a live API in CI.
    Project.objects.bulk_create(Project(name=name) for name in ("Django", "Flask", "Requests", "pytest"))
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_page(viewport={"width": 620, "height": 460})
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        assert page.goto(live_server.url).ok
        assert not page.locator('script[src*="record-picker"]').count()
        field = page.locator(".tag-inline-input")
        field.fill("shortlist,web")
        field.press("Enter")
        field.fill("python")
        field.press("Space")
        field.fill("Shortlist")
        field.press(",")
        expect(page.locator("#id_tags")).to_have_value("python,shortlist,web")
        field.press("Backspace")
        expect(page.locator("#id_tags")).to_have_value("python,shortlist")
        field.fill("web")
        field.press("Enter")
        color = page.locator('[data-tag="shortlist"]').evaluate("el => getComputedStyle(el).backgroundColor")
        assert color != "rgba(0, 0, 0, 0)"
        if output := os.environ.get("SCREENSHOT_DIR"):
            page.locator("main").screenshot(path=Path(output) / "tags.png")
        page.get_by_role("button", name="Save tags").click()
        expect(page.get_by_role("heading")).to_have_text("Python projects")
        assert page.locator('[data-tag="shortlist"]').evaluate("el => getComputedStyle(el).backgroundColor") == color
        readonly = page.get_by_role("row").filter(has_text="Django")
        expect(readonly.locator("input, button")).to_have_count(0)
        expect(readonly.get_by_role("link")).to_have_count(3)
        for name, values in [
            ("Flask", ["shortlist", "web"]),
            ("Requests", ["http", "client"]),
            ("pytest", ["python", "testing"]),
        ]:
            row = page.get_by_role("row").filter(has_text=name)
            inline = row.locator("input")
            for tag in values:
                inline.fill(tag)
                if tag == "shortlist":
                    expect(row.locator("datalist option")).to_have_attribute("value", tag)
                inline.press("Enter")
                expect(row.get_by_role("link", name=tag)).to_be_visible()
        page.reload()
        expect(page.get_by_role("link", name="testing")).to_be_visible()
        if output:
            page.locator("main").screenshot(path=Path(output) / "inline.png")
        row = page.get_by_role("row").filter(has_text="Flask")
        row.locator('[data-tag="shortlist"] button').click()
        expect(row.get_by_role("link", name="shortlist")).to_have_count(0)
        page.reload()
        expect(page.get_by_role("link", name="shortlist")).to_have_count(1)
        page.get_by_role("link", name="shortlist").click()
        expect(page.get_by_role("row")).to_have_count(1)
        expect(readonly).to_be_visible()
        if output:
            page.locator("main").screenshot(path=Path(output) / "filtered.png")
        page.goto(live_server.url)
        page.locator('[data-tag="shortlist"] button').click()
        expect(page.locator("#id_tags")).to_have_value("python,web")
        assert not errors
        browser.close()
    project = Project.objects.get(name="Django")
    assert set(TaggedItem.tags_for(Project, project).values_list("name", flat=True)) == {"python", "shortlist", "web"}


def test_scoped_tags(db):
    tag = Tag.objects.create(name="shortlist")
    widget = TagEditorWidget(queryset=Tag.objects.all())
    assert 'data-tag="shortlist"' in widget.render("tags", [tag.pk])
    assert 'data-tag="shortlist"' not in TagEditorWidget(queryset=Tag.objects.none()).render("tags", [tag.pk])
