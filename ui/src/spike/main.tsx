// SPDX-License-Identifier: Apache-2.0
import { MantineProvider } from "@mantine/core";
import "@mantine/core/styles.css";
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { MedplumSpike } from "./MedplumSpike";

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <MantineProvider>
      <MedplumSpike />
    </MantineProvider>
  </StrictMode>,
);
