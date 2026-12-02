import { useEffect, useState } from "react";
import { api } from "./api";
import type { CaseRow } from "./api";
export function useCases(id: string) {
  const [loaded, setLoaded] = useState<{
    id: string;
    rows: CaseRow[];
    error: string;
  }>({ id: "", rows: [], error: "" });
  useEffect(() => {
    let current = true;
    api<CaseRow[]>(`/cases/${encodeURIComponent(id)}`)
      .then((data) => {
        if (current) {
          setLoaded({ id, rows: data, error: "" });
        }
      })
      .catch((e) => {
        if (current) {
          setLoaded({ id, rows: [], error: e.message });
        }
      });
    return () => {
      current = false;
    };
  }, [id]);
  return {
    rows: loaded.id === id ? loaded.rows : [],
    error: loaded.id === id ? loaded.error : "",
    loading: loaded.id !== id,
  };
}
