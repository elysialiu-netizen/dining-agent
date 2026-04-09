"""Amap provider for geocoding, restaurant search, and route planning."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from typing import Any, Dict, List, Tuple
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from ..env import load_dotenv
from .errors import ProviderAPIError

BASE_URL = "https://restapi.amap.com"
DEFAULT_RADIUS = 3500


@dataclass
class AmapMapProvider:
    key: str = ""
    timeout: int = 12

    @classmethod
    def from_env(cls) -> "AmapMapProvider":
        load_dotenv()
        return cls(key=os.getenv("AMAP_WEB_KEY", "").strip())

    @property
    def available(self) -> bool:
        return bool(self.key)

    def geocode(self, location_text: str, city: str = "上海") -> Dict[str, Any] | None:
        if not self.available or not location_text.strip():
            return None

        address = location_text if city in location_text else f"{city}{location_text}"
        payload = self._get_json(
            "/v3/geocode/geo",
            {"address": address, "city": city, "key": self.key},
        )
        geocodes = payload.get("geocodes") or []
        if not geocodes:
            return None

        item = geocodes[0]
        location = item.get("location", "")
        if "," not in location:
            return None
        lng_text, lat_text = location.split(",", 1)
        return {
            "name": item.get("formatted_address") or location_text,
            "coord": (float(lng_text), float(lat_text)),
            "address": item.get("formatted_address") or address,
            "district": item.get("district", "").strip(),
            "provider": "amap",
        }

    def search_restaurants(
        self,
        center_coord: Tuple[float, float],
        city: str,
        likes: List[str],
        limit: int = 12,
    ) -> List[Dict[str, Any]]:
        if not self.available:
            return []

        keywords = [token for token in likes[:3] if token] or ["美食"]
        keywords.append("餐厅")
        location = f"{center_coord[0]},{center_coord[1]}"
        seen: set[str] = set()
        results: List[Dict[str, Any]] = []

        for keyword in keywords:
            payload = self._get_json(
                "/v3/place/around",
                {
                    "location": location,
                    "radius": DEFAULT_RADIUS,
                    "keywords": keyword,
                    "types": "050000",
                    "extensions": "all",
                    "sortrule": "distance",
                    "offset": max(limit, 10),
                    "page": 1,
                    "key": self.key,
                },
            )
            for poi in payload.get("pois") or []:
                poi_id = poi.get("id", "")
                if not poi_id or poi_id in seen:
                    continue
                seen.add(poi_id)
                coord = self._parse_location(poi.get("location", ""))
                if coord is None:
                    continue
                category_text = poi.get("type", "")
                cuisines = [part for part in category_text.split(";") if part][-3:] or ["餐饮"]
                avg_budget = self._to_int(poi.get("cost"))
                rating = self._to_float(poi.get("rating"))
                business_hours = poi.get("business_hours", "")
                tags = [keyword]
                if business_hours:
                    tags.append(f"营业时间 {business_hours}")
                if poi.get("distance"):
                    tags.append(f"距集合点 {poi['distance']} 米")
                results.append(
                    {
                        "id": f"amap_{poi_id}",
                        "provider_id": poi_id,
                        "name": poi.get("name") or "未命名餐厅",
                        "area": poi.get("adname") or city,
                        "address": poi.get("address") or city,
                        "coord": coord,
                        "cuisines": cuisines,
                        "tags": tags,
                        "supports": ["朋友聚餐", "约会", "家庭聚餐", "商务聚餐", "团队小聚"],
                        "avg_budget": avg_budget,
                        "rating": rating,
                        "group_capacity": 8,
                        "queue_by_slot": self._queue_template(rating),
                        "dishes": [],
                        "soft_avoid_for": [],
                        "source": "amap_live",
                    }
                )
                if len(results) >= limit:
                    return results
        return results[:limit]

    def input_tips(self, keywords: str, city: str = "上海", limit: int = 8) -> List[Dict[str, Any]]:
        if not self.available or not keywords.strip():
            return []

        payload = self._get_json(
            "/v3/assistant/inputtips",
            {
                "keywords": keywords.strip(),
                "city": city,
                "citylimit": "true",
                "datatype": "poi",
                "key": self.key,
            },
        )
        suggestions: List[Dict[str, Any]] = []
        seen: set[str] = set()
        for item in payload.get("tips") or []:
            name = (item.get("name") or "").strip()
            if not name or name in seen:
                continue
            seen.add(name)
            district = (item.get("district") or "").strip()
            address = (item.get("address") or "").strip()
            location = self._parse_location(item.get("location", ""))
            subtitle = " · ".join(part for part in [district, address] if part)
            suggestions.append(
                {
                    "name": name,
                    "district": district,
                    "address": address,
                    "subtitle": subtitle,
                    "coord": location,
                }
            )
            if len(suggestions) >= limit:
                break
        return suggestions

    def route(
        self,
        start_coord: Tuple[float, float],
        end_coord: Tuple[float, float],
        preference: str,
        city: str = "上海",
    ) -> Dict[str, Any] | None:
        if not self.available:
            return None

        origin = f"{start_coord[0]},{start_coord[1]}"
        destination = f"{end_coord[0]},{end_coord[1]}"

        if preference == "taxi":
            payload = self._get_json(
                "/v3/direction/driving",
                {"origin": origin, "destination": destination, "strategy": 0, "key": self.key},
            )
            route = ((payload.get("route") or {}).get("paths") or [{}])[0]
            duration_minutes = max(1, round(float(route.get("duration", 0)) / 60))
            distance_km = round(float(route.get("distance", 0)) / 1000, 1)
            return {
                "mode": "taxi",
                "duration_minutes": duration_minutes,
                "distance_km": distance_km,
                "cost": round(14 + distance_km * 2.6),
                "route": route.get("strategy", "按驾车推荐路线前往"),
            }

        if preference == "walk":
            payload = self._get_json(
                "/v3/direction/walking",
                {"origin": origin, "destination": destination, "key": self.key},
            )
            path = ((payload.get("route") or {}).get("paths") or [{}])[0]
            duration_minutes = max(1, round(float(path.get("duration", 0)) / 60))
            distance_km = round(float(path.get("distance", 0)) / 1000, 1)
            return {
                "mode": "walk",
                "duration_minutes": duration_minutes,
                "distance_km": distance_km,
                "cost": 0,
                "route": "步行导航路线",
            }

        if preference == "subway":
            payload = self._get_json(
                "/v3/direction/transit/integrated",
                {
                    "origin": origin,
                    "destination": destination,
                    "city": city,
                    "strategy": 0,
                    "nightflag": 1,
                    "key": self.key,
                },
            )
            transits = ((payload.get("route") or {}).get("transits") or [])
            if transits:
                transit = transits[0]
                duration_minutes = max(1, round(float(transit.get("duration", 0)) / 60))
                distance_km = round(float(transit.get("distance", 0)) / 1000, 1)
                segments = []
                for segment in transit.get("segments") or []:
                    bus = segment.get("bus") or {}
                    buslines = bus.get("buslines") or []
                    if buslines:
                        segments.append(buslines[0].get("name", "公交/地铁"))
                route_text = " -> ".join(segments[:3]) or "地铁/公交推荐路线"
                return {
                    "mode": "subway",
                    "duration_minutes": duration_minutes,
                    "distance_km": distance_km,
                    "cost": max(3, round(distance_km * 0.6)),
                    "route": route_text,
                }

        return None

    def _queue_template(self, rating: float | None) -> Dict[str, int]:
        dinner = 20 if (rating or 0) >= 4.6 else 14
        return {"lunch": 10, "dinner": dinner, "late": 8}

    def _parse_location(self, value: str) -> Tuple[float, float] | None:
        if "," not in value:
            return None
        lng_text, lat_text = value.split(",", 1)
        try:
            return (float(lng_text), float(lat_text))
        except ValueError:
            return None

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

    def _get_json(self, path: str, params: Dict[str, Any]) -> Dict[str, Any]:
        url = f"{BASE_URL}{path}?{urlencode(params)}"
        request = Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urlopen(request, timeout=self.timeout) as response:
            payload = json.loads(response.read().decode("utf-8", "ignore"))
        status = payload.get("status")
        if status not in (None, "1", 1):
            raise ProviderAPIError("amap", payload.get("infocode", status), payload.get("info", "request failed"))
        return payload
