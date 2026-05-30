// SPDX-License-Identifier: Apache-2.0
import { MantineProvider } from "@mantine/core";
import "@mantine/core/styles.css";
import { BrowserRouter, Route, Routes } from "react-router-dom";

import { AppShell } from "./layout/AppShell";
import { DashboardPage } from "./pages/DashboardPage";
import { FhirPage } from "./pages/FhirPage";

export function App() {
  return (
    <MantineProvider>
      <BrowserRouter>
        <Routes>
          <Route element={<AppShell />}>
            <Route index element={<DashboardPage />} />
            <Route path="fhir" element={<FhirPage />} />
          </Route>
        </Routes>
      </BrowserRouter>
    </MantineProvider>
  );
}
