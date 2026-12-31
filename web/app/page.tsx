import { redirect } from "next/navigation";

// The app opens on Campaigns, like the TUI.
export default function Home() {
  redirect("/campaigns");
}
