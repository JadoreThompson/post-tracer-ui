import pytest
from textual.widgets import Input, OptionList

from post_tracer_ui.app import PostTracerApp
from post_tracer_ui.data import MockDataSource
from post_tracer_ui.screens.select import SelectDialog
from post_tracer_ui.settings import Settings
from post_tracer_ui.views.campaigns import CampaignDetailView, CampaignsView
from post_tracer_ui.views.palette_editor import PaletteEditorView
from post_tracer_ui.views.posts import PostDetailView, PostsView

SIZE = (120, 30)


def make_app(**kwargs) -> PostTracerApp:
    return PostTracerApp(MockDataSource(), **kwargs)


async def settle(pilot, app, view_type=None):
    """Wait until `view_type` is shown and has finished loading its data."""
    for _ in range(100):
        await pilot.pause(0.02)
        view = app.view
        if (view_type is None or isinstance(view, view_type)) and view is not None and (
            view.loaded or view.error is not None
        ):
            await pilot.pause(0.02)
            return
    raise AssertionError(f"expected loaded {view_type}, got {type(app.view)}")


def palette_rows(dialog: SelectDialog) -> list[str]:
    olist = dialog.query_one(OptionList)
    rows = []
    for i in range(olist.option_count):
        opt = olist.get_option_at_index(i)
        rows.append(("# " if opt.disabled else "") + (str(opt.prompt) if opt.disabled else dialog._visible[int(opt.id)].title))
    return rows


async def test_ctrl_q_quits():
    app = make_app()
    async with app.run_test(size=SIZE) as pilot:
        await settle(pilot, app, CampaignsView)
        await pilot.press("ctrl+q")
        await pilot.pause()
    assert app.return_code == 0 and not app.is_running


async def test_ctrl_q_quits_from_inside_dialog():
    app = make_app()
    async with app.run_test(size=SIZE) as pilot:
        await settle(pilot, app, CampaignsView)
        await pilot.press("ctrl+p")
        await pilot.pause()
        await pilot.press("ctrl+q")
        await pilot.pause()
    assert not app.is_running


async def test_palette_lists_categories_and_runs_commands():
    app = make_app()
    async with app.run_test(size=SIZE) as pilot:
        await settle(pilot, app, CampaignsView)
        await pilot.press("ctrl+p")
        await pilot.pause()
        dialog = app.screen
        assert isinstance(dialog, SelectDialog)
        rows = palette_rows(dialog)
        headers = [r[2:] for r in rows if r.startswith("# ") and r != "# "]
        assert headers[:2] == ["Campaign", "Post"]
        assert {"Navigate", "Appearance", "System"} <= set(headers)
        # Highlight starts on a real command, not a header.
        assert dialog.selected is not None
        await pilot.press(*"posts")
        await pilot.pause()
        assert dialog.selected.title == "Posts"
        await pilot.press("enter")
        await settle(pilot, app, PostsView)


async def test_palette_navigation_skips_headers_and_escape_closes():
    app = make_app()
    async with app.run_test(size=SIZE) as pilot:
        await settle(pilot, app, CampaignsView)
        await pilot.press("ctrl+p")
        await pilot.pause()
        dialog = app.screen
        seen = []
        for _ in range(6):
            seen.append(dialog.selected)
            await pilot.press("down")
        assert all(s is not None for s in seen)
        await pilot.press("escape")
        await pilot.pause()
        assert not isinstance(app.screen, SelectDialog)


async def test_view_commands_appear_in_palette():
    app = make_app()
    async with app.run_test(size=SIZE) as pilot:
        await settle(pilot, app, CampaignsView)
        await pilot.press("2")
        await settle(pilot, app, PostsView)
        ids = {c.id for c in app.collect_commands()}
        assert {"filter.platform", "filter.status", "post.add"} <= ids


async def test_pageup_pagedown_scroll_the_view():
    app = make_app()
    async with app.run_test(size=(120, 24)) as pilot:
        await settle(pilot, app, CampaignsView)
        await pilot.press("2")
        await settle(pilot, app, PostsView)
        view = app.view
        assert view.max_scroll_y > 0
        await pilot.press("pagedown")
        await pilot.pause()
        assert view.scroll_y > 0
        await pilot.press("pageup")
        await pilot.pause()
        assert view.scroll_y == 0


