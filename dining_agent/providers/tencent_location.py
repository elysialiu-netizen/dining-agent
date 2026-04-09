"""Tencent location provider for geocoding, POI search, and route planning."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from typing import Any, Dict, List, Tuple
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from ..env import load_dotenv
from .errors import ProviderAPIError

BASE_URL = "https://apis.map.qq.com"
DEFAULT_RADIUS = 3500


@dataclass
class TencentLocationProvider:
    key: str = ""
    timeout: int = 12

    @classmethod
    def from_env(cls) -> "TencentLocationProvider":
        load_dotenv()
        return cls(key=os.getenv("TENCENT_MAP_KEY", "").strip())

    @property
    def available(self) -> bool:
        return bool(self.key)

    def geocode(self, location_text: str, city: str = "上海") -> Dict[str, Any] | None:
        if not self.available or not location_text.strip():
            return None

        address_query = location_text if city in location_text else f"{city}{location_text}"
        payload = self._get_json("/ws/geocoder/v1/", {"address": address_query, "key": self.key})
        if payload.get("status") == 0:
            result = payload.get("result") or {}
            location = result.get("location") or {}
            lat = location.get("lat")
            lng = location.get("lng")
            if lat is not None and lng is not None:
                components = result.get("address_components") or {}
                return {
                    "name": result.get("title") or location_text,
                    "coord": (float(lng), float(lat)),
                    "address": address_query,
                    "district": components.get("district", "").strip(),
                    "provider": "tencent",
                }

        params = {
            "boundary": f"region({city},0)",
            "keyword": address_query,
            "page_size": 1,
            "page_index": 1,
            "orderby": "_distance",
            "key": self.key,
        }
        payload = self._get_json("/ws/place/v1/search", params)
        if payload.get("status") != 0:
            return None

        data = payload.get("data") or []
        if not data:
            return None
        item = data[0]
        location = item.get("location") or {}
        lat = location.get("lat")
        lng = location.get("lng")
        if lat is None or lng is None:
            return None
        return {
            "name": item.get("title") or location_text,
            "coord": (float(lng), float(lat)),
            "address": item.get("address") or city,
            "district": ((item.get("ad_info") or {}).get("district") or "").strip(),
            "provider": "tencent",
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

        lat = center_coord[1]
        lng = center_coord[0]
        keywords = [token for token in likes[:3] if token] or ["美食"]
        keywords.append("餐厅")

        seen: set[str] = set()
        results: List[Dict[str, Any]] = []
        for keyword in keywords:
            params = {
                "boundary": f"nearby({lat},{lng},{DEFAULT_RADIUS})",
                "keyword": keyword,
                "page_size": max(limit, 10),
                "page_index": 1,
                "orderby": "_distance",
                "key": self.key,
            }
            payload = self._get_json("/ws/place/v1/search", params)
            if payload.get("status") != 0:
                continue

            for item in payload.get("data") or []:
                item_id = str(item.get("id") or item.get("title") or "")
                if not item_id or item_id in seen:
                    continue
                seen.add(item_id)
                location = item.get("location") or {}
                lat_value = location.get("lat")
                lng_value = location.get("lng")
                if lat_value is None or lng_value is None:
                    continue
                category = item.get("category") or "餐饮"
                cuisines = [token.strip() for token in category.split(",") if token.strip()]
                results.append(
                    {
                        "id": f"tencent_{item_id}",
                        "provider_id": item_id,
                        "name": item.get("title") or "未命名餐厅",
                        "area": ((item.get("ad_info") or {}).get("district") or city).strip(),
                        "address": item.get("address") or city,
                        "coord": (float(lng_value), float(lat_value)),
                        "cuisines": cuisines[:3] or ["餐饮"],
                        "tags": [keyword, category],
                        "supports": ["朋友聚餐", "约会", "家庭聚餐", "商务聚餐", "团队小聚"],
                        "avg_budget": None,
                        "rating": None,
                        "group_capacity": 8,
                        "queue_by_slot": {"lunch": 12, "dinner": 18, "late": 8},
                        "dishes": [],
                        "soft_avoid_for": [],
                        "source": "tencent_live",
                    }
                )
                if len(results) >= limit:
                    return results
        return results[:limit]

    def route(
        self,
        start_coord: Tuple[float, float],
        end_coord: Tuple[float, float],
        preference: str,
    ) -> Dict[str, Any] | None:
        if not self.available:
            return None

        mode = {
            "walk": "walking",
            "subway": "transit",
            "taxi": "driving",
            "bike": "bicycling",
        }.get(preference, "transit")

        params = {
            "from": f"{start_coord[1]},{start_coord[0]}",
            "to": f"{end_coord[1]},{end_coord[0]}",
            "key": self.key,
        }
        payload = self._get_json(f"/ws/direction/v1/{mode}/", params)
        if payload.get("status") != 0:
            return None

        if mode == "transit":
            routes = payload.get("result", {}).get("routes") or []
            if not routes:
                return None
            route = routes[0]
            duration_minutes = max(1, round((route.get("duration") or 0) / 60))
            distance_km = round((route.get("distance") or 0) / 1000, 1)
            steps = []
            for segment in route.get("steps") or []:
                vehicle = segment.get("vehicle") or {}
                title = vehicle.get("title") or segment.get("instructions") or "公共交通"
                steps.append(title)
            route_text = " -> ".join(steps[:3]) or "地铁/公交出行"
            return {
                "mode": "subway",
                "duration_minutes": duration_minutes,
                "distance_km": distance_km,
                "cost": max(3, round(distance_km * 0.6)),
                "route": route_text,
            }

        routes = payload.get("result", {}).get("routes") or []
        if not routes:
            return None
        route = routes[0]
        duration_minutes = max(1, round((route.get("duration") or 0) / 60))
        distance_km = round((route.get("distance") or 0) / 1000, 1)
        instructions = []
        for step in route.get("steps") or []:
            if isinstance(step, dict):
                text = step.get("instruction") or step.get("dir_desc") or ""
            else:
                text = ""
            if text:
                instructions.append(text)
        if mode == "driving":
            cost = round(14 + distance_km * 2.6)
            route_mode = "taxi"
        elif mode == "bicycling":
            cost = 3
            route_mode = "bike"
        else:
            cost = 0
            route_mode = "walk"
        route_text = "；".join(instructions[:2]) or f"按 {route_mode} 方案前往"
        return {
            "mode": route_mode,
            "duration_minutes": duration_minutes,
            "distance_km": distance_km,
            "cost": cost,
            "route": route_text,
        }

    def _get_json(self, path: str, params: Dict[str, Any]) -> Dict[str, Any]:
        url = f"{BASE_URL}{path}?{urlencode(params)}"
        request = Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urlopen(request, timeout=self.timeout) as response:
            payload = json.loads(response.read().decode("utf-8", "ignore"))
        status = payload.get("status")
        if status not in (None, 0):
            raise ProviderAPIError("tencent", status, payload.get("message", "request failed"))
        return payload
