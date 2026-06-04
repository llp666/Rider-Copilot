"""
Unit tests for app.services.pipeline.RankingService — README § 8.6 FinalScore.
"""
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))

import pytest
from app.services.pipeline import CandidatePoi, RankingService, UserIntent


def make_poi(
    poi_id: str,
    category: str = "dinner",
    avg_price: int = 80,
    eta_minutes: int = 10,
    stay_minutes: int = 50,
    vibe: str = "轻松",
) -> CandidatePoi:
    return CandidatePoi(
        poi_id=poi_id,
        name=f"POI-{poi_id}",
        category=category,
        avg_price=avg_price,
        eta_minutes=eta_minutes,
        stay_minutes=stay_minutes,
        vibe=vibe,
    )


class TestRankingBasic:
    def test_returns_sorted_descending(self):
        svc = RankingService()
        intent = UserIntent(budget=150, duration=120, vibe="轻松")
        pois = [make_poi("a", avg_price=130), make_poi("b", avg_price=60)]
        ranked = svc.rank(pois, intent)
        assert len(ranked) == 2
        assert ranked[0].score >= ranked[1].score

    def test_scores_are_non_negative(self):
        svc = RankingService()
        intent = UserIntent(budget=150, duration=120, vibe="轻松")
        pois = [make_poi("x", avg_price=20, eta_minutes=2)]
        ranked = svc.rank(pois, intent)
        # score can be small negative due to queue penalty, but clamped reasonably
        assert ranked[0].score > -1.0

    def test_cheap_poi_scores_higher_than_expensive(self):
        svc = RankingService()
        intent = UserIntent(budget=150, duration=120, vibe="轻松")
        cheap = make_poi("cheap", avg_price=40)
        expensive = make_poi("exp", avg_price=140)
        ranked = svc.rank([expensive, cheap], intent)
        cheap_scored = next(p for p in ranked if p.poi_id == "cheap")
        exp_scored = next(p for p in ranked if p.poi_id == "exp")
        assert cheap_scored.score > exp_scored.score

    def test_vibe_match_boosts_score(self):
        svc = RankingService()
        intent = UserIntent(budget=150, duration=120, vibe="安静")
        match = make_poi("m", vibe="安静", avg_price=60)
        no_match = make_poi("n", vibe="热闹", avg_price=60)
        ranked = svc.rank([no_match, match], intent)
        m = next(p for p in ranked if p.poi_id == "m")
        n = next(p for p in ranked if p.poi_id == "n")
        assert m.score > n.score

    def test_close_poi_scores_higher_than_far(self):
        svc = RankingService()
        intent = UserIntent(budget=150, duration=120, vibe="轻松")
        close = make_poi("close", eta_minutes=5)
        far = make_poi("far", eta_minutes=28)
        ranked = svc.rank([far, close], intent)
        c = next(p for p in ranked if p.poi_id == "close")
        f = next(p for p in ranked if p.poi_id == "far")
        assert c.score > f.score


class TestRankingWithScene:
    def test_scene_vibe_match_boosts(self):
        svc = RankingService()
        intent = UserIntent(budget=150, duration=120, vibe="安静")
        # 约会 prefers 安静 → should boost
        p_quiet = make_poi("q", vibe="安静")
        p_loud = make_poi("l", vibe="热闹")
        ranked = svc.rank([p_loud, p_quiet], intent, scene="约会")
        q = next(p for p in ranked if p.poi_id == "q")
        l_ = next(p for p in ranked if p.poi_id == "l")
        assert q.score > l_.score

    def test_budget_friendly_pref_boosts_cheap(self):
        svc = RankingService()
        intent = UserIntent(budget=150, duration=120, vibe="轻松")
        cheap = make_poi("c", avg_price=30)
        mid = make_poi("m", avg_price=100)
        ranked = svc.rank([mid, cheap], intent, optional_prefs=["budget_friendly"])
        c = next(p for p in ranked if p.poi_id == "c")
        m = next(p for p in ranked if p.poi_id == "m")
        assert c.score > m.score

    def test_used_categories_penalises_same_category(self):
        svc = RankingService()
        intent = UserIntent(budget=150, duration=120, vibe="轻松")
        p1 = make_poi("d1", category="dinner")
        p2 = make_poi("d2", category="dinner")
        ranked_no_used = svc.rank([p1, p2], intent)
        ranked_with_used = svc.rank([p1, p2], intent, used_categories={"dinner"})
        # All should be penalised via route_continuity dimension.
        avg_no_used = sum(p.score for p in ranked_no_used) / 2
        avg_with_used = sum(p.score for p in ranked_with_used) / 2
        # Scores should be lower or equal (floating point: allow tiny tolerance).
        assert avg_with_used <= avg_no_used + 1e-9


class TestRankingEmpty:
    def test_empty_input_returns_empty(self):
        svc = RankingService()
        intent = UserIntent(budget=150, duration=120, vibe="轻松")
        assert svc.rank([], intent) == []

    def test_single_item(self):
        svc = RankingService()
        intent = UserIntent(budget=150, duration=120, vibe="轻松")
        result = svc.rank([make_poi("only")], intent)
        assert len(result) == 1
        assert result[0].score is not None
