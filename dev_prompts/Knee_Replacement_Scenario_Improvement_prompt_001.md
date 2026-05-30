# Improve Knee Replacement Scenario

Goal: Expand the knee replacement scenario so that it feel like it is happening in a real hospital with lots of things happening. 

## Problem
The current Knee Replacement Scenario only includes one patient, one OR, one Care Team, and one operation. In reality, a real hospital would have many operations going on every day. For the simulation to feel real it needs ot be expanded. For example, the hospital should have 3-5 ORs and all of them should be in the seed data. If the hospital has an ER then it is probably a trauma center and one OR needs to be available at all times for emergencies. 

## Model the hospital
You need to start by doing significant research into hospitals and ORs. Understand how they are utilized, what kinds of operations are done, how cases are scheduled, how priorities are managed, what staff is needed for what, what equipment is needed for what, and so on... Some of this research has already been done and is available in `docs/DOMAIN.md`. Validate that research. Ensure that this research is thorough. Update `docs/DOMAIN.md` if new information is found.  

Consider the model of the hospital. Build out a description of the hospital as a whole. Consider the kinds of departments it might have and how they interset with the OR. Assume this is not a large hospital, max 5 ORs, but that it is a trauma center. Focus this model on the OR, it is not important to capture every aspect of the hospital at this point. Write out a description of the hospital to the scenario's folder.

**NOTE:** in general, the scenario folder should contain a .md file that describes the organizations, locations, and practitioners involved in the scenario. This should provide enough detail so that someone can understand the hospital, or other organizations, involved. This can be in the README.md if it is short, but might need to be pulled into another file if it gets complex. Make updates to in documentation on scenarios to remember this and keep this information up-to-date.

## Build Out Available Staff and Shift Schedule

Based on the research, do more if needed, build out a realistic set of clinicians, staff, and other people to work in the hospital. Again, this should be focused around the OR, you don't have to populate the entire hospital. Give them an initial shift schedule. Remember, so resources, like reps for products, may not be part of the hospital staff, but may need to be pulled in on a case-by-case basis.  

## Build Out OR Schedule

Based on the research, do more if needed, build out a realistic schedule for OR usage in the hospital. Remember to leave time for cleaning and preparing the ORs. Also, remember that different operations take different lengths of time. 

This schedule needs to include the time from now until two weeks after the knee replacement that the scenario focuses on. Each operation will require a patient, and so on... It will also require staff associated with it, either assign on-duty staff or adjust the shift schedule to make sure the right people are on for each operation. Build out the list of events needs to see that each operation plays out in the simulation. For now, assume all other operations, besides the knee replacement, go forward without a problem. 

This schedule should be realistic, but not be optimally efficient. 

**NOTE:** In the future we will want to add randomness to the simulation. For example, everytime the scenario is loaded the schedule should be different. Another example is, some operations may take longer than expected or some may not happen at all. Make sure to keep this in mind as you architect how a scenario is populated.

## Expand Scenario

Change the seed data and list of events (and anything else required) for the knee replacement scenario to take into account all that you have done above. It should be that when the scenario is loaded and plays out that it appears the hospital is functioning and doing multiple operations. Remember the goal is to have the scenario feel real.

## Instructions

1. Do the research
2. Plan out the work
3. Build out the hospital, staff, and schedules
4. Update the scenario

The primary objective is just to expand the one knee replacement scenario, but you can change code in the WardSim if you need to in order to support new functionality, if needed. 

Be sure to recheck your work. Remember to do good git handling. 