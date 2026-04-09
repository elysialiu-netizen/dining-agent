"""Core ranking and recommendation logic for the dining agent."""

from __future__ import annotations

from dataclasses import dataclass
from math import asin, cos, hypot, radians, sin, sqrt
from typing import Any, Dict, List, Tuple

from .data import LOCATION_LIBRARY, RESTAURANT_LIBRARY
from .providers.amap_map import AmapMapProvider
from .providers.errors import ProviderAPIError

DEFAULT_CITY = "上海"
DEFAULT_TIME = "19:00"
DEFAULT_LOCATION = "人民广场"
DEFAULT_GOAL = "朋友聚餐"

STATUS_NORMAL = "正常"
STATUS_FAILED = "失败"
STATUS_LIMITED = "超限"
STATUS_UNCONFIGURED = "未配置"


@dataclass
class PersonContext:
    name: str
    location: str
    transport_preference: str = "subway"
    max_travel_minutes: int = 35
    location_hint: Dict[str, Any] | None = None


@dataclass
class DiningContext:
    city: str = DEFAULT_CITY
    dining_time: str = DEFAULT_TIME
    budget_per_person: int = 120
    dining_goal: str = DEFAULT_GOAL
    people: List[PersonContext] | None = None
    likes: List[str] | None = None
    dislikes: List[str] | None = None
    dietary_restrictions: List[str] | None = None
    user_notes: str = ""


def _normalize_list(value: Any) -> List[str]:
    if value is None:
        return []
    if isinstance(value, list):
        items = value
    else:
        text = str(value).replace("\n", ",")
        items = text.split(",")
    normalized = []
    for item in items:
        token = str(item).strip()
        if token and token not in normalized:
            normalized.append(token)
    return normalized


def _parse_people(payload: Dict[str, Any]) -> List[PersonContext]:
    people = []
    for index, entry in enumerate(payload.get("people") or [], start=1):
        people.append(
            PersonContext(
                name=entry.get("name") or f"用户{index}",
                location=entry.get("location") or DEFAULT_LOCATION,
                transport_preference=entry.get("transport_preference") or "subway",
                max_travel_minutes=int(entry.get("max_travel_minutes") or 35),
                location_hint=entry.get("location_hint") if isinstance(entry.get("location_hint"), dict) else None,
            )
        )
    if people:
        return people
    return [
        PersonContext(name="A", location="静安寺", transport_preference="subway", max_travel_minutes=35),
        PersonContext(name="B", location="徐家汇", transport_preference="taxi", max_travel_minutes=30),
    ]


def _build_context(payload: Dict[str, Any]) -> DiningContext:
    taste = payload.get("taste_preferences") or {}
    return DiningContext(
        city=payload.get("city") or DEFAULT_CITY,
        dining_time=payload.get("dining_time") or payload.get("time") or DEFAULT_TIME,
        budget_per_person=int(payload.get("budget_per_person") or 120),
        dining_goal=payload.get("dining_goal") or DEFAULT_GOAL,
        people=_parse_people(payload),
        likes=_normalize_list(taste.get("likes") or payload.get("likes")),
        dislikes=_normalize_list(taste.get("dislikes") or payload.get("dislikes")),
        dietary_restrictions=_normalize_list(
            taste.get("dietary_restrictions") or payload.get("dietary_restrictions")
        ),
        user_notes=payload.get("user_notes") or "",
    )


def _resolve_static_location(raw_text: str) -> Tuple[Dict[str, Any], str | None]:
    text = (raw_text or "").strip().lower()
    if not text:
        location = LOCATION_LIBRARY[DEFAULT_LOCATION]
        return location, f"未提供位置，已默认使用 {location['name']}。"

    for location in LOCATION_LIBRARY.values():
        candidates = [location["name"].lower(), *[alias.lower() for alias in location["aliases"]]]
        if text in candidates or any(candidate in text for candidate in candidates):
            return location, None

    location = LOCATION_LIBRARY[DEFAULT_LOCATION]
    return location, f"暂时无法精确识别“{raw_text}”，已按 {location['name']} 估算路线。"


