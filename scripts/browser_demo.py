"""Run all browser demo paths against an already-running ModelWatch instance."""

import argparse
import os
from pathlib import Path

from playwright.sync_api import expect, sync_playwright


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://127.0.0.1:8085")
    parser.add_argument("--screenshot", type=Path)
    args = parser.parse_args()

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="msedge" if os.name == "nt" else None)
        page = browser.new_page(viewport={"width": 1440, "height": 960})
        page.goto(args.url)
        expect(page.locator("#reference-f1")).not_to_have_text("—")
        for button, expected in [
            ("Run healthy batch", "No drift detected"),
            ("Run drift batch", "Input drift"),
            ("Run degradation batch", "Performance down"),
        ]:
            page.get_by_role("button", name=button).click()
            expect(page.locator("#health")).to_have_text(expected)
            expect(page.locator("#charts article")).to_have_count(5)
            print(f"{button}: {expected}")

        page.locator("#csv").set_input_files(
            {"name": "invalid.csv", "mimeType": "text/csv", "buffer": b"wrong,headers\n1,2\n"}
        )
        page.get_by_role("button", name="Analyze CSV").click()
        expect(page.locator("#activity")).to_contain_text("documented feature columns")
        sample = page.request.get(f"{args.url}/api/sample/healthy").body()
        unlabeled = b"\n".join(line.rsplit(b",", 1)[0] for line in sample.splitlines())
        page.locator("#csv").set_input_files(
            {"name": "unlabeled.csv", "mimeType": "text/csv", "buffer": unlabeled}
        )
        page.get_by_role("button", name="Analyze CSV").click()
        expect(page.locator("#source")).to_have_text("Uploaded CSV")
        expect(page.locator("#notice")).to_contain_text("accuracy is unavailable")
        page.get_by_role("button", name="Reset view").click()
        expect(page.locator("#health")).to_have_text("Reference view")
        page.get_by_role("button", name="Score transaction").click()
        expect(page.locator("#prediction-result")).to_contain_text("model score")

        page.get_by_role("button", name="Run drift batch").click()
        expect(page.locator("#health")).to_have_text("Input drift")
        if args.screenshot:
            args.screenshot.parent.mkdir(parents=True, exist_ok=True)
            page.evaluate("window.scrollTo({top:0,behavior:'instant'})")
            page.screenshot(path=args.screenshot, full_page=True)
        page.set_viewport_size({"width": 390, "height": 844})
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
        print("Invalid upload, unlabeled batch, reset, inference and mobile width passed.")


if __name__ == "__main__":
    main()
