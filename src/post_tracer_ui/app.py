from __future__ import annotations

import argparse
from typing import Any

from rich.text import Text
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical
from textual.widgets import Button, ContentSwitcher, Footer, Header, Static

from .api import PostTracerAPI
from .config import resolve_api_url
from .screens.modals import HelpModal
from .views.campaigns import CampaignsView
from .views.dashboard import DashboardView
from .views.posts import PostsView

NAV_ITEMS = [
    ("dashboard", "Dashboard", "d"),
    ("campaigns", "Campaigns", "c"),
    ("posts", "Posts", "p"),
]


class PostTracerApp(App[None]):
    """Main application shell for the Post Tracer terminal UI."""

    CSS_PATH = "post_tracer.tcss"
    TITLE = "Post Tracer"
    SUB_TITLE = "Social campaign analytics"

    BINDINGS = [
        Binding("q", "quit", "Quit"),
        Binding("d", "show_dashboard", "Dashboard"),
        Binding("c", "show_campaigns", "Campaigns"),
        Binding("p", "show_posts", "Posts"),
        Binding("r", "refresh_view", "Refresh"),
        Binding("question_mark", "help", "Help"),
    ]

    def __init__(self, *, api: Any, api_url: str) -> None:
        super().__init__()
        self.api = api
        self.api_url = api_url
        self._current_view = "dashboard"

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        with Horizontal(id="shell"):
            with Vertical(id="sidebar"):
                yield Static(
                    "[bold #38bdf8]◆ POST TRACER[/]\n[#64748b]campaign analytics[/]",
                    id="brand",
                )
                with Vertical(id="nav"):
                    for view_name, label, key in NAV_ITEMS:
                        yield Button(
                            f"[bold]{key}[/]  {label}",
                            id=f"nav-{view_name}",
                            classes="nav-button",
                        )
                yield Static("", id="sidebar-spacer")
                yield Static("", id="connection-status")
            with ContentSwitcher(initial="view-dashboard", id="main-switcher"):
                yield DashboardView(id="view-dashboard")
                yield CampaignsView(id="view-campaigns")
                yield PostsView(id="view-posts")
        yield Footer()

    def on_mount(self) -> None:
        self._update_nav()
        self.set_connected(None)
        self.show_view("dashboard")

    async def on_unmount(self) -> None:
        close = getattr(self.api, "close", None)
        if close is not None:
            await close()

    def _update_nav(self) -> None:
        for view_name, _, _ in NAV_ITEMS:
            button = self.query_one(f"#nav-{view_name}", Button)
            button.set_class(view_name == self._current_view, "active")

    def set_connected(self, connected: bool | None) -> None:
        status = self.query_one("#connection-status", Static)
        if connected is None:
            status.update(
                Text.assemble(
                    ("● ", "#fbbf24"),
                    ("Connecting…\n", "bold #fbbf24"),
                    (self.api_url, "#64748b"),
                )
            )
        elif connected:
            status.update(
                Text.assemble(
                    ("● ", "#34d399"),
                    ("Connected\n", "bold #34d399"),
                    (self.api_url, "#64748b"),
                )
            )
        else:
            status.update(
                Text.assemble(
                    ("● ", "#f87171"),
                    ("Offline\n", "bold #f87171"),
                    (self.api_url, "#64748b"),
                )
            )

    def show_view(self, view_name: str, **activate_kwargs: Any) -> None:
        self._current_view = view_name
        switcher = self.query_one("#main-switcher", ContentSwitcher)
        switcher.current = f"view-{view_name}"
        self._update_nav()
        view = self.query_one(f"#view-{view_name}")
        self.run_worker(
            view.activate(**activate_kwargs),
            group="view-load",
            exclusive=True,
        )

    def _view_navigation_allowed(self) -> bool:
        return len(self.screen_stack) == 1

    def action_show_dashboard(self) -> None:
        if self._view_navigation_allowed():
            self.show_view("dashboard")

    def action_show_campaigns(self) -> None:
        if self._view_navigation_allowed():
            self.show_view("campaigns")

    def action_show_posts(self) -> None:
        if self._view_navigation_allowed():
            self.show_view("posts")

    def action_refresh_view(self) -> None:
        if not self._view_navigation_allowed():
            active_screen = self.screen
            refresh_data = getattr(active_screen, "refresh_data", None)
            if refresh_data is not None:
                self.run_worker(refresh_data(), group="screen-refresh", exclusive=True)
            return
        view = self.query_one(f"#view-{self._current_view}")
        activate = getattr(view, "activate", None)
        if activate is not None:
            self.run_worker(activate(), group="view-load", exclusive=True)

    def action_help(self) -> None:
        if self._view_navigation_allowed():
            self.push_screen(HelpModal(self.api_url))

    def on_button_pressed(self, event: Button.Pressed) -> None:
        button_id = event.button.id or ""
        if button_id.startswith("nav-"):
            self.show_view(button_id.removeprefix("nav-"))


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        prog="post-tracer-ui",
        description="Terminal UI for the Post Tracer API.",
    )
    parser.add_argument(
        "--api-url",
        default=None,
        help="Base URL of the Post Tracer API (defaults to $POST_TRACER_API_URL "
        "or http://localhost:8000).",
    )
    args = parser.parse_args(argv)
    api_url = resolve_api_url(args.api_url)
    api = PostTracerAPI(api_url)
    app = PostTracerApp(api=api, api_url=api_url)
    app.run()