def _coord_from_hint(value: Any) -> Tuple[float, float] | None:
    if not isinstance(value, (list, tuple)) or len(value) != 2:
        return None
    try:
        coord = (float(value[0]), float(value[1]))
    except (TypeError, ValueError):
        return None
    return coord if _looks_like_real_geo(coord) else None


def _distance_km(start: Tuple[float, float], end: Tuple[float, float]) -> float:
    if _looks_like_real_geo(start) and _looks_like_real_geo(end):
        return round(_haversine_km(start, end), 1)
    return round(hypot(start[0] - end[0], start[1] - end[1]), 1)


def _looks_like_real_geo(coord: Tuple[float, float]) -> bool:
    lng, lat = coord
    return abs(lng) > 100 and abs(lat) > 20


def _haversine_km(start: Tuple[float, float], end: Tuple[float, float]) -> float:
    lng1, lat1 = start
    lng2, lat2 = end
    lon1, lat1, lon2, lat2 = map(radians, [lng1, lat1, lng2, lat2])
    delta_lon = lon2 - lon1
    delta_lat = lat2 - lat1
    value = sin(delta_lat / 2) ** 2 + cos(lat1) * cos(lat2) * sin(delta_lon / 2) ** 2
    return 6371 * 2 * asin(sqrt(value))


def _infer_time_slot(value: str) -> str:
    text = (value or "").lower()
    if "午" in text or "lunch" in text:
        return "lunch"
    if "晚" in text or "dinner" in text:
        return "dinner"
    digits = "".join(ch for ch in text if ch.isdigit())
    if digits:
        hour = int(digits[:2]) if len(digits) >= 2 else int(digits)
        if 10 <= hour < 14:
            return "lunch"
        if 17 <= hour < 21:
            return "dinner"
    return "late"


def _estimate_queue(restaurant: Dict[str, Any], slot: str, group_size: int) -> Dict[str, Any]:
    base_wait = restaurant.get("queue_by_slot", {}).get(slot, 6)
    base_wait += max(group_size - 2, 0) * 3
    rating = restaurant.get("rating") or 4.2
    if rating >= 4.6 and slot == "dinner":
        base_wait += 6
    wait_minutes = max(3, round(base_wait))
    need_wait = wait_minutes >= 10
    if wait_minutes >= 28:
        risk = "high"
        advice = "热门时段，建议提前到店或先排号。"
    elif wait_minutes >= 14:
        risk = "medium"
        advice = "有一定等位概率，适合边走边过去。"
    else:
        risk = "low"
        advice = "通常可以较快入座。"
    return {
        "need_wait": need_wait,
        "estimated_wait_minutes": wait_minutes,
        "risk_level": risk,
        "advice": advice,
    }


def _keyword_hits(keywords: List[str], restaurant: Dict[str, Any]) -> int:
    dishes = [dish["name"] for dish in restaurant.get("dishes", [])]
    dish_tags = [tag for dish in restaurant.get("dishes", []) for tag in dish.get("tags", [])]
    corpus = " ".join(restaurant.get("cuisines", []) + restaurant.get("tags", []) + dishes + dish_tags).lower()
    hits = 0
    for keyword in keywords:
        token = keyword.lower()
        if token and token in corpus:
            hits += 1
    return hits


def _budget_score(avg_budget: int | None, target_budget: int) -> float:
    if avg_budget is None or avg_budget <= 0:
        return 12.0
    gap = abs(avg_budget - target_budget)
    return max(0.0, 24.0 - gap * 0.22)


def _goal_score(goal: str, restaurant: Dict[str, Any]) -> float:
    if goal and goal in restaurant.get("supports", []):
        return 12.0
    if goal in restaurant.get("tags", []):
        return 10.0
    return 6.0


def _dish_matches(dish: Dict[str, Any], context: DiningContext) -> bool:
    restriction_text = " ".join(context.dietary_restrictions + context.dislikes).lower()
    dish_text = " ".join([dish.get("name", ""), *dish.get("tags", [])]).lower()
    if "牛肉" in restriction_text and "牛肉" in dish_text:
        return False
    if "海鲜" in restriction_text and "海鲜" in dish_text:
        return False
    if "素食" in restriction_text and "鸡肉" in dish_text:
        return False
    return True


