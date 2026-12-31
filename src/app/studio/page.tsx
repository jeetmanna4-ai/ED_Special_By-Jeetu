import React, { Suspense } from "react";
import { StudioClient } from "./StudioClient";
import { StudioLoader } from "@/components/StudioLoader";

export default function StudioPage() {
  return (
    <Suspense
      fallback={
        <StudioLoader
          fullScreen
          label="Loading Jeetu Drafting Studio 3D Workspace..."
        />
      }
    >
      <StudioClient />
    </Suspense>
  );
}
