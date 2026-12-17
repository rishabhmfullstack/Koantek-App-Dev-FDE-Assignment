export async function api<T>(path: string, init: RequestInit = {}): Promise<T> {
  const response = await fetch("/api/v1" + path, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(localStorage.getItem("dev-user")
        ? { "X-Dev-User": localStorage.getItem("dev-user")! }
        : {}),
      ...init.headers,
    },
  });
  const data = await response.json();
  if (!response.ok)
    throw new Error(
      data.error?.details
        ?.map(
          (d: { field: string; message: string }) => `${d.field}: ${d.message}`,
        )
        .join("; ") ||
        data.error?.message ||
        "Request failed",
    );
  return data as T;
}
export function body(method: string, data: unknown): RequestInit {
  return { method, body: JSON.stringify(data) };
}
