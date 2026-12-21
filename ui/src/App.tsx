// SPDX-License-Identifier: Apache-2.0
/** The UI's routes (0.10.1): the run list, a run, a comparison, and the Record, all in one frame
 * and one look; anything else is a page that says nothing is there and leads to the runs. */
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";

import { ErrorBoundary } from "./components/ErrorBoundary";
import { SimProvider } from "./context/SimContext";
import { NotFound } from "./layout/NotFound";
import { AppointmentRecord, LocationRecord, OrganizationRecord, PractitionerRecord } from "./record/DetailPages";
import { PatientChart } from "./record/PatientChart";
import { RecordHome } from "./record/RecordHome";
import { ComparePage } from "./viewer/ComparePage";
import { ViewerHome } from "./viewer/ViewerHome";
import { ViewerPage } from "./viewer/ViewerPage";

export function AppRoutes() {
  return (
    <Routes>
      <Route index element={<Navigate to="/viewer" replace />} />
      <Route path="viewer" element={<ViewerHome />} />
      <Route path="viewer/:run" element={<ViewerPage />} />
      <Route path="compare/:a/:b" element={<ComparePage />} />
      <Route path="ehr" element={<RecordHome />} />
      <Route path="ehr/patient/:id" element={<PatientChart />} />
      <Route path="ehr/appointment/:id" element={<AppointmentRecord />} />
      <Route path="ehr/practitioner/:id" element={<PractitionerRecord />} />
      <Route path="ehr/location/:id" element={<LocationRecord />} />
      <Route path="ehr/organization/:id" element={<OrganizationRecord />} />
      <Route path="*" element={<NotFound />} />
    </Routes>
  );
}

export function App() {
  return (
    <ErrorBoundary>
      <BrowserRouter>
        <SimProvider>
          <AppRoutes />
        </SimProvider>
      </BrowserRouter>
    </ErrorBoundary>
  );
}
