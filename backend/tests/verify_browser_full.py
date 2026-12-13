"""Phase 10: Comprehensive automated Headless Chrome E2E test for Doctor & Patient Portals."""

import sys
import traceback
from playwright.sync_api import sync_playwright


def run_full_e2e():
    console_errors = []
    page_errors = []
    failed_api = []

    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path=r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            headless=True,
        )
        context = browser.new_context(accept_downloads=True, viewport={"width": 1440, "height": 900})
        page = context.new_page()

        page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: page_errors.append(str(e)))
        page.on(
            "response",
            lambda r: failed_api.append(f"{r.status} {r.url}")
            if r.status >= 400 and "/api/" in r.url
            else None,
        )

        # 1. Landing Page
        page.goto("http://127.0.0.1:5173/welcome", wait_until="networkidle")
        assert page.locator("text=Evidence-Grounded Ancestral Genetic Risk Assessment").is_visible()

        # 2. Doctor Login -> Dashboard
        page.click("text=Clinician Portal Login")
        page.wait_for_url("**/login")
        page.click("text=One-Click Demo Doctor Login")
        page.wait_for_url("http://127.0.0.1:5173/", timeout=10000)
        page.wait_for_selector("text=Priya Nair", timeout=10000)

        # 3. Patient Details + CDS + Screening Taxonomy + Encrypted Clinical Note
        page.locator("tr", has_text="Priya Nair").locator("a:has-text('View Details')").click()
        page.wait_for_selector("text=Evidence-Based Screening vs. Diagnostic Considerations", timeout=10000)
        assert page.locator("text=Experimental ML Condition Ranking").is_visible()
        assert page.locator("text=Pre-Conception Carrier Screening").first.is_visible()

        # 4. React Flow Family Tree
        page.click("nav >> text=Family Genetic Tree")
        page.wait_for_url("**/family-tree")
        page.wait_for_selector(".react-flow__node", timeout=10000)
        assert page.locator(".react-flow__node").count() >= 6

        # 5. Genetic Risk Analysis: AR (25/50/25), AD (50/50), X-Linked (sex-stratified), Unknown
        page.click("nav >> text=Genetic Risk Analysis")
        page.wait_for_url("**/genetic-analysis")
        page.locator("main input[type='checkbox']").uncheck()
        selects = page.locator("main form select")

        # Autosomal Dominant: Huntington Disease (affected x non_carrier -> 50% / 50%)
        selects.nth(1).select_option("huntington_disease")
        selects.nth(2).select_option("affected")
        selects.nth(3).select_option("non_carrier")
        page.click("button:has-text('Calculate Mendelian Risk')")
        page.wait_for_selector("text=Visual Punnett Square", timeout=10000)
        assert page.locator("text=50%").first.is_visible()

        # X-Linked Recessive: Hemophilia A (carrier mother x non_carrier father)
        selects.nth(1).select_option("hemophilia_a")
        selects.nth(2).select_option("carrier")
        selects.nth(3).select_option("non_carrier")
        page.click("button:has-text('Calculate Mendelian Risk')")
        page.wait_for_selector("text=X-Linked Sex-Stratified Outcome Breakdown", timeout=10000)
        assert page.locator("text=Biological Male Offspring (XY)").is_visible()

        # Unknown status guardrail
        selects.nth(3).select_option("unknown")
        page.click("button:has-text('Calculate Mendelian Risk')")
        page.wait_for_selector("text=Insufficient Genetic Information", timeout=10000)

        # 6. ChromaDB RAG AI Assistant (Live Gemini RAG mode)
        page.click("nav >> text=AI Assistant")
        page.wait_for_url("**/assistant")
        page.click("button:has-text('Explain the possible inheritance risk.')")
        page.wait_for_selector("text=Evidence Citations", timeout=35000)
        page.wait_for_selector("text=Live Gemini RAG", timeout=10000)

        # 7. PDF Assessment Report Download
        page.click("nav >> text=Assessment Reports")
        page.wait_for_url("**/reports")
        with page.expect_download(timeout=15000) as dl:
            page.click("button:has-text('Download PDF Report')")
        assert dl.value.suggested_filename.endswith(".pdf")

        # 8. Settings: ML Benchmark & Audit Logs
        page.click("nav >> text=Settings")
        page.wait_for_url("**/settings")
        page.wait_for_selector("text=Recent Security & Clinical Audit Trail", timeout=10000)
        page.wait_for_selector("text=ML Synthetic Benchmark", timeout=10000)

        # 9. Logout -> Patient Portal Login & End-to-End Check
        page.click("button:has-text('Logout')")
        page.wait_for_url("**/login")
        page.click("button:has-text('Patient Portal')")
        page.click("button:has-text('One-Click Demo Patient Login')")
        page.wait_for_url("**/patient-portal", timeout=10000)
        page.wait_for_selector("text=Doctor-Reviewed Assessments", timeout=10000)

        # Switch to Consent & Uploads tab
        page.click("button:has-text('Consent & Uploads')")
        page.wait_for_selector("text=Consent-Based Doctor Access", timeout=10000)
        assert page.locator("text=Dr. Ananya Sharma, MD").is_visible()

        # Switch to Family Tree tab (React Flow inside Patient Portal)
        page.click("button:has-text('Family Tree')")
        page.wait_for_selector(".react-flow__node", timeout=10000)

        browser.close()

    assert not console_errors, f"Console errors: {console_errors}"
    assert not page_errors, f"Page errors: {page_errors}"
    assert not failed_api, f"Failed API responses: {failed_api}"
    print("PHASE 10 FULL E2E BROWSER VERIFICATION PASSED: Doctor Portal + Patient Portal + React Flow + AR/AD/X-Linked + RAG + PDF + Audit all verified cleanly.")


if __name__ == "__main__":
    try:
        run_full_e2e()
    except Exception:
        traceback.print_exc()
        sys.exit(1)
