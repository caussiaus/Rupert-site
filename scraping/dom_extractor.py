from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Optional

from bs4 import BeautifulSoup


@dataclass
class Extracted:
    money_cad: Optional[float]
    province: Optional[str]
    date_iso: Optional[str]
    url: str


_MONEY = re.compile(r"\$\s*([0-9][0-9,]*(?:\.[0-9]+)?)\s*(billion|million|thousand)?", re.I)
_PROV = re.compile(r"\b(AB|BC|MB|NB|NL|NS|NT|NU|ON|PE|QC|SK|YT|Alberta|British Columbia|Manitoba|New Brunswick|Newfoundland|Nova Scotia|Northwest Territories|Nunavut|Ontario|Prince Edward Island|Quebec|Saskatchewan|Yukon)\b")


def _scale_money(num: float, scale: Optional[str]) -> float:
    s = (scale or '').lower()
    if s.startswith('billion'):
        return num * 1_000_000_000
    if s.startswith('million'):
        return num * 1_000_000
    if s.startswith('thousand'):
        return num * 1_000
    return num


def extract_from_html(url: str, html: str) -> Extracted:
    soup = BeautifulSoup(html, 'lxml')
    body = soup.select_one('article') or soup.select_one('main') or soup.select_one('body')
    text = body.get_text(" ", strip=True) if body else soup.get_text(" ", strip=True)

    m = _MONEY.search(text)
    money_val = None
    if m:
        money_val = _scale_money(float(m.group(1).replace(',', '')), m.group(2))

    p = _PROV.search(text)
    province = p.group(0) if p else None

    # date heuristic from <time> tag
    t = soup.select_one('time[datetime]')
    date_iso = t['datetime'] if t and t.has_attr('datetime') else None

    return Extracted(money_cad=money_val, province=province, date_iso=date_iso, url=url)


