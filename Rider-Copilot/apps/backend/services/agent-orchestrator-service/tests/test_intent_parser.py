"""
Unit tests for app.services.intent_parser — README § 8.3.
"""
import sys
import pathlib

# Make app importable.
sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))

import pytest
from app.services.intent_parser import parse_intent


class TestDurationExtraction:
    def test_hours_digit(self):
        result = parse_intent("我想玩2小时")
        assert result.time_budget_minutes == 120

    def test_half_day(self):
        result = parse_intent("半天游")
        assert result.time_budget_minutes == 240

    def test_full_day(self):
        result = parse_intent("一天行程")
        assert result.time_budget_minutes == 480

    def test_minutes(self):
        result = parse_intent("只有90分钟")
        assert result.time_budget_minutes == 90

    def test_default_when_no_duration(self):
        result = parse_intent("随便吃个饭")
        assert result.time_budget_minutes == 120   # default


class TestBudgetExtraction:
    def test_explicit_yuan(self):
        result = parse_intent("预算150元")
        assert result.budget_limit == 150

    def test_kuai(self):
        result = parse_intent("预算200块")
        assert result.budget_limit == 200

    def test_fuzzy_cheap(self):
        result = parse_intent("别太贵，想省钱")
        assert result.budget_limit == 80

    def test_approximate(self):
        result = parse_intent("预算大约120元")
        assert result.budget_limit == 120


class TestPartySizeExtraction:
    def test_digit(self):
        result = parse_intent("我们4个人")
        assert result.party_size == 4

    def test_chinese_num(self):
        result = parse_intent("两个人的约会")
        assert result.party_size == 2

    def test_default(self):
        result = parse_intent("一个人随便逛")
        assert result.party_size == 1


class TestLocationExtraction:
    def test_location_near(self):
        result = parse_intent("国贸附近的餐厅")
        assert result.start_location == "国贸"

    def test_location_area(self):
        result = parse_intent("三里屯周边玩")
        assert result.start_location == "三里屯"


class TestSceneDetection:
    def test_date(self):
        result = parse_intent("和女朋友约会")
        assert result.scene == "约会"

    def test_friends(self):
        result = parse_intent("和几个朋友聚会")
        assert result.scene == "聚会"

    def test_family(self):
        result = parse_intent("带小孩出门")
        assert result.scene == "亲子"

    def test_citywalk(self):
        result = parse_intent("citywalk下午")
        assert result.scene == "citywalk"


class TestVibeDetection:
    def test_quiet(self):
        result = parse_intent("想找个安静的地方")
        assert result.vibe == "安静"

    def test_artistic(self):
        result = parse_intent("有没有文艺的咖啡店")
        assert result.vibe == "文艺"

    def test_lively(self):
        result = parse_intent("热闹一点，朋友聚会")
        assert result.vibe == "热闹"

    def test_default_relaxed(self):
        result = parse_intent("随便吃个饭")
        assert result.vibe == "轻松"


class TestTransportMode:
    def test_walk(self):
        result = parse_intent("步行能到的地方")
        assert result.transport_mode == "walk"

    def test_taxi(self):
        result = parse_intent("打车去")
        assert result.transport_mode == "taxi"

    def test_transit(self):
        result = parse_intent("坐地铁过去")
        assert result.transport_mode == "transit"


class TestOptionalPreferences:
    def test_photo_friendly(self):
        result = parse_intent("环境好适合拍照")
        assert "photo_friendly" in result.optional_preferences

    def test_budget_friendly(self):
        result = parse_intent("性价比高一点")
        assert "budget_friendly" in result.optional_preferences

    def test_no_queue(self):
        result = parse_intent("不要排队太长")
        assert "no_queue" in result.optional_preferences

    def test_indoor(self):
        result = parse_intent("最好室内的，怕晒")
        assert "indoor" in result.optional_preferences


class TestMustConstraints:
    def test_duration_constraint_generated(self):
        result = parse_intent("2小时，预算100")
        assert any("分钟" in c for c in result.must_constraints)
        assert any("预算" in c for c in result.must_constraints)


class TestSessionContextOverride:
    def test_session_vibe_override(self):
        result = parse_intent("随便吃饭", session_ctx={"preferred_vibe": "文艺"})
        assert result.vibe == "文艺"

    def test_session_scene_override(self):
        result = parse_intent("随便逛逛", session_ctx={"preferred_scene": "约会"})
        assert result.scene == "约会"
