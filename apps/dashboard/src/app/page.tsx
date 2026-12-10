import { HealthStatusPanel } from "@/components/health-status-panel";

export default function HomePage() {
  return (
    <main className="mx-auto flex w-full max-w-5xl flex-1 flex-col px-6 py-10">
      <HealthStatusPanel />
    </main>
  );
}
