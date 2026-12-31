import Link from "next/link";

export default function NotFound() {
  return (
    <div className="page">
      <p className="empty">
        Nothing here.{" "}
        <Link href="/campaigns" className="link-key">
          Back to campaigns
        </Link>
      </p>
    </div>
  );
}
