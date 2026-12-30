import os
from pathlib import Path

from django.contrib.auth.models import Permission
from playwright.sync_api import expect, sync_playwright
from taggit.models import Tag, TaggedItem

from django_tag_editor.widgets import TagEditorWidget


def test_tags(live_server):
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_page(viewport={"width": 620, "height": 460})
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        assert page.goto(live_server.url).ok
        assert not page.locator('script[src*="record-picker"]').count()
        field = page.locator(".tag-inline-input")
        field.fill("security,users")
        field.press("Enter")
        field.fill("authentication")
        field.press("Space")
        field.fill("Security")
        field.press(",")
        expect(page.locator("#id_tags")).to_have_value("authentication,security,users")
        field.press("Backspace")
        expect(page.locator("#id_tags")).to_have_value("authentication,security")
        field.fill("users")
        field.press("Enter")
        color = page.locator('[data-tag="security"]').evaluate("el => getComputedStyle(el).backgroundColor")
        assert color != "rgba(0, 0, 0, 0)"
        if output := os.environ.get("SCREENSHOT_DIR"):
            page.locator("main").screenshot(path=Path(output) / "tags.png")
        page.get_by_role("button", name="Save tags").click()
        expect(page.get_by_role("heading")).to_have_text("Django permissions")
        assert page.locator('[data-tag="security"]').evaluate("el => getComputedStyle(el).backgroundColor") == color
        readonly = page.get_by_role("row").filter(has_text="Can delete user")
        expect(readonly.locator("input, button")).to_have_count(0)
        expect(readonly.get_by_role("link")).to_have_count(3)
        for name, values in [
            ("Can add user", ["authentication", "onboarding"]),
            ("Can change user", ["account", "permissions"]),
            ("Can view user", ["users", "read-only"]),
        ]:
            row = page.get_by_role("row").filter(has_text=name)
            inline = row.locator("input")
            for tag in values:
                inline.fill(tag)
                if tag == "authentication":
                    expect(row.locator("datalist option")).to_have_attribute("value", tag)
                inline.press("Enter")
                expect(row.get_by_role("link", name=tag)).to_be_visible()
        page.reload()
        expect(page.get_by_role("link", name="read-only")).to_be_visible()
        if output:
            page.locator("main").screenshot(path=Path(output) / "inline.png")
        row = page.get_by_role("row").filter(has_text="Can add user")
        row.locator('[data-tag="authentication"] button').click()
        expect(row.get_by_role("link", name="authentication")).to_have_count(0)
        page.reload()
        expect(page.get_by_role("link", name="authentication")).to_have_count(1)
        page.get_by_role("link", name="authentication").click()
        expect(page.get_by_role("row")).to_have_count(1)
        expect(readonly).to_be_visible()
        if output:
            page.locator("main").screenshot(path=Path(output) / "filtered.png")
        page.goto(live_server.url)
        page.locator('[data-tag="security"] button').click()
        expect(page.locator("#id_tags")).to_have_value("authentication,users")
        assert not errors
        browser.close()
    permission = Permission.objects.get(codename="delete_user")
    assert set(TaggedItem.tags_for(Permission, permission).values_list("name", flat=True)) == {"authentication", "security", "users"}


def test_scoped_tags(db):
    tag = Tag.objects.create(name="security")
    widget = TagEditorWidget(queryset=Tag.objects.all())
    assert 'data-tag="security"' in widget.render("tags", [tag.pk])
    assert 'data-tag="security"' not in TagEditorWidget(queryset=Tag.objects.none()).render("tags", [tag.pk])
