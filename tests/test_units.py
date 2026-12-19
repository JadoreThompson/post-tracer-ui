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


async def test_mock_data_is_consistent():
    data = MockDataSource()
    dash = await data.dashboard()
    assert dash.total_posts == len(await data.posts())
    assert sum(dash.status_counts.values()) == dash.total_posts
    campaign = (await data.campaigns())[0]
    assert all(p.campaign_id == campaign.id for p in await data.posts(campaign_id=campaign.id))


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


def test_chips_share_one_geometry():
    """Badges, pills and keycaps all pad one cell each side on a full background."""
    palette = load_palettes()["midnight"]
    chips = Chips(palette)
    samples = [
        chips.status(PostStatus.NOT_FOUND),
        chips.platform(Platform.TIKTOK),
        chips.badge("24h"),
        chips.keycap("ctrl+p"),
        chips.delta(1200, str),
        chips.delta(0, str),
    ]
    for chip in samples:
        assert chip.plain.startswith(" ") and chip.plain.endswith(" ")
        assert not chip.plain.startswith("  ") and not chip.plain.endswith("  ")
        bg = chip.style.bgcolor if chip.style else None
        assert bg is not None or all(span.style.bgcolor for span in chip.spans)
    assert chips.status(PostStatus.ACTIVE).plain == " ● Active "
    assert chips.badge("24h").plain == " 24H "
    assert chips.join(chips.badge("a"), chips.badge("b")).plain == " A   B "


def test_round_caps_wrap_label():
    chips = Chips(load_palettes()["midnight"], caps="round")
    assert chips.platform(Platform.TIKTOK).plain == "\ue0b6TikTok\ue0b4"


def test_solid_badge_uses_tone_background():
    palette = load_palettes()["midnight"]
    solid = Chips(palette, variant="solid").badge("x", "error")
    assert solid.style.bgcolor.triplet.hex.lower() == palette.hex("error").lower()


def test_chart_tokens_follow_interface_colours_until_overridden():
    palette = load_palettes({"midnight": {"primary": "#112233"}})["midnight"]
    assert palette.hex("chart-line") == "#112233"  # follows overridden primary
    assert palette.derived_from("chart-line") == "primary"
    palette.overrides["chart-line"] = "#abcdef"
    assert palette.hex("chart-line") == "#ABCDEF"
    assert palette.derived_from("chart-line") is None
    assert palette.hex("legend-border") == palette.hex("border")


def test_export_keeps_chart_tokens_linked(isolated_config):
    from post_tracer_ui.palette import export_palette

    palette = load_palettes({"midnight": {"chart-axis": "#ff0000"}})["midnight"]
    data = json.loads(export_palette(palette).read_text(encoding="utf-8"))
    assert data["colors"]["chart-axis"] == "#ff0000"
    assert "chart-line" not in data["colors"]
