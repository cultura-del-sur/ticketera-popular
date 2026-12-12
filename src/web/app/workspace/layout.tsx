import type { ReactNode } from "react";
import "filepond/dist/filepond.min.css";
import "filepond-plugin-image-preview/dist/filepond-plugin-image-preview.css";
import "filepond-plugin-image-edit/dist/filepond-plugin-image-edit.css";
import "./workspace.css";
import "./workspace-operations.css";
import "./management.css";

export default function WorkspaceLayout({ children }: { children: ReactNode }) {
  return <div className="workspace-surface">{children}</div>;
}
