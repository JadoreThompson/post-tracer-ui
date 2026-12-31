import { redirect } from "next/navigation";

// The app opens on Campaigns.
export default function Home() {
  redirect("/campaigns");
}
