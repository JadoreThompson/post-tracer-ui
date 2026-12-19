"""Post Tracer terminal UI.

Layout:

    ◆ post tracer  Campaigns › Summer Launch                          MOCK DATA
    ───────────────────────────────────────────────────────────────────────────
     <view>                                    (scrolls with pgup / pgdn)
    ───────────────────────────────────────────────────────────────────────────
    enter open  a add  esc back                       ctrl+p commands  ctrl+q quit

Everything is reachable from the command palette (ctrl+p), which lists commands
grouped by category, opencode-style. Views contribute context commands.
"""

from __future__ import annotations

import webbrowser
from collections.abc import Callable

from rich.text import Text
from textual import work
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Container, Horizontal
from textual.widgets import Static

from .commands import Command, category_rank
from .api import DEFAULT_BASE_URL, ApiDataSource, normalize_base_url, validate_base_url
from .data import ApiUnavailable, DataError, DataSource, MockDataSource
from .palette import (
    Palette,
    default_css_variables,
    export_palette,
    load_palettes,
    palette_dir,
)
from .screens.forms import CampaignForm, ConfirmDialog, PostForm
from .screens.select import SelectDialog, SelectOption
from .settings import BADGE_VARIANTS, PILL_CAPS, Settings
from .views.base import View
from .views.campaigns import CampaignDetailView, CampaignsView
from .views.help import HelpView
from .views.palette_editor import PaletteEditorView
from .views.posts import PostDetailView, PostsView
from .views.settings import SettingsView
from .widgets.chips import Chips
from .widgets.common import hints_text

ViewFactory = Callable[[], View]


class TopBar(Horizontal):
    DEFAULT_CSS = """
    TopBar { height: 1; background: $panel; padding: 0 2; }
    TopBar #brand { width: auto; color: $primary; text-style: bold; }
    TopBar #crumbs { width: 1fr; padding-left: 2; }
    TopBar #source { width: auto; }
    """

    def compose(self) -> ComposeResult:
        yield Static("◆ post tracer", id="brand")
        yield Static(id="crumbs")
        yield Static(id="source")


class StatusBar(Horizontal):
    DEFAULT_CSS = """
    StatusBar { height: 1; background: $panel; padding: 0 2; }
    StatusBar #hints { width: 1fr; }
    StatusBar #global { width: auto; }
    """

    def compose(self) -> ComposeResult:
        yield Static(id="hints")
        yield Static(id="global")


