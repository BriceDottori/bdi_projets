#!/usr/bin/env python
# coding: utf-8

from __future__ import print_function
import openturns as ot
import persalys

###parameters to be populated for a given study ####

py_f_code = '../../py_f_code/Case_3D_4_f_1.py'
uncertain_parameter='hexMeshSize,Inlet_Z_percent,Inlet_Y_percent,Outlet_Z_percent,Outlet_Y_percent,Room_surface,Room_ratio,Room_H,Renewal_Rate,Inlet_Speed,Hl_density,Hl_W_per_Cab,Cabinet_H,Cab_Em_Per,Cab_X_percent,Cab_Y_percent,Tsupply,Tadj,Wall_f_integral,Wall_f_add_on,turbModel_index,DeltaTCab'
var_interest='v00_T_3D_mean,v01_T_3D_Outlet,v02_T_0D,v03_T_3D_mean_H,v04_T0D_H,v05_deltaT_3D_0D_admin,v06_T_3D_1m_mean,v07_PwallCv_3D,v08_PwallRad_3D,v09_PwallCv_0D,v10_PwallRad_0D,v11_PemitCv_3D,v12_PemitRad_3D,v13_PemitCv_0D,v14_PemitRad_0D,v15_CabHeadLossCoeff,v16_3D_cvg,v17_DeltaTCab_cvg,v18_n_run_id'

study_name='Study_3D_4'

exp_plan_csv_f='./Study_3D_4_exp1.csv'
save_f='./Case_3D_4_f_1_exp1.xml'

#GAIA parameter 
cluster='gaia'
nb_nodes=6
nb_procs=204
nb_branches=51
block_size=50
WC_Key='P120F:SALOME'
max_duration='05:00'
work_directory= '/scratch/d54380/PSPP/tmp_idfx/L101d/Case_4/workingdir'
result_directory= '/scratch/d54380/PSPP/tmp_idfx/L101d/Case_4/tmp'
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
ModèleYACS_0.jobParameters().salome_parameters.exclusive = True
ModèleYACS_0.jobParameters().salome_parameters.wckey =WC_Key
#ModèleYACS_0.jobParameters().salome_parameters.resource_required.mem_mb = 180000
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

