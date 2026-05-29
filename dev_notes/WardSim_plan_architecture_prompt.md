# WardSim: Hospital Simulator - Plan Architecture

**Goal**: Architect a hospital simulator for us in proving out multi-agent systems. 

## Project Background

I am working on creating a demo that shows how multi-agent systems can address problems in healthcare. The first demo will be around Operating Room (OR) management. This project is to create a simulation layer that plays the role of the hospital and participants which the agents can interact with. 

**IMPORTANT**: This project is not concerned with the agents or any AI. It should provide an API layer to allow those agents to interact with the system, but it does not contain the agents. 

### Scenario

The initial scenario will be that there is a patient who is scheduled for a total knee replacement. Several normal events happen leading up to the operation. The night before the operation, the rep from the prosthetics company is delayed due to weather. This means that the operation can not go forward as planned. The agents work to resolve the issue. They may do things like look for other reps who might be available, reschedule, try to get another operation into the room, and so on...

**Note**: This is only the first scenario, the simulation should be architected to support other scenarios in the future. 

#### Requirements for Scenario

- The system will need to expose patient records
- Expose OR schedule
- Expose normal event flow and updates
  - including things like the notification that the rep is delayed
- Expose staffing availability
- Expose procedure requirements
- Expose other things not yet thought of...

### Project 

The project is currently being called: WardSim

Right now the project will be stand-a-lone, but in the future it will likely be submitted to the Agent Starter Kit for Red Hat. It should maintain a structure and standards that support that. 

**IMPORTANT**: The project must be open source and the license should match that from the Red Hat's Agent Starter Kit or be more permisive. Include all necessary license files and information. 

## Technology

**IMPORTANT**: This project must be open source. Only technologies, components, and libraries that are fully open source should be used. 

### Electronic Health Record (EHR)

The simulation will need to contain a simple EHR. This should store all patient data and any other data that it can. It should use HL7 Fast Healthcare Interoperability Resources (FHIR) to store and transmit data. It should contain an open source FHIR server, such as HAPI FHIR. 

Other data may include things like schedules and staffing, if there are FHIR resources to support them. 

Every effort should be made to store data in the FHIR EHR. There may be some data that needs to be stored outside the FHIR server, such as the events that will transpire in the simulation, but this should be limited as much as is possible. 

### Simulation

You should investigate the project SimPy (simpy.readthedocs.io) to see if it is suitable for use in this simulator. It would hold the place of an event bus that plays out the simulation. If it is not suitable, explain why and propose alternatives. 

### API Layer

An API layer should exist to allow interation with the simulation by outside systems. This should include the ability for those systems to read information, listen for updates, and execute changes. 

### User Interface (UI)

A base level UI should be available that allows the user to see the scenario play out. It should also allow the user to look at the data in the EHR. This does not need to be a fully functional EHR interface, but should look nice and be easy to use. You can explore other libraries for viewing FHIR, but make sure they are open source and well supported. 

The user interface should allow the user to start, stop, and reset the simulation. Also, chose the scenario to simulate and perhaps set parameters for the simulation. 

### Simulation Reset

It needs to be easy to reset the simulation. This can include the destroying and redeploying of pods, but needs to be easily done from the UI. 

### Deployment

This should be deployable on one machine, running Podman (preferred) or Docker. It should also be targeted to run on OpenShift, so use Kuberneties concepts, like helm charts. Components should run in separate pods. State should be persisted, so that it is retained in the event of failures. However, it should be easy to reset the state, as stated above. 

## Instructions

- Research the simulation scenario and other possible scenarios that may need to be supported in the future. 
- Draft a high level architecture.
- Research the technologies, components, and libraries needed for this architecture.
- Review and refine the architecture. 
- Review and refine technologies choices. 
- Propose an architecture.
- Propose a development plan. 
- Review with user. 
- Write finalize architecture and development plan to separate `.md` files to support further implementation. 