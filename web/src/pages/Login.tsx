import { useMutation } from "@tanstack/react-query";
import { useState } from "react";
import { api, session } from "../api/client";
import type { components } from "../api/schema";
import { Btn, ErrorNote, Field, inputClass } from "../components/ui";

type LoginResponse = components["schemas"]["LoginResponse"];

export function Login({ onSignedIn }: { onSignedIn: () => void }) {
  // `?as=<email>` pre-fills the email so the multi-screen launcher can open one window per person.
  const [email, setEmail] = useState(() => new URLSearchParams(window.location.search).get("as") ?? "");
  const [password, setPassword] = useState("");
  const login = useMutation({
    mutationFn: () => api<LoginResponse>("/v1/auth/login", { body: { email, password } }),
    onSuccess: (r) => {
      session.set(r.access_token);
      onSignedIn();
    },
  });
  return (
    <main className="mx-auto mt-24 max-w-sm px-4">
      <div className="mb-4 flex h-10 w-10 items-center justify-center rounded-xl bg-brand-600 text-lg font-bold text-white">S</div>
      <h1 className="mb-1 text-2xl font-semibold tracking-tight">Setu</h1>
      <p className="mb-6 text-sm text-slate-600">
        Bring your teams and digital specialists together in one shared workspace. Sign in to see the work, decisions and updates relevant to your team.
      </p>
      <form
        className="space-y-3 rounded-xl border border-slate-200 bg-white p-5 shadow-card"
        onSubmit={(e) => {
          e.preventDefault();
          login.mutate();
        }}
      >
        <Field label="Email">
          <input
            className={inputClass}
            type="email"
            autoComplete="username"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            required
          />
        </Field>
        <Field label="Password">
          <input
            className={inputClass}
            type="password"
            autoComplete="current-password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            required
          />
        </Field>
        <ErrorNote error={login.error} />
        <Btn tone="primary" type="submit" className="w-full" disabled={login.isPending}>
          {login.isPending ? "Signing you in…" : "Sign in"}
        </Btn>
      </form>
    </main>
  );
}
