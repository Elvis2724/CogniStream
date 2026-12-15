import { useState, type FormEvent } from "react";
import { Activity, ShieldCheck } from "lucide-react";
import { Button, Card, Text, TextInput, Title } from "@tremor/react";

interface LoginPageProps {
  onLogin: (email: string) => void;
}

export function LoginPage({ onLogin }: LoginPageProps) {
  const [email, setEmail] = useState("lead@cognistream.dev");
  const [password, setPassword] = useState("demo-password");

  const handleSubmit = (event: FormEvent) => {
    event.preventDefault();
    onLogin(email.trim() || "lead@cognistream.dev");
  };

  return (
    <div className="flex min-h-screen items-center justify-center bg-slate-50 px-4 dark:bg-slate-950">
      <Card className="w-full max-w-md space-y-6 p-6">
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-indigo-600 text-white">
            <Activity className="h-5 w-5" />
          </div>
          <div>
            <Title>Sign in to CogniStream</Title>
            <Text>Developer Flow-State &amp; Cognitive Load Analytics</Text>
          </div>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="mb-1.5 block text-xs font-medium text-slate-600 dark:text-slate-300">
              Work Email
            </label>
            <TextInput
              type="email"
              value={email}
              onValueChange={setEmail}
              placeholder="you@company.dev"
              required
            />
          </div>

          <div>
            <label className="mb-1.5 block text-xs font-medium text-slate-600 dark:text-slate-300">
              Password
            </label>
            <TextInput
              type="password"
              value={password}
              onValueChange={setPassword}
              required
            />
          </div>

          <Button type="submit" className="w-full" color="indigo">
            Enter Analytics Workspace
          </Button>
        </form>

        <div className="flex items-start gap-2.5 rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs text-slate-600 dark:border-slate-800 dark:bg-slate-900 dark:text-slate-400">
          <ShieldCheck className="mt-0.5 h-4 w-4 shrink-0 text-emerald-500" />
          <span>
            Privacy Notice: CogniStream collects authorized activity metadata only, separates mock
            data from live telemetry, and never evaluates developers as surveillance scores.
          </span>
        </div>
      </Card>
    </div>
  );
}