class PostTracerApp(App):
    TITLE = "Post Tracer"
    ENABLE_COMMAND_PALETTE = False  # we ship our own, categorised palette

    CSS = """
    Screen { background: $background; color: $foreground; }
    #body { height: 1fr; }
    Toast { background: $surface; }

    /* Scrollbars are hidden unless enabled in settings; pgup/pgdn always scroll. */
    App.-hide-scrollbars * { scrollbar-size: 0 0; }
    * {
        scrollbar-background: $background;
        scrollbar-background-hover: $background;
        scrollbar-background-active: $background;
        scrollbar-color: $pt-border;
        scrollbar-color-hover: $pt-muted;
        scrollbar-color-active: $primary;
        scrollbar-size-vertical: 1;
    }
    """

    BINDINGS = [
        Binding("ctrl+q", "quit", "Quit", priority=True),
        Binding("ctrl+p", "command_palette", "Commands", priority=True),
        Binding("pageup", "page(-1)", show=False),
        Binding("pagedown", "page(1)", show=False),
        Binding("escape", "back", show=False),
        Binding("ctrl+r", "refresh", "Refresh", show=False),
        Binding("1", "goto('campaigns')", show=False),
        Binding("2", "goto('posts')", show=False),
        Binding("3", "goto('settings')", show=False),
        Binding("question_mark", "goto('help')", show=False),
    ]

    def __init__(
        self,
        data: DataSource | None = None,
        settings: Settings | None = None,
        *,
        base_url: str | None = None,
    ) -> None:
        super().__init__()
        self.settings = settings or Settings.load()
        self._base_url_override = base_url
        self.data: DataSource = data or ApiDataSource(self.base_url)
        # (ok, message): ok is None until the first request completes.
        self.connection: tuple[bool | None, str] = (None, "")
        self.palettes: dict[str, Palette] = load_palettes(self.settings.overrides)
        if self.settings.palette not in self.palettes:
            self.settings.palette = "midnight"
        self.palette = self.palettes[self.settings.palette]
        self.chips = self._make_chips()
        self._history: list[ViewFactory] = []

    # -- theme -----------------------------------------------------------------
    def get_theme_variable_defaults(self) -> dict[str, str]:
        return default_css_variables()

    @property
    def palette_dir(self):
        return palette_dir()

    def _make_chips(self) -> Chips:
        return Chips(self.palette, self.settings.pill_caps, self.settings.badge_variant)

    def apply_palette(self, palette: Palette, *, persist: bool = True) -> None:
        self.palette = palette
        self.chips = self._make_chips()
        theme = palette.to_theme()
        self.register_theme(theme)
        if self.theme == theme.name:
            # Same theme name, new colours: re-run Textual's theme application.
            self._watch_theme(theme.name)
        else:
            self.theme = theme.name
        if persist:
            self.settings.palette = palette.name
            self.settings.save()
        self.call_after_refresh(self._repaint_view)

    async def _repaint_view(self) -> None:
        view = self.view
        if isinstance(view, PaletteEditorView):
            view.on_palette_changed()
        elif view is not None:
            await view.reload()
        self.refresh_chrome()

    def set_palette_color(self, token: str, value: str | None) -> None:
        overrides = self.settings.overrides.setdefault(self.palette.name, {})
        if value is None:
            overrides.pop(token, None)
        else:
            overrides[token] = value
        if not overrides:
            self.settings.overrides.pop(self.palette.name, None)
        self.palette.overrides = dict(overrides)
        self.apply_palette(self.palette)

    def reset_palette(self) -> None:
        self.settings.overrides.pop(self.palette.name, None)
        self.palette.overrides = {}
        self.apply_palette(self.palette)
        self.notify(f"Reset {self.palette.name} to its defaults")

    def export_palette(self) -> None:
        path = export_palette(self.palette)
        self.notify(f"Exported to {path}", title="Palette")
        self.palettes = load_palettes(self.settings.overrides)

    # -- data source -----------------------------------------------------------
    @property
    def mock(self) -> bool:
        return isinstance(self.data, MockDataSource)

    @property
    def base_url(self) -> str:
        return normalize_base_url(self._base_url_override or self.settings.api_base_url or DEFAULT_BASE_URL)

    @property
    def base_url_overridden(self) -> bool:
        return bool(self._base_url_override)

    def set_connection(self, ok: bool, message: str = "") -> None:
        self.connection = (ok, message)
        self.refresh_chrome()
        if isinstance(self.view, SettingsView):
            self.view.refresh_api_status()

    def set_base_url(self, value: str) -> None:
        """Persist a new base URL ('' = default) and reconnect."""
        self.settings.api_base_url = value
        self.settings.save()
        self._base_url_override = None
        if self.mock:
            self.notify("Saved. Running with --mock, so it applies next launch.", title="Base URL")
            return
        self._reconnect()

    @work(exclusive=True, group="reconnect")
    async def _reconnect(self) -> None:
        old, self.data = self.data, ApiDataSource(self.base_url)
        if isinstance(old, ApiDataSource):
            await old.aclose()
        self.connection = (None, "")
        try:
            await self.data.campaigns()
        except DataError as exc:
            self.set_connection(not isinstance(exc, ApiUnavailable), str(exc))
            self.notify(str(exc), title="Base URL saved", severity="warning")
        else:
            self.set_connection(True)
            self.notify(f"Connected to {self.base_url}", title="Base URL saved")

    def action_refresh(self) -> None:
        if self.view is not None and self.view.needs_data:
            self.view.refetch()

    def api_error(self, exc: DataError) -> None:
        if isinstance(exc, ApiUnavailable):
            self.set_connection(False, str(exc))
        self.notify(str(exc), title="API error", severity="error")

    async def on_unmount(self) -> None:
        if isinstance(self.data, ApiDataSource):
            await self.data.aclose()

    # -- layout ----------------------------------------------------------------
    def compose(self) -> ComposeResult:
        yield TopBar()
        yield Container(id="body")
        yield StatusBar()

    def on_mount(self) -> None:
        self.set_class(not self.settings.show_scrollbars, "-hide-scrollbars")
        self.apply_palette(self.palette, persist=False)
        self.navigate(CampaignsView, reset=True)

    @property
    def view(self) -> View | None:
        try:
            return self.query_one("#body").query_children(View).first()
        except Exception:
            return None

    def refresh_chrome(self) -> None:
        view = self.view
        if view is None:
            return
        sep = Text(" › ", style=self.palette.hex("muted"))
        crumbs = Text(sep.plain, end="").join(
            Text(c, style="bold" if i == len(view.crumbs()) - 1 else self.palette.hex("muted"))
            for i, c in enumerate(view.crumbs())
        )
        self.query_one("#crumbs", Static).update(crumbs)
        self.query_one("#source", Static).update(self._source_chip())
        self.query_one("#hints", Static).update(hints_text(self.chips, view.hints()))
        self.query_one("#global", Static).update(
            hints_text(self.chips, [("ctrl+p", "commands"), ("ctrl+q", "quit")])
        )

    def _source_chip(self) -> Text:
        if self.mock:
            return self.chips.badge("mock data", "warning")
        ok, _ = self.connection
        label = self.data.label
        if ok:
            return self.chips.pill(label, "success", icon="●")
        if ok is False:
            return self.chips.pill(f"{label} offline", "error", icon="●")
        return self.chips.pill(label, "muted", icon="○")

    # -- routing ---------------------------------------------------------------
    def navigate(self, factory: ViewFactory, *, reset: bool = False) -> None:
        if reset:
            self._history.clear()
        self._history.append(factory)
        self._show(factory)

    def _show(self, factory: ViewFactory) -> None:
        async def swap() -> None:
            body = self.query_one("#body")
            await body.remove_children()
            await body.mount(factory())
            self.refresh_chrome()

        self.call_later(swap)

    def action_back(self) -> None:
        if len(self._history) > 1:
            self._history.pop()
            self._show(self._history[-1])

    def action_goto(self, name: str) -> None:
        views = {
            "campaigns": CampaignsView,
            "posts": PostsView,
            "settings": SettingsView,
            "help": HelpView,
        }
        self.navigate(views[name], reset=name != "help")

    def open_campaign(self, campaign_id: str | None) -> None:
        if campaign_id:
            self.navigate(lambda: CampaignDetailView(campaign_id))

    def open_post(self, post_id: str | None) -> None:
        if post_id:
            self.navigate(lambda: PostDetailView(post_id))

    def show_posts(self, **filters) -> None:
        self.navigate(lambda: PostsView(**filters))

    # -- scrolling -------------------------------------------------------------
    def action_page(self, direction: int) -> None:
        """pgup/pgdn: page the focused scrollable, else the current view."""
        node = self.focused
        while node is not None and not isinstance(node, App):
            if getattr(node, "is_view", False) or (
                node.allow_vertical_scroll and hasattr(node, "action_page_down")
            ):
                break
            node = node.parent
        target = node if node is not None and not isinstance(node, App) else self.view
        if target is not None:
            (target.scroll_page_down if direction > 0 else target.scroll_page_up)(animate=False)

    # -- command palette -------------------------------------------------------
    def global_commands(self) -> list[Command]:
        return [
            Command("nav.campaigns", "Campaigns", "Navigate", lambda: self.action_goto("campaigns"), "1"),
            Command("nav.posts", "Posts", "Navigate", lambda: self.action_goto("posts"), "2"),
            Command("nav.back", "Back", "Navigate", self.action_back, "esc"),
            Command("campaign.new", "New campaign", "Campaign", self.new_campaign),
            Command("post.add", "Add post", "Post", lambda: self.add_post(None)),
            Command("appearance.palette", "Switch palette…", "Appearance", self.action_pick_palette,
                    description="live preview", search="theme colors"),
            Command("appearance.edit", "Edit palette colours", "Appearance", self.action_edit_palette,
                    search="theme customise colors"),
            Command("appearance.scrollbars",
                    ("Hide" if self.settings.show_scrollbars else "Show") + " scrollbars",
                    "Appearance", self.action_toggle_scrollbars),
            Command("appearance.legend",
                    ("Hide" if self.settings.show_chart_legend else "Show") + " chart legend",
                    "Appearance", self.action_toggle_chart_legend),
            Command("appearance.chart_colours", "Edit chart colours", "Appearance",
                    lambda: self.action_edit_palette("chart-line"),
                    search="graph plot axis legend ticks line colors"),
            Command("appearance.caps", "Cycle pill end caps", "Appearance",
                    lambda: self.cycle_setting("pill_caps"), description=self.settings.pill_caps),
            Command("appearance.variant", "Cycle badge style", "Appearance",
                    lambda: self.cycle_setting("badge_variant"), description=self.settings.badge_variant),
            Command("system.settings", "Settings", "System", lambda: self.action_goto("settings"), "3"),
            Command("system.help", "Keybindings", "System", lambda: self.action_goto("help"), "?"),
            Command("system.quit", "Quit", "System", self.exit, "ctrl+q"),
        ]

    def collect_commands(self) -> list[Command]:
        contextual = self.view.commands() if self.view else []
        seen = {c.id for c in contextual}
        merged = contextual + [c for c in self.global_commands() if c.id not in seen]
        return sorted(merged, key=lambda c: category_rank(c.category))  # stable within category

    def action_command_palette(self) -> None:
        if isinstance(self.screen, SelectDialog):
            return
        commands = {c.id: c for c in self.collect_commands()}
        options = [
            SelectOption(c.title, c.id, description=c.description, category=c.category, footer=c.key,
                         search=c.search)
            for c in commands.values()
        ]

        def run(command_id: str | None) -> None:
            if command_id:
                commands[command_id].run()

        self.push_screen(SelectDialog("Commands", options, placeholder="Search commands"), run)

    # -- appearance ------------------------------------------------------------
    def action_pick_palette(self) -> None:
        original = self.palette
        options = [
            SelectOption(name, name, description="dark" if p.dark else "light",
                         category="Built-in" if p.source == "built-in" else "Custom",
                         footer="modified" if p.overrides else "", current=name == original.name)
            for name, p in self.palettes.items()
        ]

        def preview(name: str) -> None:
            self.apply_palette(self.palettes[name], persist=False)

        def done(name: str | None) -> None:
            self.apply_palette(self.palettes[name] if name else original, persist=bool(name))

        self.push_screen(SelectDialog("Palette", options, placeholder="Search palettes", on_move=preview), done)

    def action_edit_palette(self, token: str | None = None) -> None:
        if isinstance(self.view, PaletteEditorView):
            if token:
                self.view.select_token(token)
            return
        self.navigate(lambda: PaletteEditorView(token or "primary"))

    def action_toggle_scrollbars(self) -> None:
        self.settings.show_scrollbars = not self.settings.show_scrollbars
        self.settings.save()
        self.set_class(not self.settings.show_scrollbars, "-hide-scrollbars")
        self.call_after_refresh(self._repaint_view)

    def action_toggle_chart_legend(self) -> None:
        self.settings.show_chart_legend = not self.settings.show_chart_legend
        self.settings.save()
        self.call_after_refresh(self._repaint_view)

    def cycle_setting(self, name: str) -> None:
        choices = {"pill_caps": PILL_CAPS, "badge_variant": BADGE_VARIANTS}[name]
        current = getattr(self.settings, name)
        setattr(self.settings, name, choices[(choices.index(current) + 1) % len(choices)])
        self.settings.save()
        self.chips = self._make_chips()
        self.call_after_refresh(self._repaint_view)

    # -- data actions ------------------------------------------------------------
    def _refetch_view(self) -> None:
        if self.view and self.view.needs_data:
            self.view.refetch()

    async def _attempt(self, coro) -> str | None:
        """Run a mutation; return an error message for the form, or None."""
        try:
            await coro
        except DataError as exc:
            return str(exc)
        return None

    @work(group="mutate")
    async def new_campaign(self) -> None:
        async def submit(v) -> str | None:
            return await self._attempt(self.data.create_campaign(v.name, v.description))

        if result := await self.push_screen_wait(CampaignForm(submit=submit)):
            self.notify(f"Created {result.name}")
            self._refetch_view()

    @work(group="mutate")
    async def edit_campaign(self, campaign_id: str) -> None:
        try:
            campaign = await self.data.campaign(campaign_id)
        except DataError as exc:
            return self.api_error(exc)
        if campaign is None:
            return self.notify("Campaign no longer exists.", severity="warning")

        async def submit(v) -> str | None:
            return await self._attempt(self.data.update_campaign(campaign_id, v.name, v.description))

        if await self.push_screen_wait(CampaignForm(campaign, submit=submit)):
            self.notify("Campaign updated")
            self._refetch_view()

    @work(group="mutate")
    async def delete_campaign(self, campaign_id: str) -> None:
        try:
            campaign = await self.data.campaign(campaign_id)
            n = len(await self.data.posts(campaign_id=campaign_id)) if campaign else 0
        except DataError as exc:
            return self.api_error(exc)
        if campaign is None:
            return self.notify("Campaign no longer exists.", severity="warning")
        message = f"Delete “{campaign.name}” and its {n} posts? This can't be undone."
        if not await self.push_screen_wait(ConfirmDialog("Delete campaign", message)):
            return
        try:
            await self.data.delete_campaign(campaign_id)
        except DataError as exc:
            return self.api_error(exc)
        self.notify(f"Deleted {campaign.name}", severity="warning")
        if isinstance(self.view, CampaignDetailView):
            self.navigate(CampaignsView, reset=True)
        else:
            self._refetch_view()

    @work(group="mutate")
    async def add_post(self, campaign_id: str | None) -> None:
        try:
            campaigns = await self.data.campaigns()
        except DataError as exc:
            return self.api_error(exc)
        if not campaigns:
            return self.notify("Create a campaign first.", severity="warning")

        async def submit(v) -> str | None:
            return await self._attempt(self.data.create_post(v.campaign_id, v.url))

        if await self.push_screen_wait(PostForm(campaigns, campaign_id, submit=submit)):
            self.notify("Post added")
            self._refetch_view()

    @work(group="mutate")
    async def delete_post(self, post_id: str) -> None:
        if not await self.push_screen_wait(ConfirmDialog("Delete post", "Delete this post and its snapshots?")):
            return
        try:
            await self.data.delete_post(post_id)
        except DataError as exc:
            return self.api_error(exc)
        self.notify("Post deleted", severity="warning")
        self.action_back()

    def open_url(self, url: str) -> None:
        webbrowser.open(url)
        self.notify("Opened in browser")


def main(argv: list[str] | None = None) -> None:
    import argparse

    parser = argparse.ArgumentParser(prog="post-tracer-ui", description="Terminal UI for Post Tracer")
    parser.add_argument("--base-url", help="API base URL for this run (doesn't change settings)")
    parser.add_argument("--mock", action="store_true", help="use built-in sample data instead of the API")
    args = parser.parse_args(argv)
    if args.base_url and (error := validate_base_url(args.base_url)):
        parser.error(error)
    PostTracerApp(MockDataSource() if args.mock else None, base_url=args.base_url).run()
