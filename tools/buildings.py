from lucero import building; from lucero.geo import *
from aec_data import mep, mep_sizing, constraints
NAMES=dict(A="welcome-center",B="hospital",C="intake-quarantine",D="casa",E="puppy-house",F="forever-cottage",G="training-hall-refuge",H="staff-house",I="service-barn",S="satellite-shelter")
for key in "ABCDEFGHIS":
    building.MISSED.clear(); m,site=new_project("t"); b=api("root.create_entity",m,ifc_class="IfcBuilding",name="B"); api("aggregate.assign_object",m,products=[b],relating_object=site)
    st=api("root.create_entity",m,ifc_class="IfcBuildingStorey",name="L"); st.Elevation=0.; api("aggregate.assign_object",m,products=[st],relating_object=b); k=building.build(m,key,"X",st,1); settle(m,f"docs/ifc/buildings/{NAMES[key]}.ifc",NAMES[key])
    c=mep.connectivity(m); cc=constraints.check(m); print(key,building.MISSED,c["ports_open"],mep_sizing.sizing_check(m)["failed"],mep_sizing.pressure_loss(m)["failed"],mep.sprinkler_coverage(m,"ordinary")["shortfall"],cc.get("counts"))
