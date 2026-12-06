#!/usr/bin/env python3
"""Ubah ekspor data LinkedIn (Shares.csv) menjadi draf tulisan Hugo.

Cara pakai:
  1. LinkedIn → Settings & Privacy → Data privacy → Get a copy of your data
     → pilih "Posts" (atau unduh semua). Tunggu email, lalu unduh ZIP-nya.
  2. Ekstrak, cari file Shares.csv.
  3. Jalankan:
       python3 scripts/linkedin_to_hugo.py path/ke/Shares.csv
     Opsi:
       --min-chars 300   lewati postingan pendek (default 200 karakter)
       --publish         langsung terbit (default: draft: true supaya dicek dulu)

Hasilnya ditulis ke content/tulisan/<tanggal>-<judul>/index.md.
File yang sudah ada tidak ditimpa, jadi skrip aman dijalankan berulang.
"""
import argparse
import csv
import re
import sys
import unicodedata
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "content" / "tulisan"

# Format hashtag lama di ekspor LinkedIn: {hashtag|\#|namatag}
LEGACY_TAG = re.compile(r"\{hashtag\|\\?#\|([^}]+)\}")
HASHTAG = re.compile(r"(?<![\w/])#([\wÀ-￿]+)")


def slugify(text: str, maxlen: int = 60) -> str:
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    text = re.sub(r"[^\w\s-]", "", text.lower())
    text = re.sub(r"[\s_-]+", "-", text).strip("-")
    return text[:maxlen].rstrip("-") or "tulisan"


def clean_body(text: str) -> str:
    text = LEGACY_TAG.sub(r"#\1", text)
    # LinkedIn kadang menggandakan tanda kutip di ekspor
    text = text.replace('""', '"').strip().strip('"').strip()
    # Pertahankan baris baru tunggal sebagai baris baru di Markdown
    lines = [ln.rstrip() for ln in text.splitlines()]
    return "\n".join(ln + "  " if ln else "" for ln in lines).strip()


def make_title(body: str) -> str:
    first = next((ln.strip() for ln in body.splitlines() if ln.strip()), "Tanpa judul")
    first = re.sub(r"\s+", " ", HASHTAG.sub("", first)).strip(" -–—:")
    if len(first) > 80:
        first = first[:77].rsplit(" ", 1)[0] + "…"
    return first or "Tanpa judul"


def yaml_str(s: str) -> str:
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'


WIB = timezone(timedelta(hours=7))


def parse_date(s: str) -> datetime:
    """Tanggal di ekspor LinkedIn dalam UTC; dikonversi ke WIB."""
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%m/%d/%y, %I:%M %p", "%Y-%m-%d"):
        try:
            return datetime.strptime(s.strip(), fmt).replace(tzinfo=timezone.utc).astimezone(WIB)
        except ValueError:
            pass
    raise ValueError(f"format tanggal tidak dikenali: {s!r}")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("csv", type=Path, help="path ke Shares.csv")
    ap.add_argument("--min-chars", type=int, default=200)
    ap.add_argument("--publish", action="store_true")
    args = ap.parse_args()

    made = skipped_short = skipped_exist = 0
    with args.csv.open(newline="", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            raw = (row.get("ShareCommentary") or "").strip()
            if len(raw) < args.min_chars:
                skipped_short += 1
                continue
            if (row.get("Visibility") or "MEMBER_NETWORK").upper() not in ("MEMBER_NETWORK", "PUBLIC", ""):
                skipped_short += 1  # mis. hanya untuk koneksi tertentu
                continue
            try:
                dt = parse_date(row.get("Date", ""))
            except ValueError as e:
                print("lewati:", e, file=sys.stderr)
                continue

            body = clean_body(raw)
            title = make_title(body)
            tags = sorted({t.lower() for t in HASHTAG.findall(body)})[:8]
            folder = OUT / f"{dt:%Y-%m-%d}-{slugify(title)}"
            if folder.exists():
                skipped_exist += 1
                continue

            fm = [
                "---",
                f"title: {yaml_str(title)}",
                f"date: {dt.isoformat()}",
                f"draft: {'false' if args.publish else 'true'}",
                f"tags: [{', '.join(yaml_str(t) for t in tags)}]",
                'categories: ["LinkedIn"]',
            ]
            if row.get("ShareLink"):
                fm.append(f"linkedin: {yaml_str(row['ShareLink'].strip())}")
            fm.append("---")

            extra = []
            if row.get("SharedUrl", "").strip():
                extra.append(f"\n\nTautan yang dibagikan: <{row['SharedUrl'].strip()}>")
            if row.get("ShareLink", "").strip():
                extra.append(f"\n\n---\n*Pertama kali terbit di [LinkedIn]({row['ShareLink'].strip()}).*")
            if row.get("MediaUrl", "").strip():
                extra.append("\n\n<!-- TODO: postingan asli punya gambar/media; unduh dan taruh di folder ini -->")

            folder.mkdir(parents=True)
            (folder / "index.md").write_text("\n".join(fm) + "\n\n" + body + "".join(extra) + "\n", encoding="utf-8")
            made += 1

    print(f"Dibuat: {made} | dilewati (pendek/terbatas): {skipped_short} | sudah ada: {skipped_exist}")
    if made and not args.publish:
        print("Semua dibuat sebagai draft. Cek dengan `hugo server -D`, lalu ubah draft: false untuk yang mau diterbitkan.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
