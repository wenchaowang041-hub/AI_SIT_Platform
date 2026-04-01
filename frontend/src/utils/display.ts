export function formatDateTime(value?: string | null): string {
  if (!value) {
    return "-";
  }

  const date = new Date(value);
  if (Number.isNaN(date.getTime())) {
    return value;
  }

  return date.toLocaleString("zh-CN", {
    hour12: false
  });
}

export function statusTagType(status?: string): "" | "info" | "success" | "warning" | "danger" {
  switch (status) {
    case "done":
    case "pass":
      return "success";
    case "running":
    case "collecting":
    case "analyzing":
      return "warning";
    case "failed":
    case "fail":
      return "danger";
    case "warning":
      return "warning";
    default:
      return "info";
  }
}

export function summarizeObject(value: unknown): string {
  if (value === null || value === undefined) {
    return "-";
  }
  if (typeof value === "string") {
    return value;
  }
  if (typeof value === "number" || typeof value === "boolean") {
    return String(value);
  }
  try {
    return JSON.stringify(value, null, 2);
  } catch {
    return String(value);
  }
}

export function asStringList(value: unknown): string[] {
  if (Array.isArray(value)) {
    return value.map((item) => String(item));
  }
  return [];
}
