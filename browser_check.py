"""Run against the local Streamlit server. Save responsive screenshots for the README."""

from pathlib import Path
from playwright.sync_api import expect, sync_playwright

OUT = Path("outputs")
OUT.mkdir(exist_ok=True)
ROOT = "http://127.0.0.1:8501/"
expect.set_options(timeout=25000)


def click(page, text):
    page.get_by_text(text, exact=True).first.click()


def snapshot(page, name):
    selectors = [".lv-brand img"]
    if name in {"overview", "mobile", "telugu"}:
        selectors.append(".lv-hero img")
    for selector in selectors:
        expect(page.locator(selector)).to_be_visible()
        page.wait_for_function("""selector => {
            const image = document.querySelector(selector);
            return image && image.complete && image.naturalWidth > 0 && image.naturalHeight > 0;
        }""", arg=selector)
    page.evaluate("document.fonts.ready")
    page.mouse.move(1, 1)
    page.screenshot(path=OUT / f"{name}.png", animations="disabled")
    expect(page.locator('[data-testid="stException"]')).to_have_count(0)
    assert page.evaluate("""() => {
        const region = document.querySelector('[data-testid="stMain"]');
        return region && region.scrollWidth <= region.clientWidth + 2;
    }"""), "Horizontal overflow"


def download(page, caption):
    with page.expect_download(timeout=15000) as result:
        click(page, caption)
    return result.value.path().read_text(encoding="utf-8-sig")


def check(page, mobile):
    expect(page.get_by_text("Start practice",exact=True)).to_be_visible()
    expect(page.get_by_text("Worked example",exact=True)).to_be_visible()
    snapshot(page, "mobile" if mobile else "overview")
    if mobile:
        return
    click(page, "Generate an AI study prompt")
    expect(page.get_by_text("AI study prompt · FLAN-T5",exact=False)).to_be_visible(timeout=75000)
    click(page,"Start practice")
    expect(page.get_by_text("Check answers",exact=True)).to_be_visible()
    # Streamlit sends a separate change event for every answer. Verify the
    # server has acknowledged each one, including the very last selection.
    choices = page.locator('label[data-baseweb="radio"]')
    expect(choices).to_have_count(9)
    for i in range(3):
        option = choices.nth(i * 3)
        option.click(position={"x": 10, "y": 12})
        expect(option.locator("input")).to_be_checked()
        expect(page.get_by_text(f"{i+1} of 3 answered", exact=True)).to_be_visible()
    click(page,"Check answers")
    expect(page.get_by_text("Your score",exact=True)).to_be_visible()
    click(page,"View progress")
    expect(page.locator(".js-plotly-plot").first).to_be_visible()
    assert "Equivalent fractions" in download(page,"Download results")
    click(page,"Teacher")
    expect(page.get_by_text("Classroom plan",exact=True)).to_be_visible()
    expect(page.get_by_text("Download plan", exact=True)).to_be_visible()
    page.locator('[data-testid="stMain"]').evaluate("el => el.scrollTop = 0")
    snapshot(page,"teacher")
    assert "openstax.org" in download(page,"Download plan")
    click(page,"Lesson")
    expect(page.get_by_text("Start practice",exact=True)).to_be_visible()
    page.locator('[data-testid="stSelectbox"]').last.locator('[data-baseweb="select"]').click()
    page.get_by_role("option", name="తెలుగు").first.click()
    expect(page.get_by_text("సాధన మొదలుపెట్టండి",exact=True)).to_be_visible()
    expect(page.locator(".lv-hero h1")).to_have_text("సమాన భిన్నాలు")
    expect(page.locator(".lv-hero h1")).to_be_visible()
    page.locator('[data-testid="stMain"]').evaluate("el => el.scrollTop = 0")
    snapshot(page, "telugu")


if __name__ == "__main__":
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        try:
            for size, mobile in [((1380,1140),False), ((390,844),True)]:
                page = browser.new_page(viewport=dict(width=size[0],height=size[1]), reduced_motion="reduce")
                page.set_default_timeout(22000)
                try:
                    page.goto(ROOT)
                    check(page, mobile)
                except Exception:
                    page.screenshot(path=OUT/"diagnostic.png")
                    print(page.locator("body").inner_text()[:2500])
                    raise
                finally:
                    page.close()
        finally:
            browser.close()
