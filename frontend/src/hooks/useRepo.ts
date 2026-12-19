import { useQuery } from "@tanstack/react-query";
import { api } from "../api/client";
export function useRepo(id: string) {
  return useQuery({
    queryKey: ["repo", id],
    queryFn: () => api.repo(id),
    refetchInterval: (q) =>
      ["queued", "running"].includes(q.state.data?.status ?? "") ? 1500 : false,
  });
}
