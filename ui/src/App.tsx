// SPDX-License-Identifier: Apache-2.0
import { MantineProvider } from "@mantine/core";
import "@mantine/core/styles.css";
import "@mantine/dates/styles.css";
import { Notifications } from "@mantine/notifications";
import "@mantine/notifications/styles.css";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";

import { ErrorBoundary } from "./components/ErrorBoundary";
import { SimProvider } from "./context/SimContext";
import { AppShell } from "./layout/AppShell";
import { AppointmentDetailPage } from "./pages/AppointmentDetailPage";
import { EhrPage } from "./pages/EhrPage";
import { LocationDetailPage } from "./pages/LocationDetailPage";
import { OrganizationDetailPage } from "./pages/OrganizationDetailPage";
import { PatientChartPage } from "./pages/PatientChartPage";
import { PractitionerDetailPage } from "./pages/PractitionerDetailPage";
import { dashboardTheme, ehrTheme } from "./theme";
import { ComparePage } from "./viewer/ComparePage";
import { ViewerHome } from "./viewer/ViewerHome";
import { ViewerPage } from "./viewer/ViewerPage";

function EhrRoutes({ children }: { children: React.ReactNode }) {
  return <MantineProvider theme={ehrTheme}>{children}</MantineProvider>;
}

export function App() {
  return (
    <ErrorBoundary>
    <MantineProvider theme={dashboardTheme}>
      <Notifications position="top-right" />
      <BrowserRouter>
        <SimProvider>
          <Routes>
            <Route index element={<Navigate to="/viewer" replace />} />
            <Route path="viewer" element={<ViewerHome />} />
            <Route path="viewer/:run" element={<ViewerPage />} />
            <Route path="compare/:a/:b" element={<ComparePage />} />
            <Route element={<AppShell />}>
              <Route
                path="ehr"
                element={<EhrRoutes><EhrPage /></EhrRoutes>}
              />
              <Route
                path="ehr/patient/:id"
                element={<EhrRoutes><PatientChartPage /></EhrRoutes>}
              />
              <Route
                path="ehr/appointment/:id"
                element={<EhrRoutes><AppointmentDetailPage /></EhrRoutes>}
              />
              <Route
                path="ehr/practitioner/:id"
                element={<EhrRoutes><PractitionerDetailPage /></EhrRoutes>}
              />
              <Route
                path="ehr/location/:id"
                element={<EhrRoutes><LocationDetailPage /></EhrRoutes>}
              />
              <Route
                path="ehr/organization/:id"
                element={<EhrRoutes><OrganizationDetailPage /></EhrRoutes>}
              />
            </Route>
          </Routes>
        </SimProvider>
      </BrowserRouter>
    </MantineProvider>
    </ErrorBoundary>
  );
}
