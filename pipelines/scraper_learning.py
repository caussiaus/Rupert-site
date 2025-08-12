from __future__ import annotations

import json
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Dict, List, Optional


@dataclass
class SelectorStat:
    selector: str
    successes: int = 0
    failures: int = 0


@dataclass
class DomainProfile:
    domain: str
    money_selectors: List[SelectorStat]
    date_selectors: List[SelectorStat]
    article_selectors: List[SelectorStat]


class DomainProfileStore:
    def __init__(self, store_path: Path) -> None:
        self.store_path = store_path
        self.store_path.parent.mkdir(parents=True, exist_ok=True)
        self._data: Dict[str, DomainProfile] = {}
        self._load()

    def _load(self) -> None:
        if self.store_path.exists():
            try:
                raw = json.loads(self.store_path.read_text())
                for dom, obj in raw.items():
                    self._data[dom] = DomainProfile(
                        domain=dom,
                        money_selectors=[SelectorStat(**s) for s in obj.get("money_selectors", [])],
                        date_selectors=[SelectorStat(**s) for s in obj.get("date_selectors", [])],
                        article_selectors=[SelectorStat(**s) for s in obj.get("article_selectors", [])],
                    )
            except Exception:
                self._data = {}

    def _save(self) -> None:
        out = {dom: {
            "domain": dom,
            "money_selectors": [asdict(s) for s in prof.money_selectors],
            "date_selectors": [asdict(s) for s in prof.date_selectors],
            "article_selectors": [asdict(s) for s in prof.article_selectors],
        } for dom, prof in self._data.items()}
        self.store_path.write_text(json.dumps(out, indent=2))

    def get_or_create(self, domain: str) -> DomainProfile:
        if domain not in self._data:
            self._data[domain] = DomainProfile(
                domain=domain,
                money_selectors=[SelectorStat(selector="article"), SelectorStat(selector="body")],
                date_selectors=[SelectorStat(selector="time[datetime]"), SelectorStat(selector="meta[property='article:published_time']")],
                article_selectors=[SelectorStat(selector="article"), SelectorStat(selector="main")],
            )
            self._save()
        return self._data[domain]

    def record_result(self, domain: str, kind: str, selector: str, success: bool) -> None:
        prof = self.get_or_create(domain)
        bucket = {
            "money": prof.money_selectors,
            "date": prof.date_selectors,
            "article": prof.article_selectors,
        }.get(kind)
        if bucket is None:
            return
        for stat in bucket:
            if stat.selector == selector:
                if success:
                    stat.successes += 1
                else:
                    stat.failures += 1
                break
        else:
            bucket.append(SelectorStat(selector=selector, successes=1 if success else 0, failures=0 if success else 1))
        # sort by success ratio then successes
        bucket.sort(key=lambda s: (-(s.successes / max(1, s.successes + s.failures)), -s.successes))
        self._save()


