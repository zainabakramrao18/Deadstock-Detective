"use client";

import { createClient, type User } from "@supabase/supabase-js";
import { useEffect, useState } from "react";
import type { Row } from "./inventory";

const url = process.env.NEXT_PUBLIC_SUPABASE_URL;
const key = process.env.NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY ?? process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY;
export const supabase = url && key ? createClient(url, key) : null;

export function useAccount() {
  const [user, setUser] = useState<User | null>(null);
  const [ready, setReady] = useState(!supabase);
  useEffect(() => {
    if (!supabase) return;
    const { data: { subscription } } = supabase.auth.onAuthStateChange((_event, session) => {
      setUser(session?.user ?? null);
      setReady(true);
    });
    return () => subscription.unsubscribe();
  }, []);
  return { user, ready };
}

export const statuses = ["Pending", "Approved", "In Progress", "Completed", "Rejected"];
const transitions: Record<string, string[]> = {
  Pending: ["Pending", "Approved", "Rejected"], Approved: ["Approved", "In Progress", "Rejected"],
  "In Progress": ["In Progress", "Completed", "Rejected"], Completed: ["Completed"], Rejected: ["Rejected"],
};
export const nextStatuses = (status?: string) => status ? transitions[status] : ["Pending"];
type Event = { at: string; from: string | null; status: string; note?: string };
export type Action = { id: string; revision: number; data: Row; history: Event[] };

export function useActions(dataset: string, user: User | null, ready: boolean) {
  const [cache, setCache] = useState<{ scope: string; actions: Action[] }>({ scope: "", actions: [] });
  const [guest, setGuest] = useState<Record<string, Action[]>>({});
  const [scopePending, setScopePending] = useState("");
  const [error, setError] = useState("");
  const [retry, setRetry] = useState(0);
  const scope = (user?.id ?? "guest") + "/" + dataset;
  useEffect(() => {
    if (!ready || !supabase || !user) return;
    let active = true;
    setScopePending(scope);
    setError("");
    supabase.from("workspace_actions").select("id, revision, data, history")
      .eq("user_id", user.id).eq("dataset_key", dataset).then(({ data, error }) => {
        if (!active) return;
        setScopePending("");
        if (error) setError(error.message);
        else setCache({ scope, actions: (data ?? []) as Action[] });
      });
    return () => { active = false; };
  }, [ready, user, dataset, scope, retry]);

  async function write(data: Row, action?: Action) {
    const id = action?.id ?? crypto.randomUUID();
    const status = String(data.status);
    if (!nextStatuses(action ? String(action.data.status) : undefined).includes(status)) throw new Error("Invalid status transition.");
    if (supabase && user) {
      const result = await supabase.rpc("write_workspace_action", {
        dataset, action_id: id, expected_revision: action?.revision ?? 0, attributes: data,
      });
      if (result.error) throw new Error(result.error.message);
      const updated = (Array.isArray(result.data) ? result.data[0] : result.data) as Action | null;
      if (!updated?.id) throw new Error("The action store did not return the saved record.");
      setCache(current => current.scope === scope
        ? { scope, actions: [...current.actions.filter(item => item.id !== id), updated] } : current);
    } else {
      const updated = { id, revision: (action?.revision ?? 0) + 1, data, history: [
        ...(action?.history ?? []),
        { at: new Date().toISOString(), from: action ? String(action.data.status) : null, status, note: String(data.note ?? "") },
      ] };
      setGuest(current => ({ ...current, [scope]: [...(current[scope] ?? []).filter(item => item.id !== id), updated] }));
    }
    return id;
  }
  return {
    actions: user ? (cache.scope === scope ? cache.actions : []) : (guest[scope] ?? []),
    pending: scopePending === scope || Boolean(user && cache.scope !== scope && !error), error,
    reload: () => setRetry(value => value + 1), write,
  };
}
