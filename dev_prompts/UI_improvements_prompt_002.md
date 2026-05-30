# UI Improvements #2: Patient Details Page

In an EHR there are certain expectations. Certain data types are critical to display. If there is no information available then a nothing known message should be shown, the data type shouldn't be hidden completely. For example, allergies should show up for every patient, if there are no allergies recorded for the patient then a "no known allergies" message should appear. 

This is important enough that these types should all appear, in summary form, on the summary tab, with details in other tabs. For example, a list of just the allergy substances on the summary with severity and what they cause on the details tab. 

The critical data types are:
- Allergies
- Problems / Conditions
- Medications
- Immunizations
- Vitals (Observations)
- Lab Results (Observations)
- Past Procedures 
- Upcoming Procedures and Appointments

These are generally the required elements on the FHIR International Patient Summary (IPS) see https://build.fhir.org/ig/HL7/fhir-ips/en/. That is one place to look. Another good example is the CDA style sheet at https://github.com/HL7/cda-core-xsl. However, you should do a web search for EHRs and screenshots of EHRs for more examples.

## Instructions

- Do some research on showing patient data in EHRs. 
- Ensure that the patient details page covers everything it should. 
- Consider the layout of the page, remember that it should be inspired by the Epic EHR. 
- Make a plan to include missing data types. 
  - This may include adding data to patients in the scenario (it is ok for some data types to be blank with a message for some patients, but most patients should have something in most data types)
  - The plan needs to include adding them to the UI
- Review the layout and plan again.
- Implement the new layout that adds additional data types.

Take your time and check your work. Remember to do good git handling. 