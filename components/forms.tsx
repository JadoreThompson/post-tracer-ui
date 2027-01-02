"use client";

/**
 * Campaign / post forms and the confirm dialog. Submitting calls `submit`; a
 * returned string is a server error shown inline, so the input is kept.
 */
import { useState, type FormEvent, type KeyboardEvent, type ReactNode } from "react";
import { AnalyticsPill, Keycap, Pill, PlatformPill } from "@/components/chips";
import { DialogHeader, Modal } from "@/components/select-dialog";
import { parseSpan, span } from "@/lib/format";
import { detectPlatform, NOTES_MAX, type Campaign } from "@/lib/models";

type Submit<T> = (value: T) => Promise<string | null>;

function Form({
  title,
  onCancel,
  onSubmit,
  children,
  error,
  busy,
}: {
  title: string;
  onCancel: () => void;
  onSubmit: () => void;
  children: ReactNode;
  error: string | null;
  busy: boolean;
}) {
  const submit = (e: FormEvent) => {
    e.preventDefault();
    if (!busy) onSubmit();
  };
  const onKeyDown = (e: KeyboardEvent) => {
    if (e.key === "Escape") {
      e.preventDefault();
      e.stopPropagation();
      onCancel();
    }
  };
  return (
    <Modal onClose={onCancel}>
      <form onSubmit={submit} onKeyDown={onKeyDown}>
        <DialogHeader title={title} onClose={onCancel} />
        {children}
        {error && (
          <div className="form-error">
            <Pill tone="error" icon="●">
              Error
            </Pill>{" "}
            {error}
          </div>
        )}
        <div className="dialog-hints">
          <button type="submit" className="hint" disabled={busy}>
            <span className="hint-key">enter</span> {busy ? "saving…" : "save"}
          </button>
          <button type="button" className="hint" onClick={onCancel}>
            <span className="hint-key">esc</span> cancel
          </button>
          <span className="muted">
            <Keycap>tab</Keycap> next field
          </span>
        </div>
      </form>
    </Modal>
  );
}

function useSubmit<T>(submit: Submit<T>, done: (value: T | null) => void) {
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const run = async (value: T) => {
    setBusy(true);
    const message = await submit(value);
    setBusy(false);
    if (message) setError(message);
    else done(value);
  };
  return { error, setError, busy, run };
}

export interface CampaignInput {
  name: string;
  description: string | null;
  notes: string | null;
  analytics_enabled: boolean;
}

export function CampaignForm({
  campaign,
  submit,
  onDone,
}: {
  campaign?: Campaign;
  submit: Submit<CampaignInput>;
  onDone: (value: CampaignInput | null) => void;
}) {
  const [name, setName] = useState(campaign?.name ?? "");
  const [description, setDescription] = useState(campaign?.description ?? "");
  const [notes, setNotes] = useState(campaign?.notes ?? "");
  const [analytics, setAnalytics] = useState(campaign?.analyticsEnabled ?? true);
  const { error, setError, busy, run } = useSubmit(submit, onDone);

  const onSubmit = () => {
    if (!name.trim()) return setError("Name is required.");
    if (notes.length > NOTES_MAX) return setError(`Notes are limited to ${NOTES_MAX} characters.`);
    run({
      name: name.trim(),
      description: description.trim() || null,
      notes: notes.trim() || null,
      analytics_enabled: analytics,
    });
  };

  return (
    <Form
      title={campaign ? "Edit campaign" : "New campaign"}
      onCancel={() => onDone(null)}
      onSubmit={onSubmit}
      error={error}
      busy={busy}
    >
      <label className="field-label" htmlFor="campaign-name">
        Name
      </label>
      <input
        id="campaign-name"
        className="field"
        autoFocus
        placeholder="Summer launch"
        value={name}
        onChange={(e) => setName(e.target.value)}
      />
      <label className="field-label" htmlFor="campaign-description">
        Description
      </label>
      <input
        id="campaign-description"
        className="field"
        placeholder="Optional"
        value={description}
        onChange={(e) => setDescription(e.target.value)}
      />
      <label className="field-label" htmlFor="campaign-notes">
        Notes{" "}
        <span className={notes.length > NOTES_MAX ? "notes-count over" : "notes-count"}>
          {notes.length}/{NOTES_MAX}
        </span>
      </label>
      <textarea
        id="campaign-notes"
        className="field field-notes"
        placeholder="Optional · ctrl+enter to save"
        rows={4}
        value={notes}
        aria-invalid={notes.length > NOTES_MAX || undefined}
        onChange={(e) => setNotes(e.target.value)}
        onKeyDown={(e) => {
          if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) {
            e.preventDefault();
            e.currentTarget.form?.requestSubmit();
          }
        }}
      />
      <label className="field-label" htmlFor="campaign-analytics">
        Analytics polling
      </label>
      <button
        id="campaign-analytics"
        type="button"
        role="switch"
        aria-checked={analytics}
        className="field field-toggle"
        onClick={() => setAnalytics((v) => !v)}
      >
        <AnalyticsPill enabled={analytics} />
        <span className="muted">{analytics ? "snapshots are collected" : "no new snapshots"} · space to toggle</span>
      </button>
    </Form>
  );
}

