"""Amap enrichment provider for ratings and average spend."""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from difflib import SequenceMatcher
from math import asin, cos, radians, sin, sqrt
from typing import Any, Dict, Tuple
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from ..env import load_dotenv
from .errors import ProviderAPIError

BASE_URL = "https://restapi.amap.com"


@dataclass
class AmapEnrichmentProvider:
    key: str = ""
    timeout: int = 12

    @classmethod
    def from_env(cls) -> "AmapEnrichmentProvider":
        load_dotenv()
        return cls(key=os.getenv("AMAP_WEB_KEY", "").strip())

    @property
    def available(self) -> bool:
        return bool(self.key)

    def enrich_restaurant(self, restaurant: Dict[str, Any], city: str) -> Dict[str, Any]:
        if not self.available:
            return restaurant

        params = {
            "keywords": restaurant["name"],
            "city": city,
            "offset": 10,
            "page": 1,
            "extensions": "all",
            "key": self.key,
        }
        payload = self._get_json("/v3/place/text", params)
        pois = payload.get("pois") or []
        if not pois:
            return restaurant

        best = self._pick_best_poi(restaurant, pois)
        if not best:
            return restaurant

        enriched = dict(restaurant)
        biz_ext = self._parse_biz_ext(best.get("biz_ext"))
        rating = self._to_float(best.get("rating") or biz_ext.get("rating"))
        cost = self._to_int(best.get("cost") or biz_ext.get("cost"))
        if rating is not None:
            enriched["rating"] = rating
        if cost is not None and cost > 0:
            enriched["avg_budget"] = cost
        opening = best.get("business_hours") or biz_ext.get("business_hours") or ""
        if opening:
            enriched["tags"] = list(dict.fromkeys(enriched.get("tags", []) + [f"营业时间 {opening}"]))
        enriched["amap_match"] = {
            "id": best.get("id", ""),
            "rating": rating,
            "cost": cost,
        }
        return enriched

    def _pick_best_poi(self, restaurant: Dict[str, Any], pois: list[Dict[str, Any]]) -> Dict[str, Any] | None:
        best: Tuple[float, Dict[str, Any] | None] = (-1.0, None)
        for poi in pois:
            name_score = SequenceMatcher(None, self._norm(restaurant["name"]), self._norm(poi.get("name", ""))).ratio()
            distance_score = 0.0
            location = poi.get("location", "")
            if "," in location:
                lng_text, lat_text = location.split(",", 1)
                try:
                    amap_coord = (float(lng_text), float(lat_text))
                    distance_km = self._haversine_km(restaurant["coord"], amap_coord)
                    distance_score = max(0.0, 1.0 - min(distance_km, 2.0) / 2.0)
                except ValueError:
                    distance_score = 0.0
            score = name_score * 0.7 + distance_score * 0.3
            if score > best[0]:
                best = (score, poi)
        return best[1] if best[0] >= 0.55 else None

    def _parse_biz_ext(self, value: Any) -> Dict[str, Any]:
        if isinstance(value, dict):
            return value
        if isinstance(value, str) and value:
            try:
                return json.loads(value)
            except json.JSONDecodeError:
                return {}
        return {}

    def _to_float(self, value: Any) -> float | None:
        try:
            parsed = float(value)
            return parsed if parsed > 0 else None
        except (TypeError, ValueError):
            return None

    def _to_int(self, value: Any) -> int | None:
        try:
            parsed = int(float(value))
            return parsed if parsed > 0 else None
        except (TypeError, ValueError):
            return None

    def _norm(self, value: str) -> str:
        return re.sub(r"[\s()（）·\-]", "", value or "").lower()

    def _haversine_km(self, left: Tuple[float, float], right: Tuple[float, float]) -> float:
        lng1, lat1 = left
        lng2, lat2 = right
        lon1, lat1, lon2, lat2 = map(radians, [lng1, lat1, lng2, lat2])
        delta_lon = lon2 - lon1
        delta_lat = lat2 - lat1
        value = sin(delta_lat / 2) ** 2 + cos(lat1) * cos(lat2) * sin(delta_lon / 2) ** 2
        return 6371 * 2 * asin(sqrt(value))

    def _get_json(self, path: str, params: Dict[str, Any]) -> Dict[str, Any]:
        url = f"{BASE_URL}{path}?{urlencode(params)}"
        request = Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urlopen(request, timeout=self.timeout) as response:
            payload = json.loads(response.read().decode("utf-8", "ignore"))
        status = payload.get("status")
        if status not in (None, "1", 1):
            raise ProviderAPIError("amap", payload.get("infocode", status), payload.get("info", "request failed"))
        return payload
