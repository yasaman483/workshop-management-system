import os
from pathlib import Path

REPORTS = Path(os.environ.get("CI_REPORT_DIR", "test-reports"))


def launch(playwright):
    return playwright.chromium.launch(
        headless=True, executable_path=os.getenv("CI_CHROMIUM") or None
    )


def pick(page, label, value):
    field = page.get_by_label(label, exact=True)
    field.fill(value)
    page.get_by_role("listbox").get_by_role(
        "option", name=value, exact=True
    ).first.click()
