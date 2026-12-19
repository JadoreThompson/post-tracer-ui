"""Charts built on textual-plot."""

from __future__ import annotations

from collections.abc import Sequence

from textual_plot import DurationFormatter, HiResMode, LegendLocation, NumericAxisFormatter, PlotWidget

from ..format import compact
from ..models import Post


class CompactFormatter(NumericAxisFormatter):
    """Numeric ticks labelled like the rest of the UI: 1.2k, 3.4M."""

    def get_labels_for_ticks(self, ticks: Sequence[float]) -> list[str]:
        return [compact(int(round(t))) for t in ticks]


class ViewsChart(PlotWidget):
    """Line graph of a post's views against time since upload.

    Vertical markers show the 24h and 48h analytics windows. Focus the chart
    (tab) to zoom with +/- and pan with the arrow keys; r resets.

    Every part is coloured from `chart-*` / `legend-*` palette tokens, so it
    can be themed in the palette editor independently of the rest of the UI.
    """

    DEFAULT_CSS = """
    ViewsChart {
        height: 16;
        margin-top: 1;
        background: $pt-chart-background;
    }
    ViewsChart Grid, ViewsChart Canvas { background: $pt-chart-background; }
    ViewsChart > .plot--axis { color: $pt-chart-axis; }
    ViewsChart:focus > .plot--axis { color: $pt-chart-axis-focus; }
    ViewsChart > .plot--tick { color: $pt-chart-ticks; text-style: none; }
    ViewsChart > .plot--label { color: $pt-chart-labels; text-style: italic; }
    ViewsChart #legend {
        border: round $pt-legend-border;
        background: $pt-legend-background;
        color: $pt-legend-text;
        padding: 0 1;
    }
    ViewsChart #legend.dragged { border: round $pt-chart-axis-focus; }
    """

    def __init__(self, post: Post, **kwargs) -> None:
        super().__init__(**kwargs)
        self.post = post

    def on_mount(self) -> None:
        # Textual also runs PlotWidget.on_mount (after this one), which clears
        # the plot, so draw once mounting has finished.
        self.call_after_refresh(self.draw)

    def draw(self) -> None:
        palette = self.app.palette
        post = self.post
        self.clear()
        self.set_x_formatter(DurationFormatter())
        self.set_y_formatter(CompactFormatter())
        self.set_xlabel("time since upload")
        self.set_ylabel("views")
        if not post.timeline:
            return
        x = [(s.captured_at - post.uploaded_at).total_seconds() for s in post.timeline]
        y = [s.metrics.views for s in post.timeline]
        last = x[-1]
        for hours in (24, 48):
            if hours * 3600 <= last:
                self.add_v_line(hours * 3600, palette.hex("chart-marker"), label=f"{hours}h window")
        self.plot(x, y, line_style=palette.hex("chart-line"), hires_mode=HiResMode.BRAILLE, label="views")
        self.show_legend(LegendLocation.TOPLEFT, is_visible=self.app.settings.show_chart_legend)
        self.set_xlimits(0, last)
        self.set_ylimits(0, max(y) * 1.05 or 1)
