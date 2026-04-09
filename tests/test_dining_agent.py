import unittest
from unittest.mock import patch

from dining_agent.engine import recommend_dining_plan
from dining_agent.providers.amap_map import AmapMapProvider
from dining_agent.server import suggest_locations


class DiningAgentTests(unittest.TestCase):
    def setUp(self):
        self.amap_patcher = patch(
            "dining_agent.engine.AmapMapProvider.from_env",
            return_value=AmapMapProvider(),
        )
        self.amap_patcher.start()

    def tearDown(self):
        self.amap_patcher.stop()

    def test_recommendation_returns_plan_and_routes(self):
        result = recommend_dining_plan(
            {
                "dining_time": "今天 19:00",
                "budget_per_person": 120,
                "dining_goal": "朋友聚餐",
                "people": [
                    {"name": "A", "location": "静安寺", "transport_preference": "subway", "max_travel_minutes": 35},
                    {"name": "B", "location": "徐家汇", "transport_preference": "taxi", "max_travel_minutes": 30},
                ],
                "taste_preferences": {"likes": ["川菜"], "dietary_restrictions": []},
            }
        )
        self.assertIsNotNone(result["recommended_plan"])
        self.assertEqual(len(result["transport_plans"]), 2)
        self.assertTrue(result["recommended_plan"]["restaurant_name"])
        self.assertEqual(result["data_source"]["mode"], "demo_fallback")
        self.assertEqual(result["provider_status"]["amap_map"], "未配置")
        self.assertEqual(result["provider_status"]["amap_restaurant"], "未配置")
        self.assertEqual(result["provider_status"]["result_mode"], "演示数据")

    def test_beef_restriction_avoids_beef_focused_restaurant(self):
        result = recommend_dining_plan(
            {
                "dining_time": "今天 19:00",
                "budget_per_person": 220,
                "people": [
                    {"name": "A", "location": "前滩", "transport_preference": "taxi", "max_travel_minutes": 20},
                    {"name": "B", "location": "徐家汇", "transport_preference": "taxi", "max_travel_minutes": 35},
                ],
                "taste_preferences": {
                    "likes": ["烤肉"],
                    "dietary_restrictions": ["不吃牛肉"],
                },
            }
        )
        self.assertNotEqual(result["recommended_plan"]["restaurant_name"], "炙热和牛烧肉")

    def test_unknown_location_returns_warning(self):
        result = recommend_dining_plan(
            {
                "people": [
                    {"name": "A", "location": "火星基地", "transport_preference": "subway", "max_travel_minutes": 35},
                    {"name": "B", "location": "静安寺", "transport_preference": "walk", "max_travel_minutes": 20},
                ],
            }
        )
        self.assertTrue(result["warnings"])
        self.assertIn("已按 人民广场 估算路线", result["warnings"][0])

    def test_queue_status_present_for_busy_dinner(self):
        result = recommend_dining_plan(
            {
                "dining_time": "dinner 19:30",
                "budget_per_person": 150,
                "people": [
                    {"name": "A", "location": "静安寺", "transport_preference": "subway", "max_travel_minutes": 35},
                    {"name": "B", "location": "陆家嘴", "transport_preference": "subway", "max_travel_minutes": 35},
                    {"name": "C", "location": "徐家汇", "transport_preference": "taxi", "max_travel_minutes": 35},
                ],
                "taste_preferences": {"likes": ["日式"]},
            }
        )
        queue = result["recommended_plan"]["queue_status"]
        self.assertIn("estimated_wait_minutes", queue)
        self.assertIn(queue["risk_level"], {"low", "medium", "high"})

    def test_without_keys_uses_demo_fallback_mode(self):
        result = recommend_dining_plan(
            {
                "people": [
                    {"name": "A", "location": "静安寺", "transport_preference": "subway", "max_travel_minutes": 35},
                    {"name": "B", "location": "徐家汇", "transport_preference": "taxi", "max_travel_minutes": 30},
                ]
            }
        )
        self.assertEqual(result["data_source"]["mode"], "demo_fallback")
        self.assertEqual(result["provider_status"]["result_detail"], "未配置真实数据")

    @patch("dining_agent.engine.AmapMapProvider.from_env")
    def test_location_hint_with_real_coord_is_preserved(self, mocked_provider):
        provider = AmapMapProvider(key="demo")
        provider.search_restaurants = lambda center_coord, city, likes, limit=12: [  # type: ignore[method-assign]
            {
                "id": "amap_demo_1",
                "provider_id": "demo_1",
                "name": "测试餐厅",
                "area": "闵行区",
                "address": "测试地址",
                "coord": (121.406, 31.112),
                "cuisines": ["川菜"],
                "tags": ["川菜"],
                "supports": ["朋友聚餐"],
                "avg_budget": 120,
                "rating": 4.5,
                "group_capacity": 8,
                "queue_by_slot": {"lunch": 8, "dinner": 12, "late": 6},
                "dishes": [],
                "soft_avoid_for": [],
                "source": "amap_live",
            }
        ]
        provider.route = lambda start_coord, end_coord, preference, city="上海": {  # type: ignore[method-assign]
            "mode": preference,
            "duration_minutes": 20,
            "distance_km": 2.0,
            "cost": 3,
            "route": "测试路线",
        }
        mocked_provider.return_value = provider

        result = recommend_dining_plan(
            {
                "city": "上海",
                "people": [
                    {
                        "name": "A",
                        "location": "东泉小区",
                        "location_hint": {
                            "name": "东泉小区",
                            "district": "上海市闵行区",
                            "address": "东泉路",
                            "coord": [121.405, 31.111],
                        },
                        "transport_preference": "subway",
                        "max_travel_minutes": 35,
                    },
                    {
                        "name": "B",
                        "location": "徐家汇",
                        "location_hint": {
                            "name": "徐家汇",
                            "district": "上海市徐汇区",
                            "address": "徐家汇",
                            "coord": [121.437, 31.189],
                        },
                        "transport_preference": "taxi",
                        "max_travel_minutes": 30,
                    },
                ],
            }
        )
        self.assertEqual(result["input_summary"]["people"][0]["location"], "东泉小区")
        self.assertEqual(result["provider_status"]["result_detail"], "启用真实数据")

    @patch("dining_agent.server.AmapMapProvider.from_env")
    def test_location_suggest_returns_unconfigured_without_key(self, mocked_provider):
        mocked_provider.return_value = AmapMapProvider()
        result = suggest_locations({"city": "上海", "keywords": "徐汇"})
        self.assertEqual(result["status"], "unconfigured")
        self.assertEqual(result["suggestions"], [])

    @patch("dining_agent.server.AmapMapProvider.from_env")
    def test_location_suggest_returns_amap_suggestions(self, mocked_provider):
        provider = AmapMapProvider(key="demo")
        provider.input_tips = lambda keywords, city, limit=8: [  # type: ignore[method-assign]
            {"name": "徐家汇", "district": "徐汇区", "address": "地铁站", "subtitle": "徐汇区 · 地铁站", "coord": None}
        ]
        mocked_provider.return_value = provider
        result = suggest_locations({"city": "上海", "keywords": "徐汇"})
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["suggestions"][0]["name"], "徐家汇")


if __name__ == "__main__":
    unittest.main()