async def test_scrollbars_hidden_by_default_and_toggle_persists(isolated_config):
    app = make_app()
    async with app.run_test(size=SIZE) as pilot:
        await settle(pilot, app, CampaignsView)
        assert app.has_class("-hide-scrollbars")
        assert app.view.styles.scrollbar_size_vertical == 0
        app.action_toggle_scrollbars()
        await pilot.pause()
        assert not app.has_class("-hide-scrollbars")
        assert app.view.styles.scrollbar_size_vertical == 1
    assert Settings.load().show_scrollbars is True


async def test_number_keys_do_not_navigate_while_typing():
    app = make_app()
    async with app.run_test(size=SIZE) as pilot:
        await settle(pilot, app, CampaignsView)
        await pilot.press("slash")
        await pilot.press("2")
        await pilot.pause()
        assert isinstance(app.view, CampaignsView)
        assert app.view.query_one("#search", Input).value == "2"


async def test_drill_down_and_back():
    app = make_app()
    async with app.run_test(size=SIZE) as pilot:
        await settle(pilot, app, CampaignsView)
        await pilot.press("enter")
        await settle(pilot, app, CampaignDetailView)
        await pilot.press("enter")
        await settle(pilot, app, PostDetailView)
        await pilot.press("escape")
        await settle(pilot, app, CampaignDetailView)
        await pilot.press("escape")
        await settle(pilot, app, CampaignsView)


async def test_palette_edit_applies_live_and_persists():
    app = make_app()
    async with app.run_test(size=SIZE) as pilot:
        await settle(pilot, app, CampaignsView)
        app.action_edit_palette()
        await settle(pilot, app, PaletteEditorView)
        await pilot.press("enter")  # edit highlighted token (primary)
        await pilot.pause()
        value = app.view.query_one("#value", Input)
        value.value = "#ff00aa"
        await pilot.press("enter")
        for _ in range(20):
            await pilot.pause(0.02)
        assert app.get_css_variables()["primary"].lower() == "#ff00aa"
        assert app.chips.palette.hex("primary") == "#FF00AA"
    assert Settings.load().overrides["midnight"]["primary"] == "#ff00aa"


async def test_switch_palette_via_picker():
    app = make_app()
    async with app.run_test(size=SIZE) as pilot:
        await settle(pilot, app, CampaignsView)
        app.action_pick_palette()
        await pilot.pause()
        await pilot.press(*"paper", "enter")
        for _ in range(10):
            await pilot.pause(0.02)
        assert app.palette.name == "paper"
        assert app.theme == "pt-paper"
    assert Settings.load().palette == "paper"


async def test_palette_picker_cancel_restores_original():
    app = make_app()
    async with app.run_test(size=SIZE) as pilot:
        await settle(pilot, app, CampaignsView)
        app.action_pick_palette()
        await pilot.pause()
        await pilot.press("down")  # live preview of another palette
        await pilot.pause()
        await pilot.press("escape")
        await pilot.pause()
        assert app.palette.name == "midnight"


async def test_create_campaign_via_form():
    app = make_app()
    async with app.run_test(size=SIZE) as pilot:
        await settle(pilot, app, CampaignsView)
        before = len(await app.data.campaigns())
        await pilot.press("n")
        await pilot.pause()
        await pilot.press(*"Launch", "enter", "enter")
        for _ in range(10):
            await pilot.pause(0.02)
        assert len(await app.data.campaigns()) == before + 1


async def test_post_detail_plots_views_over_time():
    from post_tracer_ui.widgets.charts import ViewsChart

    app = make_app()
    async with app.run_test(size=(120, 40)) as pilot:
        await settle(pilot, app, CampaignsView)
        post = next(p for p in await app.data.posts() if len(p.timeline) > 20)
        app.open_post(post.id)
        await settle(pilot, app, PostDetailView)
        chart = app.view.query_one(ViewsChart)
        for _ in range(10):
            await pilot.pause(0.02)
        (line,) = chart._datasets
        assert list(line.y) == [s.metrics.views for s in post.timeline]
        assert line.x[0] > 0  # seconds since upload
        assert [v.x for v in chart._v_lines] == [24 * 3600, 48 * 3600]


