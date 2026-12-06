"""Record the real local UI. Optional scenarios JSON lists [reference, candidate, verdict]."""
import argparse
import csv
import io
import json
from pathlib import Path
import re
import subprocess
import tempfile
import imageio_ffmpeg
from playwright.sync_api import sync_playwright, expect

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://127.0.0.1:8502")
    parser.add_argument("--scenarios", type=Path)
    parser.add_argument("--out", type=Path, default=Path("demo"))
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    scenarios = (json.loads(args.scenarios.read_text(encoding="utf-8-sig")) if args.scenarios else
                 [["Atelier A", "Atelier C", "REJECT"], ["Atelier A", "Atelier B", "RECOMMEND"],
                  ["Atelier A", "Atelier D", "EVALUATE"]])
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True)
        ctx = browser.new_context(viewport={"width": 1600, "height": 1000}, record_video_dir=tmp,
                                  record_video_size={"width": 1600, "height": 1000})
        page = ctx.new_page()
        page.goto(args.url)
        page.get_by_text("Examiner une candidate", exact=True).wait_for(timeout=90000)
        def pick(label, model):
            field = page.get_by_role("combobox", name=label, exact=True)
            marker = re.compile(r"(?:^| · )" + re.escape(model) + r" \|")
            if not marker.search(field.input_value()):
                option = page.get_by_role("option").filter(has_text=marker)
                for attempt in range(3):
                    field.click()
                    field.fill(model)
                    try:
                        expect(option).to_have_count(1, timeout=3500)
                        break
                    except AssertionError:
                        if attempt==2:
                            raise
                        field.press("Escape")
                option.click()
            expect(field).to_have_value(marker)

        page.wait_for_timeout(2200)
        volume = page.get_by_role("spinbutton", name="Requêtes sur la période")
        volume.fill("100000")
        volume.press("Enter")
        for src, dst, verdict in scenarios:
            pick("Configuration actuelle", src)
            page.wait_for_timeout(1000)
            pick("Examiner une candidate", dst)
            heading = page.get_by_text("Verdict candidate : " + verdict, exact=True)
            expect(heading).to_be_visible(timeout=15000)
            if verdict == "REJECT":
                tolerance = page.get_by_role("spinbutton", name="Régression tolérée (points)")
                tolerance.fill("15")
                tolerance.press("Enter")
                page.wait_for_timeout(1200)
                expect(page.get_by_role("combobox", name="Examiner une candidate", exact=True)).to_have_value(
                    re.compile(r"(?:^| · )" + re.escape(dst) + r" \|"))
                page.wait_for_timeout(2200)
                tolerance.fill("0")
                tolerance.press("Enter")
                expect(heading).to_be_visible(timeout=15000)
            heading.scroll_into_view_if_needed()
            page.wait_for_timeout(3200)
            page.screenshot(path=args.out / (verdict + ".png"))
            page.get_by_text("Variation par requête", exact=False).scroll_into_view_if_needed()
            page.wait_for_timeout(2300)
            button = page.get_by_text("Exporter la comparaison CSV", exact=True)
            button.scroll_into_view_if_needed()
            page.wait_for_timeout(3000)
            with page.expect_download() as download:
                button.click()
            saved = args.out / (verdict + ".csv")
            download.value.save_as(saved)
            rows = list(csv.DictReader(io.StringIO(saved.read_text(encoding="utf-8-sig"))))
            assert rows and all(r["verdict"] == verdict and r["configuration"].startswith(src + " |")
                                and r["alternative"].startswith(dst + " |") for r in rows)
            page.evaluate("window.scrollTo(0,0); document.querySelector('section.stMain')?.scrollTo(0,0)")
        video = page.video
        ctx.close()
        browser.close()
        subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-loglevel", "error", "-y", "-i",
                        str(video.path()), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-movflags",
                        "+faststart", str(args.out / "Demonstration.mp4")], check=True)

if __name__ == "__main__":
    main()
