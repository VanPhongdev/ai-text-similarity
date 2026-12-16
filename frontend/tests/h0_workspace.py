"""Playwright checks for a signed-in H0 admin, using the published aggregates only."""
import json
from pathlib import Path

from playwright.sync_api import expect


def study_flow(page, base):
    folder = Path(__file__).resolve().parents[1] / "src" / "pages"
    final = json.loads((folder / "ai05.json").read_text(encoding="utf-8"))
    study = json.loads((folder / "study.json").read_text(encoding="utf-8"))

    def percent(value):
        return f"{value * 100:.2f}%".replace(".", ",")

    with page.expect_response("**/api/admin/evaluation-results") as response:
        page.goto(base + "/phuong-phap-danh-gia")
    profile = response.value.json()["profile"]
    assert profile["name"] == "h0"
    expect(page.locator(".study-flow")).to_be_visible()
    tabs = page.get_by_role("tab")
    expect(tabs).to_have_count(3)
    page.get_by_text("Thông số đầy đủ", exact=True).press("Enter")
    expect(page.get_by_role("tabpanel")).to_contain_text(str(profile["threshold"]).replace(".", ","))
    tabs.first.press("ArrowRight")
    expect(tabs.nth(1)).to_be_focused()
    for key in ("precision", "recall", "f1", "accuracy"):
        expect(page.locator(f'[data-metric="{key}"] strong')).to_have_text(percent(final[key]))
    for key in ("tp", "fp", "fn", "tn"):
        expect(page.locator(f'[data-kind="{key}"] strong')).to_have_text(str(final[key]))
    expect(page.locator(".study-retrieval b")).to_have_text([percent(final[f"hit{k}"]) for k in (1, 3, 5)])
    expect(page.locator(".study-alert")).to_contain_text(percent(final["fpr"]))
    tabs.nth(1).press("End")
    expect(tabs.last).to_be_focused()
    for metric in ("fpr", "recall"):
        page.locator(".study-legend select").select_option(metric)
        for model, row in study["calibration"]["models"].items():
            bars = page.locator(f'[data-model="{model}"] .study-bar b')
            expect(bars).to_have_text([percent(row["f1"]), percent(row[metric])])
    times = study["performance"]["medianMs"].values()
    expect(page.locator(".study-speed b")).to_have_text([f"{t / 1000:.3f} s".replace(".", ",") for t in times])
    expect(page.locator(".study-posthoc b")).to_have_text(["86,42%", "88,89%", percent(final["f1"])])
    tabs.last.press("Home")
    expect(tabs.first).to_be_focused()
