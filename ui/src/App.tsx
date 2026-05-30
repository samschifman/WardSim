// SPDX-License-Identifier: Apache-2.0
import { MantineProvider } from "@mantine/core";
import "@mantine/core/styles.css";
import { Notifications } from "@mantine/notifications";
import "@mantine/notifications/styles.css";
import { BrowserRouter, Route, Routes } from "react-router-dom";

import { SimProvider } from "./context/SimContext";
import { AppShell } from "./layout/AppShell";
import { DashboardPage } from "./pages/DashboardPage";
import { EhrPage } from "./pages/EhrPage";
import { dashboardTheme, ehrTheme } from "./theme";

function DashboardRoutes() {
  return (
    <MantineProvider theme={dashboardTheme}>
      <DashboardPage />
    </MantineProvider>
  );
}

function EhrRoutes() {
  return (
    <MantineProvider theme={ehrTheme}>
      <EhrPage />
    </MantineProvider>
  );
}

export function App() {
  return (
    <MantineProvider theme={dashboardTheme}>
      <Notifications position="top-right" />
      <BrowserRouter>
        <SimProvider>
          <Routes>
            <Route element={<AppShell />}>
              <Route index element={<DashboardRoutes />} />
              <Route path="ehr" element={<EhrRoutes />} />
            </Route>
          </Routes>
        </SimProvider>
      </BrowserRouter>
    </MantineProvider>
  );
}