export interface PostInput {
  campaignId: string;
  url: string;
}

export function PostForm({
  campaigns,
  campaignId,
  submit,
  onDone,
}: {
  campaigns: Campaign[];
  campaignId?: string | null;
  submit: Submit<PostInput>;
  onDone: (value: PostInput | null) => void;
}) {
  const [campaign, setCampaign] = useState(campaignId ?? campaigns[0]?.id ?? "");
  const [url, setUrl] = useState("");
  const { error, setError, busy, run } = useSubmit(submit, onDone);
  const platform = url.trim() ? detectPlatform(url) : null;

  const onSubmit = () => {
    if (!url.trim()) return setError("Paste a post URL.");
    if (!platform) return setError("That link isn't from a supported platform.");
    run({ campaignId: campaign, url: url.trim() });
  };

  return (
    <Form title="Add post" onCancel={() => onDone(null)} onSubmit={onSubmit} error={error} busy={busy}>
      <label className="field-label" htmlFor="post-campaign">
        Campaign
      </label>
      <select
        id="post-campaign"
        className="field"
        value={campaign}
        onChange={(e) => setCampaign(e.target.value)}
        autoFocus={!campaignId}
      >
        {campaigns.map((c) => (
          <option key={c.id} value={c.id}>
            {c.name}
          </option>
        ))}
      </select>
      <label className="field-label" htmlFor="post-url">
        Post URL
      </label>
      <input
        id="post-url"
        className="field"
        autoFocus={!!campaignId}
        placeholder="https://www.tiktok.com/@handle/video/…"
        value={url}
        onChange={(e) => setUrl(e.target.value)}
      />
      <div className="detected">
        {platform ? (
          <>
            <span className="muted">Detected </span>
            <PlatformPill platform={platform} />
          </>
        ) : url.trim() ? (
          <>
            <span className="muted">Detected </span>
            <Pill tone="warning">Unsupported</Pill>
          </>
        ) : (
          <span className="muted">Paste a link from TikTok, Instagram, YouTube, Facebook, X or Threads</span>
        )}
      </div>
    </Form>
  );
}

export function ConfirmDialog({
  title,
  message,
  confirm = "Delete",
  onDone,
}: {
  title: string;
  message: string;
  confirm?: string;
  onDone: (ok: boolean | null) => void;
}) {
  const onKeyDown = (e: KeyboardEvent) => {
    if (e.key === "Escape" || e.key === "n") onDone(null);
    else if (e.key === "Enter" || e.key === "y") onDone(true);
    else return;
    e.preventDefault();
    e.stopPropagation();
  };
  return (
    <Modal onClose={() => onDone(null)} width={480}>
      <div onKeyDown={onKeyDown}>
        <DialogHeader title={title} onClose={() => onDone(null)} />
        <p className="dialog-message">{message}</p>
        <div className="dialog-hints">
          <button type="button" className="hint hint-danger" autoFocus onClick={() => onDone(true)}>
            <span className="hint-key">enter</span> {confirm.toLowerCase()}
          </button>
          <button type="button" className="hint" onClick={() => onDone(null)}>
            <span className="hint-key">esc</span> cancel
          </button>
        </div>
      </div>
    </Modal>
  );
}

const INTERVAL_PRESETS = ["15m", "30m", "1h", "6h", "12h", "1d"];

/** Edit the poller interval as a span (`90s`, `15m`, `1h30m`); resolves with seconds. */
export function IntervalForm({
  seconds,
  submit,
  onDone,
}: {
  seconds: number;
  submit: Submit<number>;
  onDone: (value: number | null) => void;
}) {
  const [text, setText] = useState(span(seconds));
  const { error, setError, busy, run } = useSubmit(submit, onDone);
  const parsed = parseSpan(text);

  const onSubmit = () => {
    if (parsed === null) return setError("Use a number of seconds or a span like 90s, 15m, 1h30m or 1d.");
    if (parsed <= 0) return setError("The interval must be longer than 0 seconds.");
    run(parsed);
  };

  return (
    <Form title="Poller interval" onCancel={() => onDone(null)} onSubmit={onSubmit} error={error} busy={busy}>
      <label className="field-label" htmlFor="poller-interval">
        Collect analytics every
      </label>
      <input
        id="poller-interval"
        className="field"
        autoFocus
        placeholder="1h"
        value={text}
        aria-invalid={(!!text.trim() && parsed === null) || undefined}
        onChange={(e) => setText(e.target.value)}
        onFocus={(e) => e.currentTarget.select()}
      />
      <div className="field-note">
        {parsed !== null && parsed > 0 ? (
          <span className="muted">
            = {span(parsed)} ({parsed.toLocaleString()}s) · takes effect right away
          </span>
        ) : (
          <span className="muted">seconds, or s m h d: 90s, 15m, 1h30m, 1d</span>
        )}
      </div>
      <div className="field-note">
        {INTERVAL_PRESETS.map((p) => (
          <button key={p} type="button" className="hint" onClick={() => setText(p)}>
            {p}
          </button>
        ))}
      </div>
    </Form>
  );
}
