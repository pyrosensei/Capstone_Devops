"""Exercise the SignalTrace workspace in Chromium or Edge against a running lab."""

import argparse
import os
from pathlib import Path
from uuid import uuid4

from playwright.sync_api import expect, sync_playwright


def walk(page, base_url, password, screenshots):
    page_errors = []
    console_errors = []
    page.on("pageerror", lambda error: page_errors.append(str(error)))
    page.on("console", lambda message: console_errors.append(message.text) if message.type == "error" else None)
    page.goto(base_url)
    expect(page.locator("#reference-f1")).to_have_text("24.0%")
    expect(page.locator("#api-state")).to_have_text("API ready")
    if screenshots:
        page.screenshot(path=screenshots / "signaltrace-overview.png", animations="disabled")

    for label, result in [("Run healthy batch", "No drift detected"),
                          ("Run drift batch", "Input drift"),
                          ("Run degradation batch", "Performance down")]:
        page.get_by_role("link", name="Demo Lab", exact=True).click()
        page.get_by_role("button", name=label).click()
        expect(page.locator("#lab-health")).to_have_text(result)
        page.get_by_role("link", name="View analysis").click()
        expect(page.locator("#feature-tabs button")).to_have_count(5)
        expect(page.locator("#confusion table")).to_have_count(2)
        if result == "Input drift":
            expect(page.locator("#notice")).to_contain_text("F1 is higher")
            expect(page.locator("#feature-tabs .shifted")).to_have_count(3)
            page.get_by_role("button", name="Frequency (drift detected)").click()
            expect(page.locator("#charts h3")).to_have_text("Transactions in 24 hours")
            page.locator("#charts .bin").first.focus()
            expect(page.locator(".bin-readout")).to_contain_text("Reference")
            page.locator("#charts .bin").first.click()
            expect(page.locator("#charts .bin").first).to_have_attribute("aria-pressed", "true")
            page.get_by_text("First 12 prediction scores", exact=True).click()
            expect(page.locator("#batch-score-list")).to_contain_text("%")
            page.get_by_role("button", name="Amount (drift detected)").click()
            if screenshots:
                page.locator("#charts .bin").last.click()
                page.evaluate("window.scrollTo(0, 0)")
                page.screenshot(path=screenshots / "signaltrace-drift.png", full_page=True, animations="disabled")
        if result == "Performance down":
            expect(page.locator("#feature-tabs .shifted")).to_have_count(0)
            expect(page.get_by_role("row", name="F1").get_by_role("cell").last).to_have_text("0.0%")
        print(f"{label}: {result}")

    page.get_by_role("link", name="Demo Lab", exact=True).click()
    page.get_by_text("Required columns and sample files").click()
    with page.expect_download() as download_info:
        page.get_by_role("link", name="Healthy CSV").click()
    sample = download_info.value.path().read_bytes()
    for scenario in ("drift", "degraded"):
        assert page.request.get(f"{base_url}/api/sample/{scenario}").ok
    upload = page.locator("#csv")
    upload.set_input_files({"name": "invalid.csv", "mimeType": "text/csv", "buffer": b"wrong,headers\n1,2\n"})
    page.get_by_role("button", name="Analyze CSV").click()
    expect(page.locator("#activity")).to_contain_text("documented feature columns")
    for has_labels in (True, False):
        raw = sample if has_labels else b"\n".join(line.rsplit(b",", 1)[0] for line in sample.splitlines())
        upload.set_input_files({"name": "transactions.csv", "mimeType": "text/csv", "buffer": raw})
        page.get_by_role("button", name="Analyze CSV").click()
        expect(page.locator("#activity")).to_contain_text("600 transactions from your CSV")
        page.get_by_role("link", name="View analysis").click()
        expect(page.locator("#confusion table")).to_have_count(2 if has_labels else 1)
        if not has_labels:
            expect(page.locator("#notice")).to_contain_text("unavailable without ground-truth labels")
        page.get_by_role("link", name="Demo Lab", exact=True).click()
    page.get_by_role("button", name="Reset view").click()
    expect(page.locator("#activity")).to_have_text("Reference view restored.")
    page.get_by_role("link", name="Overview", exact=True).click()
    expect(page.locator("#health")).to_have_text("Reference view")

    page.get_by_role("link", name="Live Prediction", exact=True).click()
    page.get_by_role("spinbutton", name="Amount").fill("-1")
    page.get_by_role("button", name="Score transaction").click()
    assert not page.locator("[name=amount]").evaluate("(input) => input.validity.valid")
    page.get_by_role("spinbutton", name="Amount").fill("215")
    page.get_by_role("button", name="Score transaction").click()
    expect(page.locator("#prediction-result")).to_contain_text("model score")
    expect(page.locator("#risk")).to_be_visible()
    page.get_by_role("link", name="Model Information", exact=True).click()
    expect(page.locator("#model-meta")).to_contain_text("LogisticRegression")
    page.get_by_role("link", name="System Health", exact=True).click()
    page.get_by_role("button", name="Refresh").click()
    expect(page.locator("#system-metrics")).to_contain_text("Mean request latency")
    expect(page.locator(".latency-sample").first).to_be_visible()

    page.get_by_role("link", name="Drift Policies", exact=True).click()
    if password:
        name = f"Browser policy {uuid4().hex[:8]}"
        for secret, expected in [(password + "-invalid", "Incorrect operator password"),
                                 (password, "Signed in as operator.")]:
            page.get_by_label("Operator password").fill(secret)
            page.get_by_role("button", name="Sign in").click()
            expect(page.locator("#policy-status")).to_contain_text(expected)
        policy = page.get_by_label("Policy to edit")
        page.get_by_role("textbox", name="Name", exact=True).fill(name)
        page.get_by_role("button", name="Save new policy").click()
        expect(page.locator("#policy-status")).to_have_text("Policy created.")
        identifier = policy.input_value()
        page.get_by_role("textbox", name="Name", exact=True).fill(f"{name} edited")
        page.get_by_role("spinbutton", name="p-value threshold").fill("0.02")
        page.get_by_role("button", name="Update selected").click()
        expect(page.locator("#policy-status")).to_have_text("Policy updated.")
        expect(page.locator("#policy-summary")).to_contain_text("p < 0.02")
        page.get_by_role("link", name="Demo Lab", exact=True).click()
        page.get_by_label("Drift policy").select_option(identifier)
        upload.set_input_files({"name": "transactions.csv", "mimeType": "text/csv", "buffer": sample})
        page.get_by_role("button", name="Analyze CSV").click()
        expect(page.locator("#activity")).to_contain_text("600 transactions")
        page.get_by_role("link", name="View analysis").click()
        expect(page.locator(".ks")).to_contain_text("must be below 0.02")
        page.get_by_role("link", name="Drift Policies", exact=True).click()
        page.get_by_role("button", name="Delete selected").click()
        expect(page.locator("#policy-status")).to_have_text("Policy deleted.")
        expect(policy.locator(f"option[value='{identifier}']")).to_have_count(0)
        page.get_by_role("button", name="Sign out").click()
        expect(page.locator("#operator")).to_be_visible()
        print("Operator rejection, sign-in, create/read/update, apply to CSV, delete and sign-out passed.")
    else:
        print("Operator browser flows require --password-file.")
    assert page_errors == [], page_errors
    unexpected = [error for error in console_errors if "status of 422" not in error and "status of 401" not in error]
    assert unexpected == [], unexpected
    print("Navigation, downloads, labeled/unlabeled/invalid CSV, reset, prediction and console checks passed.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://127.0.0.1:8085")
    parser.add_argument("--screenshot", type=Path)
    parser.add_argument("--password-file", type=Path)
    args = parser.parse_args()
    if args.screenshot:
        args.screenshot.mkdir(parents=True, exist_ok=True)
    password = args.password_file.read_text().strip() if args.password_file else None
    with sync_playwright() as playwright:
        # Headless Linux runners need the sandbox disabled. An explicit binary
        # is useful where only the chromium headless shell is installed.
        browser = playwright.chromium.launch(
            channel="msedge" if os.name == "nt" else None,
            executable_path=os.getenv("PLAYWRIGHT_CHROMIUM_EXECUTABLE"),
            args=[] if os.name == "nt" else ["--no-sandbox", "--disable-dev-shm-usage", "--disable-gpu"],
        )
        desktop = browser.new_page(viewport={"width": 1440, "height": 960})
        walk(desktop, args.url, password, args.screenshot)
        mobile = browser.new_page(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True,
                                  device_scale_factor=1)
        mobile.goto(args.url)
        expect(mobile.locator("#api-state")).to_have_text("API ready")
        for label in ("Demo Lab", "Drift Explorer", "Live Prediction", "Model Information",
                      "System Health", "Drift Policies", "Overview"):
            mobile.get_by_role("button", name="Menu").click()
            mobile.locator("#rail").get_by_role("link", name=label, exact=True).click()
            expect(mobile.locator("#crumb")).to_have_text(label)
            assert mobile.evaluate("document.documentElement.scrollWidth <= window.innerWidth"), label
        if args.screenshot:
            mobile.screenshot(path=args.screenshot / "signaltrace-mobile.png", full_page=True, animations="disabled")
        print("Mobile menu, every view and layout width passed.")


if __name__ == "__main__":
    main()
