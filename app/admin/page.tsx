"use client";

import { useEffect, useState } from "react";
import { Pill } from "@/components/chips";
import { useActions } from "@/components/actions";
import { useView } from "@/components/shell";
import { LoadState, SectionTitle, StatCard } from "@/components/ui";
import { ApiError } from "@/lib/api/fetcher";
import { useGetPollerInterval } from "@/lib/api/generated/admin/admin";
import { ICONS } from "@/lib/commands";
import { span, stamp } from "@/lib/format";
import { parseDate } from "@/lib/models";

/** 503 from the admin endpoints: the API is up but the poller isn't running. */
const pollerDown = (error: unknown) => error instanceof ApiError && error.status === 503;

export default function AdminPage() {
  const actions = useActions();
  const query = useGetPollerInterval({
    query: {
      refetchInterval: (q) => (q.state.data?.collecting ? 5_000 : 30_000),
      retry: (count, error) => !pollerDown(error) && !(error instanceof ApiError && error.status < 500) && count < 1,
    },
  });
  const poller = query.data;
  const nextRun = parseDate(poller?.next_run_at ?? null);

  // Tick the countdown locally; refetch once the next cycle should have started.
  const [now, setNow] = useState(() => Date.now());
  useEffect(() => {
    const timer = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(timer);
  }, []);
  const remaining = nextRun ? Math.max(0, (nextRun.getTime() - now) / 1000) : null;
  const { refetch } = query;
  const due = remaining === 0;
  useEffect(() => {
    if (due) refetch();
  }, [due, refetch]);

  const changeInterval = () => actions.changePollerInterval(poller?.interval_seconds);
  const canEdit = !!poller;

  useView({
    crumbs: ["Admin"],
    hints: canEdit ? [["i", "change interval"]] : [],
    commands: [
      {
        id: "poller.interval",
        title: "Change poller interval…",
        category: "Poller",
        run: changeInterval,
        key: "i",
        description: poller ? `now every ${span(poller.interval_seconds)}` : undefined,
      },
    ],
    keys: { i: changeInterval },
  });

  return (
    <div className="page">
      <SectionTitle extra={<PollerState loading={query.isPending} error={query.error} collecting={poller?.collecting} />}>
        Analytics poller
      </SectionTitle>

      {poller ? (
        <>
          <div className="cards">
            <StatCard
              label="Interval"
              value={span(poller.interval_seconds)}
              rows={[["seconds", poller.interval_seconds.toLocaleString()]]}
            />
            <StatCard
              label="Next run"
              value={poller.collecting ? "now" : remaining === null ? "—" : span(remaining)}
              rows={[["at", poller.collecting ? "collecting…" : stamp(nextRun)]]}
            />
          </div>
          <p className="state muted">
            <button type="button" className="link-key" onClick={changeInterval}>
              i
            </button>{" "}
            change the interval · a new interval takes effect right away: the next cycle is rescheduled to that
            long after the previous one finished
          </p>
        </>
      ) : pollerDown(query.error) ? (
        <div className="state">
          <p className="muted">
            The API is up but can&apos;t reach the analytics poller. Start it with the poller CLI, and set{" "}
            <code>POLLER_URL</code> on the API if it isn&apos;t on the default address.
          </p>
          <p className="muted">
            <button type="button" className="link-key" onClick={() => refetch()}>
              ctrl+r
            </button>{" "}
            retry
          </p>
        </div>
      ) : (
        <LoadState error={query.error} retry={() => refetch()} />
      )}
    </div>
  );
}

function PollerState({ loading, error, collecting }: { loading: boolean; error: unknown; collecting?: boolean }) {
  if (loading) return <Pill tone="muted" icon={ICONS.ring}>checking</Pill>;
  if (pollerDown(error)) return <Pill tone="error" icon={ICONS.dot}>not running</Pill>;
  if (error) return <Pill tone="warning" icon={ICONS.dot}>unknown</Pill>;
  return collecting ? (
    <Pill tone="info" icon={ICONS.half}>collecting</Pill>
  ) : (
    <Pill tone="success" icon={ICONS.dot}>idle</Pill>
  );
}
