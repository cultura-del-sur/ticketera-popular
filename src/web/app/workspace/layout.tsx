import type { ReactNode } from "react";
import "./workspace.css";
import "./workspace-operations.css";
import "./management.css";

export default function WorkspaceLayout({ children }: { children: ReactNode }) {
  return <div className="workspace-surface">{children}</div>;
}
