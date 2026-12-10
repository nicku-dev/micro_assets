import { DatabaseBackupPanel } from "@/components/database-backup-panel";
import { HealthStatusPanel } from "@/components/health-status-panel";

export default function SettingsPage() {
  return (
    <div className="space-y-6">
      <HealthStatusPanel />
      <DatabaseBackupPanel />
    </div>
  );
}
