import { SettingsForm } from "@/components/forms";

export const metadata = { title: "Settings" };

export default function SettingsPage() {
  return (
    <div className="space-y-4">
      <h1 className="text-lg font-semibold">Settings</h1>
      <p className="text-sm text-muted">
        Workspace preferences. Demo form — not persisted.
      </p>
      <SettingsForm />
    </div>
  );
}
