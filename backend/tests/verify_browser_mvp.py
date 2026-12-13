"""Automated headless Chrome verification for the Phase 0 GeneBridge AI MVP."""

import sys
from playwright.sync_api import sync_playwright


def run_browser_verification():
    console_errors = []
    page_errors = []
    failed_requests = []

    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path=r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            headless=True,
        )
        context = browser.new_context(accept_downloads=True, viewport={"width": 1440, "height": 900})
        page = context.new_page()

        page.on(
            "console",
            lambda msg: console_errors.append(msg.text) if msg.type == "error" else None,
        )
        page.on("pageerror", lambda err: page_errors.append(str(err)))
        page.on(
            "response",
            lambda res: failed_requests.append(f"{res.status} {res.url}")
            if res.status >= 400 and "/api/" in res.url
            else None,
        )

        # 1. Protected route redirects to /login
        page.goto("http://127.0.0.1:5173/", wait_until="networkidle")
        assert "/login" in page.url, f"Expected redirect to /login, got {page.url}"
        assert page.locator("text=dr.sharma@genebridge.demo").is_visible()

        # 2. One-click demo doctor login
        page.click("text=One-Click Demo Doctor Login")
        page.wait_for_url("http://127.0.0.1:5173/", timeout=10000)
        page.wait_for_selector("text=Clinical Genetics Dashboard", timeout=10000)

        # Verify KPI stats loaded from backend
        page.wait_for_selector("text=Priya Nair", timeout=10000)
        assert page.locator("text=Total Patients").is_visible()
        assert page.locator("text=Priya Nair").first.is_visible()

        # 3. Patients CRUD check (navigate -> search -> add -> delete)
        page.click("nav >> text=Patients")
        page.wait_for_url("**/patients")
        page.wait_for_selector("text=Patient Management")
        page.click("button:has-text('Add Patient')")
        page.wait_for_selector("text=Register New Patient", timeout=5000)
        page.locator("div.fixed form input").nth(1).fill("Playwright Test Patient")
        page.click("button:has-text('Create Patient')")
        page.wait_for_selector("text=Playwright Test Patient", timeout=10000)

        # Open View Details for Playwright Test Patient
        row = page.locator("tr", has_text="Playwright Test Patient")
        row.locator("a:has-text('View Details')").click()
        page.wait_for_selector("text=Playwright Test Patient", timeout=10000)

        # Go back to Patients and delete the synthetic test patient
        page.click("nav >> text=Patients")
        page.wait_for_selector("tr:has-text('Playwright Test Patient')")
        page.locator("tr", has_text="Playwright Test Patient").locator("button[title='Delete patient']").click()
        page.click("button:has-text('Delete Record')")
        page.wait_for_timeout(500)
        assert page.locator("tr", has_text="Playwright Test Patient").count() == 0

        # 4. Family Genetic Tree check
        page.click("nav >> text=Family Genetic Tree")
        page.wait_for_url("**/family-tree")
        page.wait_for_selector("text=Generation 1 — Grandparents")
        assert page.get_by_text("Maternal Lineage", exact=True).is_visible()
        assert page.get_by_text("Paternal Lineage", exact=True).is_visible()

        # 5. Genetic Risk Analysis (Aa x Aa and Unknown status)
        page.click("nav >> text=Genetic Risk Analysis")
        page.wait_for_url("**/genetic-analysis")
        page.wait_for_selector("text=Mendelian Genetic Risk Analysis")

        # Set Mother=carrier, Father=carrier, uncheck save to keep seeded DB clean
        page.locator("main input[type='checkbox']").uncheck()
        selects = page.locator("main form select")
        selects.nth(1).select_option("beta_thalassemia")
        selects.nth(2).select_option("carrier")
        selects.nth(3).select_option("carrier")
        page.click("button:has-text('Calculate Mendelian Risk')")
        page.wait_for_selector("text=Visual Punnett Square", timeout=10000)
        assert page.locator("text=25%").first.is_visible()
        assert page.locator("text=50%").first.is_visible()

        # Test Unknown status guardrail
        selects.nth(3).select_option("unknown")
        page.click("button:has-text('Calculate Mendelian Risk')")
        page.wait_for_selector("text=Insufficient Genetic Information", timeout=10000)

        # 6. AI Assistant check
        page.click("nav >> text=AI Assistant")
        page.wait_for_url("**/assistant")
        page.wait_for_selector("text=Demo Reference Mode")
        page.click("button:has-text('Explain the possible inheritance risk.')")
        page.wait_for_selector("text=Evidence Citations", timeout=10000)

        # 7. Assessment Reports & PDF download check
        page.click("nav >> text=Assessment Reports")
        page.wait_for_url("**/reports")
        page.wait_for_selector("text=Educational decision-support prototype. Not a diagnostic report.")
        with page.expect_download(timeout=15000) as download_info:
            page.click("button:has-text('Download PDF Report')")
        download = download_info.value
        assert download.suggested_filename.endswith(".pdf")

        # 8. Settings check
        page.click("nav >> text=Settings")
        page.wait_for_url("**/settings")
        page.wait_for_selector("text=Doctor Profile & System Settings")

        browser.close()

    assert not console_errors, f"Console errors observed: {console_errors}"
    assert not page_errors, f"Page errors observed: {page_errors}"
    assert not failed_requests, f"Failed API requests observed: {failed_requests}"
    print("PHASE 0 BROWSER E2E VERIFICATION PASSED: All 8 MVP modules + PDF download verified with 0 errors.")


if __name__ == "__main__":
    import traceback
    try:
        run_browser_verification()
    except Exception as exc:
        traceback.print_exc()
        sys.exit(1)
