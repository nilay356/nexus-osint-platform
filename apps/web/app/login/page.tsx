import { Card } from "@nexus/ui";
import { LoginForm } from "@/components/forms";

export const metadata = { title: "Sign in" };

export default function LoginPage() {
  return (
    <div className="mx-auto max-w-md space-y-4">
      <h1 className="text-lg font-semibold">Sign in</h1>
      <p className="text-sm text-muted">
        Sign in with your analyst account. On success your API token is stored
        locally and you are redirected to the dashboard.
      </p>
      <Card title="Analyst login">
        <LoginForm />
      </Card>
    </div>
  );
}
