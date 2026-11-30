#!/usr/bin/env python
# coding: utf-8

from __future__ import print_function
import openturns as ot
import persalys

###parameters to be populated for a given study ####

py_f_code = '../../py_f_code/Case_3D_4_f_2_r_2.py'
uncertain_parameter='hexMeshSize,Inlet_Z_percent,Inlet_Y_percent,Outlet_Z_percent,Outlet_Y_percent,Room_surface,Room_ratio,Room_H,Renewal_Rate,Inlet_Speed,Hl_density,Hl_W_per_Cab,Cabinet_H,Cab_Em_Per,Cab_X_percent,Cab_Y_percent,Tsupply,Tadj,Wall_f_integral,Wall_f_add_on,turbModel_index,ksiCab'
var_interest='i00_DeltaT_sa,i01_Ds,i02_Beta,i03_deltaTref,pi00_Pr,pi01_Re,pi02_Ri,pi03_HeatLoadsNorm,pi04_DeltaTStratifNorm,pi05_HInletNorm,pi06_DsNorm,pi07_DeltaTsupplyAdjNorm,v00_deltaTstrat,v01_3D_cvg,v02_n_run_id'

study_name='Study_3D_4_f_2_r_2'

exp_plan_csv_f='./Study_3D_4_exp2.csv'
save_f='./Case_3D_4_f_2_r_2_exp2.xml'

#GAIA parameter 
cluster='gaia'
nb_nodes=1
nb_procs=16
nb_branches=17
block_size=300
WC_Key='P120F:SALOME'
max_duration='05:00'
work_directory= '/scratch/d54380/PSPP/tmp_idfx/L101d/Case_4_2_r/workingdir'
result_directory= '/scratch/d54380/PSPP/tmp_idfx/L101d/Case_4_2_r/tmp'
### parameter end

Study_3D_1 = persalys.Study(study_name)
persalys.Study.Add(Study_3D_1)

code=''''''
with open(py_f_code,'r') as f:
    for line in f.read().splitlines():
        code+=line+'\n'

#ModèleYACS_0 = persalys.YACSPhysicalModel('ModèleYACS_0', inputs, outputs, code)
# study without YACS for job launching
import salome_ot
import os
study,ModèleYACS_0=salome_ot.getYacsPyStudy(code)
import pydefx
pydefx_path = os.path.dirname(pydefx.__file__)
light_executor_path = os.path.join(pydefx_path, "plugins", "lightexecutor.py")
mybuilder = pydefx.slurmbuilder.SlurmBuilder(executor=light_executor_path)
myModel = pydefx.SlurmStudy(schemaBuilder=mybuilder)
ModèleYACS_0.setJobModel(myModel)
# study without YACS
ModèleYACS_0.jobParameters().salome_parameters.job_name = 'idefix_job'
ModèleYACS_0.jobParameters().salome_parameters.work_directory = work_directory
ModèleYACS_0.jobParameters().salome_parameters.result_directory = result_directory

ModèleYACS_0.jobParameters().salome_parameters.maximum_duration = max_duration
ModèleYACS_0.jobParameters().salome_parameters.resource_required.name = cluster
ModèleYACS_0.jobParameters().salome_parameters.resource_required.nb_proc = nb_procs
ModèleYACS_0.jobParameters().salome_parameters.resource_required.nb_node = nb_nodes
ModèleYACS_0.jobParameters().salome_parameters.partition = 'cn'
ModèleYACS_0.jobParameters().salome_parameters.exclusive = False
ModèleYACS_0.jobParameters().salome_parameters.wckey =WC_Key
ModèleYACS_0.jobParameters().nb_branches = nb_branches
Study_3D_1.add(ModèleYACS_0)

inputColumns=[]
uncertain_parameter=uncertain_parameter.split(',')
for p_id in range(len(uncertain_parameter)):
    inputColumns.append(p_id)
plan_0 = persalys.ImportedDesignOfExperiment('plan_0', ModèleYACS_0,exp_plan_csv_f, inputColumns)
plan_0.setBlockSize(block_size)

var_interest=var_interest.split(',')
for v_id in range(len(var_interest)):
    var_interest[v_id]=var_interest[v_id].replace(' ','')
interestVariables=var_interest

plan_0.setInterestVariables(interestVariables)
Study_3D_1.add(plan_0)
plan_0.run()
Study_3D_1.save(save_f)