async def test_app_lands_on_campaigns_without_dashboard():
    app = make_app()
    async with app.run_test(size=SIZE) as pilot:
        await settle(pilot, app, CampaignsView)
        ids = {c.id for c in app.collect_commands()}
        assert "nav.dashboard" not in ids
        await pilot.press("3")
        from post_tracer_ui.views.settings import SettingsView

        await settle(pilot, app, SettingsView)


async def test_chart_uses_chart_tokens_and_legend_toggles():
    from post_tracer_ui.widgets.charts import ViewsChart

    app = make_app()
    async with app.run_test(size=(120, 40)) as pilot:
        await settle(pilot, app, CampaignsView)
        app.set_palette_color("chart-line", "#00ff88")
        app.set_palette_color("chart-axis", "#ff0044")
        post = next(p for p in await app.data.posts() if len(p.timeline) > 20)
        app.open_post(post.id)
        await settle(pilot, app, PostDetailView)
        for _ in range(10):
            await pilot.pause(0.02)
        chart = app.view.query_one(ViewsChart)
        assert chart._datasets[0].line_style.lower() == "#00ff88"
        axis = chart.get_component_rich_style("plot--axis")
        assert axis.color.triplet.hex.lower() == "#ff0044"
        assert chart.query_one("#legend").display
        app.action_toggle_chart_legend()
        for _ in range(10):
            await pilot.pause(0.02)
        assert not app.view.query_one(ViewsChart).query_one("#legend").display
    assert Settings.load().show_chart_legend is False


async def test_edit_chart_colours_command_selects_chart_token():
    app = make_app()
    async with app.run_test(size=SIZE) as pilot:
        await settle(pilot, app, CampaignsView)
        next(c for c in app.collect_commands() if c.id == "appearance.chart_colours").run()
        await settle(pilot, app, PaletteEditorView)
        await pilot.pause(0.1)
        assert app.view.token == "chart-line"


# -- API integration ----------------------------------------------------------
import httpx2  # noqa: E402

from post_tracer_ui.api import DEFAULT_BASE_URL, ApiDataSource  # noqa: E402
from post_tracer_ui.views.settings import SettingsView  # noqa: E402


def refusing_api() -> ApiDataSource:
    def refuse(request):
        raise httpx2.ConnectError("refused", request=request)

    return ApiDataSource("http://api.test", transport=httpx2.MockTransport(refuse))


async def test_base_url_input_shows_placeholder_when_empty():
    app = make_app()
    async with app.run_test(size=SIZE) as pilot:
        await settle(pilot, app, CampaignsView)
        await pilot.press("3")
        await settle(pilot, app, SettingsView)
        field = app.view.query_one("#base-url", Input)
        assert field.value == ""
        assert field.placeholder == DEFAULT_BASE_URL


async def test_base_url_input_shows_current_value_and_saves(isolated_config):
    settings = Settings.load()
    settings.api_base_url = "http://10.0.0.5:9000"
    settings.save()
    app = make_app()
    async with app.run_test(size=SIZE) as pilot:
        await settle(pilot, app, CampaignsView)
        await pilot.press("3")
        await settle(pilot, app, SettingsView)
        field = app.view.query_one("#base-url", Input)
        assert field.value == "http://10.0.0.5:9000"
        field.focus()
        field.value = "not a url"
        await pilot.press("enter")
        await pilot.pause()
        assert field.has_class("-invalid")
        assert Settings.load().api_base_url == "http://10.0.0.5:9000"  # rejected
        field.value = "https://tracer.example.com"
        await pilot.press("enter")
        await pilot.pause()
    assert Settings.load().api_base_url == "https://tracer.example.com"


async def test_unreachable_api_shows_error_state_and_offline_chip():
    app = PostTracerApp(refusing_api())
    async with app.run_test(size=SIZE) as pilot:
        await settle(pilot, app, CampaignsView)
        assert app.view.error and "Can't reach the API" in app.view.error
        assert app.connection[0] is False
        source = str(app.query_one("#source").render())
        assert "offline" in source


async def test_cli_base_url_overrides_settings_without_saving(isolated_config):
    app = PostTracerApp(base_url="http://override.test:1234")
    assert app.base_url == "http://override.test:1234"
    assert app.data.label == "override.test:1234"
    assert Settings.load().api_base_url == ""