def _recommended_dishes(restaurant: Dict[str, Any], context: DiningContext) -> List[str]:
    dishes = restaurant.get("dishes", [])
    if not dishes:
        primary_cuisine = restaurant.get("cuisines", ["餐厅"])[0]
        return [f"{primary_cuisine}招牌菜", "到店看高分推荐", "多人分享菜"]

    matched = []
    for dish in dishes:
        if not _dish_matches(dish, context):
            continue
        liked = any(token.lower() in " ".join(dish.get("tags", []) + [dish.get("name", "")]).lower() for token in context.likes)
        score = 2 if liked else 1
        matched.append((score, dish["name"]))
    matched.sort(reverse=True)
    names = [name for _, name in matched[:3]]
    if names:
        return names
    return [dish["name"] for dish in dishes[:2]]


def _route_option(distance_km: float, preference: str, max_minutes: int) -> Dict[str, Any]:
    walk_minutes = max(6, round(distance_km / 4.8 * 60))
    bike_minutes = max(5, round(distance_km / 12 * 60))
    subway_minutes = 12 + round(distance_km / 30 * 60) + (4 if distance_km > 5 else 0)
    taxi_minutes = 7 + round(distance_km / 24 * 60)

    options = {
        "walk": {
            "mode": "walk",
            "duration_minutes": walk_minutes,
            "cost": 0,
            "route": f"全程步行约 {walk_minutes} 分钟。",
        },
        "bike": {
            "mode": "bike",
            "duration_minutes": bike_minutes,
            "cost": 3,
            "route": f"骑行约 {bike_minutes} 分钟，门口找共享单车即可。",
        },
        "subway": {
            "mode": "subway",
            "duration_minutes": subway_minutes,
            "cost": max(3, 3 + int(distance_km // 6)),
            "route": (
                f"步行 6-8 分钟到地铁站，乘地铁约 {max(1, round(distance_km / 1.8))} 站，"
                "出站后步行 5 分钟到店。"
            ),
        },
        "taxi": {
            "mode": "taxi",
            "duration_minutes": taxi_minutes,
            "cost": round(14 + distance_km * 2.6),
            "route": f"直接打车前往，预计 {taxi_minutes} 分钟到店。",
        },
    }

    preferred = options.get(preference)
    if preferred and preferred["duration_minutes"] <= max_minutes + 10:
        return preferred

    viable = [item for item in options.values() if item["duration_minutes"] <= max_minutes]
    if viable:
        return sorted(viable, key=lambda item: item["duration_minutes"])[0]
    return sorted(options.values(), key=lambda item: item["duration_minutes"])[0]


def _plan_routes(
    people: List[Dict[str, Any]],
    restaurant: Dict[str, Any],
    amap_provider: AmapMapProvider,
    city: str,
) -> Tuple[List[Dict[str, Any]], float, float]:
    plans = []
    durations = []
    for person in people:
        distance_km = _distance_km(person["coord"], restaurant["coord"])
        option = None
        if amap_provider.available and _looks_like_real_geo(person["coord"]) and _looks_like_real_geo(restaurant["coord"]):
            try:
                option = amap_provider.route(person["coord"], restaurant["coord"], person["transport_preference"], city=city)
            except Exception:
                option = None
        if option is None:
            option = _route_option(distance_km, person["transport_preference"], person["max_travel_minutes"])
            option["distance_km"] = distance_km
        durations.append(option["duration_minutes"])
        plans.append(
            {
                "person": person["name"],
                "from": person["resolved_location"],
                "to": restaurant["name"],
                "distance_km": option.get("distance_km", distance_km),
                "mode": option["mode"],
                "duration_minutes": option["duration_minutes"],
                "cost": option["cost"],
                "route": option["route"],
                "within_limit": option["duration_minutes"] <= person["max_travel_minutes"],
            }
        )
    average_duration = round(sum(durations) / len(durations), 1)
    longest_duration = max(durations)
    return plans, average_duration, longest_duration


def _person_payloads(
    context: DiningContext,
    amap_provider: AmapMapProvider,
    provider_status: Dict[str, str],
) -> Tuple[List[Dict[str, Any]], List[str], bool]:
    people = []
    warnings = []
    used_static_fallback = False
    for person in context.people or []:
        hint = person.location_hint or {}
        hint_coord = _coord_from_hint(hint.get("coord"))
        if hint_coord:
            people.append(
                {
                    "name": person.name,
                    "raw_location": person.location,
                    "resolved_location": hint.get("name") or person.location,
                    "coord": hint_coord,
                    "transport_preference": person.transport_preference,
                    "max_travel_minutes": person.max_travel_minutes,
                }
            )
            continue

        live_location = None
        if amap_provider.available:
            try:
                live_location = amap_provider.geocode(person.location, city=context.city)
            except ProviderAPIError as error:
                provider_status["amap_map"] = _provider_state_from_error(error)
                live_location = None
            except Exception:
                provider_status["amap_map"] = STATUS_FAILED
                live_location = None
        if live_location:
            people.append(
                {
                    "name": person.name,
                    "raw_location": person.location,
                    "resolved_location": live_location["name"],
                    "coord": live_location["coord"],
                    "transport_preference": person.transport_preference,
                    "max_travel_minutes": person.max_travel_minutes,
                }
            )
            continue

        location, warning = _resolve_static_location(person.location)
        if warning:
            warnings.append(warning)
        used_static_fallback = True
        people.append(
            {
                "name": person.name,
                "raw_location": person.location,
                "resolved_location": location["name"],
                "coord": location["coord"],
                "transport_preference": person.transport_preference,
                "max_travel_minutes": person.max_travel_minutes,
            }
        )
    return people, warnings, used_static_fallback


def _person_payloads_static(context: DiningContext) -> Tuple[List[Dict[str, Any]], List[str]]:
    people = []
    warnings = []
    for person in context.people or []:
        location, warning = _resolve_static_location(person.location)
        if warning:
            warnings.append(warning)
        people.append(
            {
                "name": person.name,
                "raw_location": person.location,
                "resolved_location": location["name"],
                "coord": location["coord"],
                "transport_preference": person.transport_preference,
                "max_travel_minutes": person.max_travel_minutes,
            }
        )
    return people, warnings


def _meeting_area(people: List[Dict[str, Any]]) -> Dict[str, Any]:
    center_x = sum(item["coord"][0] for item in people) / len(people)
    center_y = sum(item["coord"][1] for item in people) / len(people)
    center = (center_x, center_y)
    if _looks_like_real_geo(center):
        return {
            "suggested_area": "集合中点附近",
            "center_coord": (round(center_x, 6), round(center_y, 6)),
            "why": "这里是按所有人的真实位置计算出的中间点，方便后续实时搜店。",
        }

    closest = min(
        LOCATION_LIBRARY.values(),
        key=lambda location: _distance_km(center, location["coord"]),
    )
    return {
        "suggested_area": closest["name"],
        "center_coord": (round(center_x, 1), round(center_y, 1)),
        "why": "这里更接近所有人的中间点，整体通勤更均衡。",
    }


def _provider_state_from_error(error: ProviderAPIError) -> str:
    if error.code in {"10003", "10004", "10015", "10021", "10029", "20003"}:
        return STATUS_LIMITED
    if "上限" in error.message or "limit" in error.message.lower() or "quota" in error.message.lower():
        return STATUS_LIMITED
    return STATUS_FAILED


def _restaurant_reasons(
    restaurant: Dict[str, Any],
    queue: Dict[str, Any],
    avg_duration: float,
    context: DiningContext,
    cuisine_hits: int,
) -> List[str]:
    budget = restaurant.get("avg_budget")
    budget_line = (
        f"人均约 {budget} 元，和预算 {context.budget_per_person} 元比较接近。"
        if budget
        else f"暂未拿到精确人均，先按菜系和路线优先推荐，预算目标是 {context.budget_per_person} 元。"
    )
    reasons = [
        f"菜系是 {restaurant['cuisines'][0]}，和当前偏好命中 {max(cuisine_hits, 1)} 项。",
        budget_line,
        f"全员平均通勤约 {avg_duration} 分钟，适合一起会合。",
    ]
    reasons.append(f"当前预计等位 {queue['estimated_wait_minutes']} 分钟，{queue['advice']}")
    if restaurant.get("source") == "amap_live":
        reasons.append("本次店铺来自高德地图实时搜索，评分和人均也优先使用高德返回数据。")
    return reasons


def _score_restaurant(
    context: DiningContext,
    people: List[Dict[str, Any]],
    restaurant: Dict[str, Any],
    amap_provider: AmapMapProvider,
) -> Dict[str, Any] | None:
    group_size = len(people)
    if group_size > restaurant.get("group_capacity", 8):
        return None
    if any(restriction in restaurant.get("soft_avoid_for", []) for restriction in context.dietary_restrictions):
        return None

    queue = _estimate_queue(restaurant, _infer_time_slot(context.dining_time), group_size)
    routes, avg_duration, longest_duration = _plan_routes(people, restaurant, amap_provider, context.city)
    cuisine_hits = _keyword_hits(context.likes, restaurant)
    dislike_hits = _keyword_hits(context.dislikes + context.dietary_restrictions, restaurant)

    cuisine_score = 14 + cuisine_hits * 9 - dislike_hits * 10
    travel_score = max(0.0, 28 - avg_duration * 0.7 - max(0, longest_duration - 35) * 0.6)
    budget_score = _budget_score(restaurant.get("avg_budget"), context.budget_per_person)
    queue_score = max(0.0, 18 - queue["estimated_wait_minutes"] * 0.45)
    goal_score = _goal_score(context.dining_goal, restaurant)
    quality_score = (restaurant.get("rating") or 4.2) * 4
    total = round(cuisine_score + travel_score + budget_score + queue_score + goal_score + quality_score, 1)

    if total <= 40:
        return None

    return {
        "restaurant_name": restaurant["name"],
        "restaurant_id": restaurant["id"],
        "area": restaurant["area"],
        "cuisines": restaurant["cuisines"],
        "tags": restaurant.get("tags", []),
        "average_budget": restaurant.get("avg_budget"),
        "rating": restaurant.get("rating") or 4.2,
        "score": total,
        "queue_status": queue,
        "recommended_dishes": _recommended_dishes(restaurant, context),
        "transport_plans": routes,
        "average_travel_minutes": avg_duration,
        "longest_travel_minutes": longest_duration,
        "reason": _restaurant_reasons(restaurant, queue, avg_duration, context, cuisine_hits),
        "source": restaurant.get("source", "static_demo"),
    }


def _live_candidates(
    context: DiningContext,
    people: List[Dict[str, Any]],
    amap_provider: AmapMapProvider,
    warnings: List[str],
    provider_status: Dict[str, str],
) -> List[Dict[str, Any]]:
    if not amap_provider.available:
        return []

    meeting = _meeting_area(people)
    center = meeting["center_coord"]
    if not _looks_like_real_geo(center):
        warnings.append("当前输入位置仍是演示点位，已继续使用内置示例餐厅。")
        return []

    try:
        candidates = amap_provider.search_restaurants(center, city=context.city, likes=context.likes)
    except ProviderAPIError as error:
        state = _provider_state_from_error(error)
        provider_status["amap_map"] = state
        provider_status["amap_restaurant"] = state
        warnings.append(f"高德地图实时搜店失败：{error.message}，已回退到演示餐厅库。")
        return []
    except Exception:
        provider_status["amap_map"] = STATUS_FAILED
        provider_status["amap_restaurant"] = STATUS_FAILED
        warnings.append("高德地图实时搜店失败，已回退到演示餐厅库。")
        return []

    if not candidates:
        provider_status["amap_restaurant"] = STATUS_FAILED
        warnings.append("高德地图没有返回合适候选，已回退到演示餐厅库。")
        return []
    return candidates


def recommend_dining_plan(payload: Dict[str, Any]) -> Dict[str, Any]:
    context = _build_context(payload)
    amap_provider = AmapMapProvider.from_env()
    provider_status = {
        "amap_map": STATUS_NORMAL if amap_provider.available else STATUS_UNCONFIGURED,
        "amap_restaurant": STATUS_NORMAL if amap_provider.available else STATUS_UNCONFIGURED,
        "result_mode": "演示数据",
        "result_detail": "未启用真实数据",
    }

    people, warnings, used_static_fallback = _person_payloads(context, amap_provider, provider_status)
    meeting = _meeting_area(people)

    live_restaurants = _live_candidates(context, people, amap_provider, warnings, provider_status)
    if live_restaurants:
        source_mode = "live_amap"
        restaurants = live_restaurants
        provider_status["result_mode"] = "真实数据"
        provider_status["result_detail"] = "启用真实数据"
    else:
        source_mode = "demo_fallback"
        restaurants = RESTAURANT_LIBRARY
        people, static_warnings = _person_payloads_static(context)
        warnings.extend(static_warnings)
        meeting = _meeting_area(people)
        if not amap_provider.available:
            warnings.append("未配置 AMAP_WEB_KEY，当前仍在使用演示位置和演示餐厅数据。")
            provider_status["result_detail"] = "未配置真实数据"
        elif used_static_fallback:
            provider_status["result_detail"] = "位置解析失败，已回退"
        elif provider_status["amap_restaurant"] != STATUS_NORMAL:
            provider_status["result_detail"] = "餐厅搜索失败，已回退"
        else:
            provider_status["result_detail"] = "已回退到演示数据"

    candidates = []
    for restaurant in restaurants:
        scored = _score_restaurant(context, people, restaurant, amap_provider)
        if scored:
            candidates.append(scored)

    candidates.sort(key=lambda item: (-item["score"], item["queue_status"]["estimated_wait_minutes"]))
    if not candidates:
        return {
            "input_summary": {
                "city": context.city,
                "group_size": len(people),
                "budget_per_person": context.budget_per_person,
                "likes": context.likes,
                "dislikes": context.dislikes,
                "dietary_restrictions": context.dietary_restrictions,
            },
            "data_source": {
                "mode": source_mode,
                "map_provider": "demo_fallback" if source_mode == "demo_fallback" else "amap",
                "rating_provider": "demo_fallback" if source_mode == "demo_fallback" else "amap",
            },
            "provider_status": provider_status,
            "warnings": warnings + ["没有找到同时满足预算、人数和忌口的候选店。"],
            "recommended_plan": None,
            "alternatives": [],
            "transport_plans": [],
        }

    best = candidates[0]
    alternatives = []
    for item in candidates[1:3]:
        alternatives.append(
            {
                "restaurant_name": item["restaurant_name"],
                "area": item["area"],
                "score": item["score"],
                "queue_status": item["queue_status"],
                "average_budget": item["average_budget"],
                "reason": item["reason"][0],
                "source": item["source"],
            }
        )

    return {
        "input_summary": {
            "city": context.city,
            "group_size": len(people),
            "budget_per_person": context.budget_per_person,
            "dining_time": context.dining_time,
            "dining_goal": context.dining_goal,
            "likes": context.likes,
            "dislikes": context.dislikes,
            "dietary_restrictions": context.dietary_restrictions,
            "people": [
                {
                    "name": person["name"],
                    "location": person["resolved_location"],
                    "transport_preference": person["transport_preference"],
                    "max_travel_minutes": person["max_travel_minutes"],
                }
                for person in people
            ],
        },
        "data_source": {
            "mode": source_mode,
            "map_provider": "demo_fallback" if source_mode == "demo_fallback" else "amap",
            "rating_provider": "demo_fallback" if source_mode == "demo_fallback" else "amap",
        },
        "provider_status": provider_status,
        "meeting_area": meeting,
        "recommended_plan": {
            "restaurant_name": best["restaurant_name"],
            "area": best["area"],
            "cuisines": best["cuisines"],
            "average_budget": best["average_budget"],
            "rating": best["rating"],
            "score": best["score"],
            "reason": best["reason"],
            "queue_status": best["queue_status"],
            "recommended_dishes": best["recommended_dishes"],
            "source": best["source"],
        },
        "alternatives": alternatives,
        "transport_plans": best["transport_plans"],
        "warnings": list(dict.fromkeys(warnings)),
    }
