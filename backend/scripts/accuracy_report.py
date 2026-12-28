"""YZ ön denetiminin etiketli belgelerdeki başarısı (madde madde).

Klasörde *.pdf ve labels.json olmalı (make_fake_ek1.py üretir; gerçek değerlendirmede komisyon etiketler).

  uv run python scripts/accuracy_report.py data/fake_ek1 --provider fake     # boru hattı denetimi
  uv run python scripts/accuracy_report.py data/fake_ek1 --provider claude   # gerçek model (API çağrısı, ücretli)

"belirsiz" çıkan karar hata sayılmaz, ayrı sütunda komisyona düşen olarak gösterilir.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.ai import ExtractionError, run_ai_audit  # noqa: E402
from app.ai.gemini import GeminiExtractor  # noqa: E402
from app.ai.extractor import ClaudeExtractor, FakeExtractor  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("folder", type=Path)
    ap.add_argument("--provider", choices=["fake", "claude", "gemini"], default="fake")
    ap.add_argument("--json", type=Path, help="ayrıntılı sonuçları bu dosyaya yaz")
    args = ap.parse_args()

    meta = json.loads((args.folder / "labels.json").read_text(encoding="utf-8"))
    upload = date.fromisoformat(meta["yukleme_tarihi"])
    extractor = {"fake": lambda: FakeExtractor(folder=args.folder), "claude": ClaudeExtractor,
                 "gemini": GeminiExtractor}[args.provider]()

    stats: dict[int, dict[str, int]] = defaultdict(lambda: {"dogru": 0, "hata": 0, "belirsiz": 0})
    misses, details, failed_docs = [], {}, []
    for name, doc in sorted(meta["belgeler"].items()):
        try:
            res = run_ai_audit((args.folder / name).read_bytes(), upload, extractor)
        except ExtractionError as e:
            failed_docs.append((name, str(e)))
            continue
        got = {r.rule_no: r for r in res.results}
        details[name] = {str(k): {"beklenen": v, "bulunan": got[int(k)].verdict.value, "gerekce": got[int(k)].reason}
                         for k, v in doc["labels"].items()}
        for k, expected in doc["labels"].items():
            r = got[int(k)]
            if r.verdict.value == "belirsiz":
                stats[int(k)]["belirsiz"] += 1
            elif r.verdict.value == expected:
                stats[int(k)]["dogru"] += 1
            else:
                stats[int(k)]["hata"] += 1
                misses.append((name, int(k), expected, r.verdict.value, r.reason))

    print(f"Sağlayıcı: {args.provider}   belge: {len(details)}/{len(meta['belgeler'])}\n")
    print(f"{'Madde':>5} {'doğru':>6} {'hata':>5} {'belirsiz':>9} {'isabet':>7}")
    total = {"dogru": 0, "hata": 0, "belirsiz": 0}
    for no in sorted(stats):
        s = stats[no]
        decided = s["dogru"] + s["hata"]
        acc = f"{100 * s['dogru'] / decided:.0f}%" if decided else "-"
        print(f"{no:>5} {s['dogru']:>6} {s['hata']:>5} {s['belirsiz']:>9} {acc:>7}")
        for key in total:
            total[key] += s[key]
    decided = total["dogru"] + total["hata"]
    print(f"\nToplam: {total['dogru']}/{decided} isabet"
          + (f" (%{100 * total['dogru'] / decided:.1f})" if decided else "")
          + f", {total['belirsiz']} karar komisyona bırakıldı.")
    for name, no, exp, got, why in misses:
        print(f"  HATA {name} madde {no}: beklenen {exp}, bulunan {got} — {why}")
    for name, err in failed_docs:
        print(f"  OKUNAMADI {name}: {err}")
    if args.json:
        args.json.write_text(json.dumps(details, ensure_ascii=False, indent=1), encoding="utf-8")
    return 1 if failed_docs else 0


if __name__ == "__main__":
    raise SystemExit(main())
