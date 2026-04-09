import unittest

from photo_beginner_agent.engine import (
    generate_on_site_guide,
    generate_plan,
    generate_post_package,
    generate_social_strategy,
    run_full_workflow,
)


class BeginnerPhotoAgentTests(unittest.TestCase):
    def test_generate_plan_uses_scene_defaults(self):
        plan = generate_plan({"scene_type": "cafe_checkin", "platform": "xiaohongshu"})
        self.assertIn("门头站拍", plan["must_shots"])
        self.assertIn("4:5", plan["planning_tips"][1])

    def test_on_site_guide_returns_issue_actions(self):
        guide = generate_on_site_guide(
            {
                "scene_type": "citywalk",
                "issues": ["background_clutter", "short_legs"],
                "has_helper": False,
                "crowd_level": "high",
            }
        )
        self.assertEqual(len(guide["guidance"]), 2)
        self.assertTrue(any("没有同伴帮拍时" in item for item in guide["quick_actions"]))

    def test_post_package_supports_grid(self):
        post = generate_post_package({"scene_type": "restaurant", "prefer_grid": True, "platform": "xiaohongshu"})
        self.assertEqual(post["selected_count"], 9)
        self.assertIn("4:5", post["retouch_advice"][2])

    def test_social_strategy_returns_titles_and_tags(self):
        social = generate_social_strategy({"scene_type": "beach_sunset", "platform": "xiaohongshu"})
        self.assertEqual(len(social["title_options"]), 3)
        self.assertTrue(all(tag.startswith("#") for tag in social["hashtags"]))

    def test_full_workflow_contains_all_modules(self):
        result = run_full_workflow({"scene_type": "travel_landmark", "platform": "instagram"})
        self.assertIn("plan", result)
        self.assertIn("on_site", result)
        self.assertIn("post_package", result)
        self.assertIn("social_strategy", result)


if __name__ == "__main__":
    unittest.main()
