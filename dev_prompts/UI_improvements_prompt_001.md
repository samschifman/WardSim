# UI Improvements

Goal: Improve the functionality and usability of the user interface.

There is a need to increase both the functionality available in the UI and the usability of existing functionality. Below are some points that need focuse. However, you should also do a general review of the UI and make additional changes if warrented. 

## Clinical Data Viewer

- The UI should not say "FHIR", it should say "Electronic Health Record" or "EHR".
- Use MedPlum to help build a robust UI
- **Patient Chart:**
  - A user should be able to click on a patient and see detailed page about the patient, their chart. 
  - This page should be similar to the pages seen in other EHRs (please research). 
  - At a minimum, it should show:
    - Allergies
    - Problems / Conditions
    - Medications
    - Vitals (Observations)
    - Lab Results (Observations)
    - Procedures and Appointments
    - Devices
    - ...
  - Each item should be clickable to see more details. 
- **Appointment Viewer:**
  - Appointments should remain as a top-level tab in the viewer
  - Clicking on an appointment should bring up details
  - These details should include, but not limited to:
    - the patient
    - the care team: clinicians, staff, product reps, ... involved
    - any devices
    - the facility it is scheduled for: location and room
    - ...
  - Everything should be clickable to get to detail pages
    - The details for patient are the same as in the Patient Viewer
    - The details for the care team are the same as in the Scheduling Viewer
- **Device Viewer:** REMOVE
  - There is no need for devices to be a top level item, they should be available through the patient or appointment details pages. 
- **Scheduling Viewer:** NEW
  - There needs to be a new view to show scheduling.
  - Do significant research and thinking about what is needed and the best way to do this view. 
  - It needs to provide:
    - View of care team members (clinicians, staff, product reps, ...)
    - When members of the care team are on duty – the shift schedule
    - What facilities are available in the hospital (locations and rooms), such as what ORs
    - When are those facilities in use
    - When are those facilities scheduled for use
  - In general, this needs to be a command center for understanding utilization of resources in the hospital
  - This may require backend changes to support 
    - storing new data
    - changes to scenarios to supply this data
    - changes to running scenarios to ensure this data is updated, for example when an operation starts the OR goes from scheduled to in use
  - This is a high-effort, IMPORTANT task

## Simulation Dashboard

- Simulations need a more human-readable name, i.e. no "_"
- When a simulation is loaded to run, it's name should be shown promonitately as part of the title of the dashboard
- The event log should be sortable: the user should be able to sort ascending or descending by time
- The event log should provide better, human-readable descriptions
- BUG: Flag Raised events show as "Flag raised: [object Object]", probably there is a JavaScript object being printed incorrectly.

## Error handling

There needs to be a general review of error handling. If a scenario fails because of bad data or any other reason, the UI should show this. There have been several examples of scenarios failing to load FHIR data, either when first loading or as an event was processed, but the UI gave no indication. Fixing this will likely mean back end changes to propagate errors back to the UI. It may be advisable to use a messaging to avoid tight coupling between components. However, the system should never fail silently, it should let the user know. 

## Instructions

0. Create a new branch for the UX/UI review
1. Review the suggestions above
2. Do your own User Experience UX and usability review
3. Generate a usability report and store it in a file
4. Do a review of the report, ensure it covers all items above and anything that comes from your UX review
5. Build a development plan to implement the items in the report and store it in a file
6. review that plan with me

Feel free to ask questions to clarify anything. Remember to add, commit, and push to git as you go.  