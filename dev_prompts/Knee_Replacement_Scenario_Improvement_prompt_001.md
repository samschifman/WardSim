**NOTE:** This file is in progress. Claude should IGNORE until this line is removed. 

# Improve Knee Replacement Scenario

Goal: Expand the knee replacement scenario so that it feel like it is happening in a real hospital with lots of things happening. 

# Problem
The current Knee Replacement Scenario only includes one patient, one OR, one Care Team, and one operation. In reality, a real hospital would have many operations going on every day. For the simulation to feel real it needs ot be expanded. For example, the hospital should have 3-5 ORs and all of them should be in the seed data. If the hospital has an ER then it is probably a trauma center and one OR needs to be available at all times for emergencies. 

You need to start by doing significant research into hospitals and ORs. Understand how they are utilized, what kinds of operations are done, how cases are scheduled, how priorities are managed, what staff is needed for what, what equipment is needed for what, and so on... Some of this research has already been done and is available in `docs/DOMAIN.md`. Validate that research. Ensure that this research is thorough. Update `docs/DOMAIN.md` if new information is found.  

Consider the model of the hospital. Build out a description of the hospital as a whole. Consider the kinds of departments it might have and how they interset with the OR. Assume this is not a large hospital, max 5 ORs, but that it is a trauma center. Focus this model on the OR, it is not important to capture every aspect of the hospital at this point. Write out a description of the hospital to the scenario's folder.

**NOTE:** in general, the scenario folder should contain a .md file that describes the organizations, locations, and practitioners involved in the scenario. This should provide enough detail so that someone can understand the hospital, or other organizations, involved. This can be in the README.md if it is short, but might need to be pulled into another file if it gets complex.

G