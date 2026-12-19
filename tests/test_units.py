import json
from datetime import UTC, datetime, timedelta

from post_tracer_ui import fuzzy
from post_tracer_ui.data import MockDataSource, detect_platform
from post_tracer_ui.format import ago, compact, signed
from post_tracer_ui.models import Platform, PostStatus
from post_tracer_ui.palette import TOKENS, load_palettes
from post_tracer_ui.settings import Settings
from post_tracer_ui.widgets.chips import Chips


def test_compact_and_signed():
    assert compact(999) == "999"
    assert compact(1_000) == "1k"
    assert compact(12_345) == "12.3k"
    assert compact(2_500_000) == "2.5M"
    assert compact(None) == "—"
    assert signed(1200) == "+1.2k"
    assert signed(-5) == "-5"


def test_ago():
    now = datetime(2026, 1, 2, tzinfo=UTC)
    assert ago(now - timedelta(hours=3), now) == "3h ago"
    assert ago(now - timedelta(days=2), now) == "2d ago"
    assert ago(now, now) == "now"


def test_fuzzy_prefers_title_matches():
    assert fuzzy.score("xyz", "dashboard") is None
    assert fuzzy.score("dsh", "dashboard") is not None
    title_hit = fuzzy.weighted("post", "Add post", "Campaign")
    category_hit = fuzzy.weighted("post", "Open in browser", "Post")
    assert title_hit > category_hit


def test_detect_platform():
    assert detect_platform("https://www.tiktok.com/@a/video/1") is Platform.TIKTOK
    assert detect_platform("https://youtu.be/abc") is Platform.YOUTUBE
    assert detect_platform("https://example.com") is None


def test_mock_data_is_consistent():
    data = MockDataSource()
    dash = data.dashboard()
    assert dash.total_posts == len(data.posts())
    assert sum(dash.status_counts.values()) == dash.total_posts
    campaign = data.campaigns()[0]
    assert all(p.campaign_id == campaign.id for p in data.posts(campaign_id=campaign.id))


def test_settings_defaults_and_roundtrip(isolated_config):
    s = Settings.load()
    assert s.show_scrollbars is False  # scrollbar is opt-in
    s.show_scrollbars = True
    s.overrides = {"midnight": {"primary": "#ff0000"}}
    s.save()
    again = Settings.load()
    assert again.show_scrollbars is True
    assert again.overrides["midnight"]["primary"] == "#ff0000"


def test_settings_tolerates_garbage(isolated_config):
    (isolated_config / "settings.json").write_text("{not json", encoding="utf-8")
    assert Settings.load().palette == "midnight"


def test_palette_overrides_and_user_files(isolated_config):
    (isolated_config / "palettes").mkdir()
    (isolated_config / "palettes" / "mine.json").write_text(
        json.dumps({"name": "mine", "dark": True, "colors": {"primary": "#123456", "bogus": "#fff"}}),
        encoding="utf-8",
    )
    palettes = load_palettes({"midnight": {"success": "#00ff00", "primary": "not-a-colour"}})
    assert palettes["mine"].hex("primary") == "#123456"
    assert set(palettes["mine"].colors) == set(TOKENS)  # missing tokens fall back
    assert palettes["midnight"].hex("success") == "#00FF00"
    assert palettes["midnight"].hex("primary") == "#7AA2FF"  # invalid override ignored


def test_chips_render_labels_and_colours():
    palette = load_palettes()["midnight"]
    chips = Chips(palette, caps="half", variant="soft")
    pill = chips.status(PostStatus.NOT_FOUND)
    assert "Not found" in pill.plain
    assert pill.plain.startswith("▐") and pill.plain.endswith("▌")
    assert chips.badge("24h").plain == " 24H "
    assert Chips(palette, caps="none").platform(Platform.TIKTOK).plain == " TikTok "
    solid = Chips(palette, variant="solid").badge("x", "error")
    assert solid.style.bgcolor.triplet.hex.lower() == palette.hex("error").lower()
