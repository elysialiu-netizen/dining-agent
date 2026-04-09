"""Core workflow engine for the beginner photography agent."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List

from .data import ISSUE_LIBRARY, PLATFORM_LIBRARY, SCENE_LIBRARY

DEFAULT_SCENE = "cafe_checkin"
DEFAULT_PLATFORM = "xiaohongshu"


@dataclass
class AgentContext:
    scene_type: str = DEFAULT_SCENE
    platform: str = DEFAULT_PLATFORM
    city: str = ""
    place_name: str = ""
    theme: str = ""
    style_preferences: List[str] | None = None
    weather: str = ""
    time_of_day: str = ""
    show_face_preference: str = "show_face"
    has_helper: bool = True
    goal: str = "save_and_like"
    user_notes: str = ""


def _scene(scene_type: str) -> Dict[str, Any]:
    return SCENE_LIBRARY.get(scene_type, SCENE_LIBRARY[DEFAULT_SCENE])


def _platform(platform: str) -> Dict[str, Any]:
    return PLATFORM_LIBRARY.get(platform, PLATFORM_LIBRARY[DEFAULT_PLATFORM])


def _merge_style(base: List[str], custom: List[str] | None) -> List[str]:
    merged = list(base)
    for item in custom or []:
        if item and item not in merged:
            merged.append(item)
    return merged[:5]


def generate_plan(payload: Dict[str, Any]) -> Dict[str, Any]:
    context = AgentContext(**{k: v for k, v in payload.items() if k in AgentContext.__annotations__})
    scene = _scene(context.scene_type)
    platform = _platform(context.platform)
    style_keywords = _merge_style(scene["style_keywords"], context.style_preferences)
    theme = context.theme or scene["theme"]
    location_line = " / ".join([part for part in [context.city, context.place_name] if part]) or "待定地点"

    planning_tips = [
        f"先围绕“{theme}”拍 1 张封面图，再补充 4 到 6 张正文图。",
        f"平台是{platform['label']}，封面优先按 {platform['cover_ratio']} 比例思考。",
        f"地点：{location_line}，出发前先确认门头、窗边、桌面或地标位是否可拍。",
    ]
    if context.weather:
        planning_tips.append(f"天气是 {context.weather}，提前准备一个室内或近距离备选机位。")
    if context.time_of_day:
        planning_tips.append(f"建议把最重要的封面图放在 {context.time_of_day} 这段光线更稳定的时候拍。")
    if context.show_face_preference == "hide_face":
        planning_tips.append("优先安排背影、侧脸、手部和道具互动，不强求正脸。")

    return {
        "theme": theme,
        "scene_label": scene["label"],
        "style_keywords": style_keywords,
        "outfit_advice": scene["outfits"],
        "props": scene["props"],
        "must_shots": scene["must_shots"],
        "pose_prompts": scene["pose_prompts"],
        "cover_goal": scene["cover_goal"],
        "planning_tips": planning_tips,
        "social_direction": platform["content_goal_map"].get(context.goal, platform["content_goal_map"]["save_and_like"]),
    }


def generate_on_site_guide(payload: Dict[str, Any]) -> Dict[str, Any]:
    context = AgentContext(**{k: v for k, v in payload.items() if k in AgentContext.__annotations__})
    issues = payload.get("issues", [])
    crowd_level = payload.get("crowd_level", "medium")
    current_shot = payload.get("current_shot", "封面图")
    scene = _scene(context.scene_type)

    guidance = []
    for issue in issues:
        entry = ISSUE_LIBRARY.get(issue)
        if not entry:
            continue
        guidance.append({
            "issue": entry["label"],
            "actions": entry["actions"],
        })

    if not guidance:
        guidance.append({
            "issue": "没有勾选具体问题",
            "actions": [
                "先拍一张竖版封面，再拍一张横版交代环境。",
                "每个动作连拍 3 到 5 张，优先选最自然的一张。",
            ],
        })

    quick_actions = [
        f"当前先完成：{current_shot}。",
        "先拍竖版，再补横版，避免回来发现封面不够用。",
        "每拍完一组就检查背景边缘，有没有路人、垃圾桶、招牌切到头顶。",
    ]
    if not context.has_helper:
        quick_actions.append("没有同伴帮拍时，优先拍桌面细节、背影和环境照，减少正面自拍压力。")
    if crowd_level == "high":
        quick_actions.append("现场人多时，优先近景、半身和细节图，少拍大场景空镜。")
    if context.show_face_preference == "hide_face":
        quick_actions.append("用侧脸、低头、拿杯子遮脸、背影回头这些动作更自然。")

    next_shots = scene["must_shots"][:3]
    return {
        "current_shot": current_shot,
        "guidance": guidance,
        "quick_actions": quick_actions,
        "next_shots": next_shots,
        "pose_prompts": scene["pose_prompts"],
    }


def generate_post_package(payload: Dict[str, Any]) -> Dict[str, Any]:
    context = AgentContext(**{k: v for k, v in payload.items() if k in AgentContext.__annotations__})
    scene = _scene(context.scene_type)
    platform = _platform(context.platform)
    photo_count = int(payload.get("photo_count", 9) or 9)
    prefer_grid = bool(payload.get("prefer_grid", False))
    notes = payload.get("material_notes", "")

    selected_count = 9 if prefer_grid else min(max(photo_count, 5), 7)
    order = scene["must_shots"][:selected_count]
    if len(order) < selected_count:
        order += [f"补充氛围图 {index}" for index in range(1, selected_count - len(order) + 1)]

    retouch = [
        "整体色温稍微偏暖一点，保留自然肤色。",
        "先压掉背景最亮的杂点，再决定要不要整体提亮。",
        f"封面优先按 {platform['cover_ratio']} 比例裁切，主体不要贴边。",
    ]
    if notes:
        retouch.append(f"补充提醒：{notes}")

    return {
        "recommended_cover": scene["cover_goal"],
        "selected_count": selected_count,
        "recommended_order": order,
        "retouch_advice": retouch,
        "layout_advice": [
            "第一张放最清楚的封面图。",
            "第二三张交代地点和人物。",
            "后面再放细节、氛围和收尾图。",
            "不要连续放 3 张几乎一样的姿势。",
        ],
    }


def generate_social_strategy(payload: Dict[str, Any]) -> Dict[str, Any]:
    context = AgentContext(**{k: v for k, v in payload.items() if k in AgentContext.__annotations__})
    scene = _scene(context.scene_type)
    platform = _platform(context.platform)
    place = context.place_name or context.city or scene["label"]
    theme = context.theme or scene["theme"]

    titles = [
        f"{place} 真的太适合拍 {theme} 了",
        f"普通人也能拍出的 {theme} 打卡思路",
        f"这组 {theme} 照片，我靠这 5 个机位拍出来了",
    ]
    body = (
        f"这次去 {place}，我想拍的是“{theme}”。"
        "我会先拍一张封面，再补环境、半身、细节和走路抓拍。"
        "如果你也怕动作尴尬，可以先从拿道具、看窗外、边走边拍开始。"
    )
    hashtags = [f"#{hook}" for hook in scene["social_hooks"]] + [f"#{theme}", f"#{platform['label']}"]
    repurpose = [
        "把同一组素材再拆一条“拍照机位教程”内容。",
        "再做一条“修图前后对比”或“同款姿势模板”内容。",
    ]

    return {
        "title_options": titles,
        "body": body,
        "hashtags": hashtags[:6],
        "publish_windows": platform["default_publish_windows"],
        "cover_text_options": ["拍照机位合集", "普通人也能拍", "这组图这样拍"],
        "comment_cta": ["想看同款机位我可以继续更新", "你更喜欢哪一张做封面？"],
        "repurpose_ideas": repurpose,
        "tone_hint": platform["caption_style"],
    }


def run_full_workflow(payload: Dict[str, Any]) -> Dict[str, Any]:
    plan = generate_plan(payload)
    on_site = generate_on_site_guide(payload)
    post = generate_post_package(payload)
    social = generate_social_strategy(payload)
    return {
        "plan": plan,
        "on_site": on_site,
        "post_package": post,
        "social_strategy": social,
    }
