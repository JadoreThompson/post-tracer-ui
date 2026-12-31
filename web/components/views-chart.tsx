"use client";

/**
 * Line graph of a post's views against time since upload. Vertical markers show
 * the 24h and 48h analytics windows; hover for the nearest snapshot.
 *
 * Every part is coloured from `chart-*` / `legend-*` palette tokens, so it can be
 * themed in the palette editor independently of the rest of the UI.
 */
import { useEffect, useMemo, useRef, useState } from "react";
import { compact, duration, stamp } from "@/lib/format";
import type { Post } from "@/lib/models";

const HEIGHT = 280;
const PAD = { top: 16, right: 24, bottom: 40, left: 64 };

function niceTicks(max: number, count = 5): number[] {
  if (max <= 0) return [0];
  const raw = max / count;
  const mag = 10 ** Math.floor(Math.log10(raw));
  const step = [1, 2, 2.5, 5, 10].map((m) => m * mag).find((s) => s >= raw) ?? raw;
  const ticks: number[] = [];
  for (let v = 0; v <= max + 1e-9; v += step) ticks.push(v);
  return ticks;
}

function timeTicks(max: number): number[] {
  const hours = max / 3600;
  const step = [1, 2, 3, 6, 12, 24, 48, 72, 168].find((h) => hours / h <= 8) ?? 336;
  const ticks: number[] = [];
  for (let h = 0; h <= hours + 1e-9; h += step) ticks.push(h * 3600);
  return ticks;
}

export function ViewsChart({ post, showLegend }: { post: Post; showLegend: boolean }) {
  const ref = useRef<HTMLDivElement>(null);
  const [width, setWidth] = useState(800);
  const [hover, setHover] = useState<number | null>(null);

  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    const observer = new ResizeObserver(([entry]) => setWidth(Math.max(320, entry.contentRect.width)));
    observer.observe(el);
    return () => observer.disconnect();
  }, []);

  const points = useMemo(
    () =>
      post.timeline.map((s) => ({
        x: (s.capturedAt.getTime() - post.uploadedAt.getTime()) / 1000,
        y: s.metrics.views,
        at: s.capturedAt,
      })),
    [post],
  );

  const xMax = Math.max(points.at(-1)?.x ?? 1, 1);
  const yTicks = niceTicks(Math.max(...points.map((p) => p.y), 1) * 1.05);
  const yMax = yTicks.at(-1) || 1;
  const innerW = width - PAD.left - PAD.right;
  const innerH = HEIGHT - PAD.top - PAD.bottom;
  const sx = (x: number) => PAD.left + (Math.max(0, x) / xMax) * innerW;
  const sy = (y: number) => PAD.top + innerH - (y / yMax) * innerH;

  const path = points.map((p, i) => `${i ? "L" : "M"}${sx(p.x).toFixed(1)},${sy(p.y).toFixed(1)}`).join(" ");
  const markers = [24, 48].filter((h) => h * 3600 <= xMax);

  const onMove = (e: React.MouseEvent<SVGSVGElement>) => {
    const box = e.currentTarget.getBoundingClientRect();
    const x = ((e.clientX - box.left - PAD.left) / innerW) * xMax;
    let best = 0;
    points.forEach((p, i) => {
      if (Math.abs(p.x - x) < Math.abs(points[best].x - x)) best = i;
    });
    setHover(points.length ? best : null);
  };
  const h = hover !== null ? points[hover] : null;

  return (
    <div className="chart" ref={ref}>
      <svg
        width={width}
        height={HEIGHT}
        onMouseMove={onMove}
        onMouseLeave={() => setHover(null)}
        role="img"
        aria-label="Views over time"
      >
        {yTicks.map((t) => (
          <g key={`y${t}`}>
            <line x1={PAD.left} x2={width - PAD.right} y1={sy(t)} y2={sy(t)} className="chart-grid" />
            <text x={PAD.left - 8} y={sy(t)} className="chart-tick" textAnchor="end" dominantBaseline="middle">
              {compact(Math.round(t))}
            </text>
          </g>
        ))}
        {timeTicks(xMax).map((t) => (
          <text key={`x${t}`} x={sx(t)} y={PAD.top + innerH + 16} className="chart-tick" textAnchor="middle">
            {duration(t)}
          </text>
        ))}
        <line x1={PAD.left} x2={PAD.left} y1={PAD.top} y2={PAD.top + innerH} className="chart-axis" />
        <line x1={PAD.left} x2={width - PAD.right} y1={PAD.top + innerH} y2={PAD.top + innerH} className="chart-axis" />
        {markers.map((hours) => (
          <g key={hours}>
            <line
              x1={sx(hours * 3600)}
              x2={sx(hours * 3600)}
              y1={PAD.top}
              y2={PAD.top + innerH}
              className="chart-marker"
            />
            <text x={sx(hours * 3600) + 4} y={PAD.top + 10} className="chart-marker-label">
              {hours}h window
            </text>
          </g>
        ))}
        <path d={path} className="chart-line" />
        {points.length === 1 && <circle cx={sx(points[0].x)} cy={sy(points[0].y)} r={3} className="chart-dot" />}
        {h && (
          <g>
            <line x1={sx(h.x)} x2={sx(h.x)} y1={PAD.top} y2={PAD.top + innerH} className="chart-axis-focus" />
            <circle cx={sx(h.x)} cy={sy(h.y)} r={4} className="chart-dot" />
          </g>
        )}
        <text x={PAD.left + innerW / 2} y={HEIGHT - 6} className="chart-label" textAnchor="middle">
          time since upload
        </text>
        <text
          x={14}
          y={PAD.top + innerH / 2}
          className="chart-label"
          textAnchor="middle"
          transform={`rotate(-90 14 ${PAD.top + innerH / 2})`}
        >
          views
        </text>
      </svg>
      {showLegend && (
        <div className="chart-legend" style={{ left: PAD.left + 12, top: PAD.top + 8 }}>
          <span className="chart-legend-line" /> views
          {markers.length > 0 && (
            <>
              <span className="chart-legend-marker" /> analytics window
            </>
          )}
        </div>
      )}
      {h && (
        <div className="chart-tooltip" style={{ left: Math.min(sx(h.x) + 12, width - 180), top: PAD.top + 8 }}>
          <div className="muted">
            {stamp(h.at)} · {duration(h.x)}
          </div>
          <strong>{h.y.toLocaleString()}</strong> views
        </div>
      )}
    </div>
  );
}
