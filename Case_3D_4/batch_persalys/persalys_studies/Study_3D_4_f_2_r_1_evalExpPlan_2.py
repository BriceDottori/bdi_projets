#!/usr/bin/env python
# coding: utf-8

from __future__ import print_function
import openturns as ot
import persalys

###parameters to be populated for a given study ####

py_f_code = '../../py_f_code/Case_3D_4_f_2_r_1.py'
uncertain_parameter='hexMeshSize,Inlet_Z_percent,Inlet_Y_percent,Outlet_Z_percent,Outlet_Y_percent,Room_surface,Room_ratio,Room_H,Renewal_Rate,Inlet_Speed,Hl_density,Hl_W_per_Cab,Cabinet_H,Cab_Em_Per,Cab_X_percent,Cab_Y_percent,Tsupply,Tadj,Wall_f_integral,Wall_f_add_on,turbModel_index,ksiCab'
var_interest='v00_T_3D_mean,v01_T_0D,v02_T_3D_Outlet,v03_T_pVert_00,v04_T_pVert_01,v05_T_pVert_02,v06_T_pVert_03,v07_T_pVert_04,v08_T_pVert_05,v09_T_pVert_06,v10_T_pVert_07,v11_T_pVert_08,v12_T_pVert_09,v13_T_1m_3D,v14_T_InletCab_3D,v15_T_OutletCab_3D,v16_DT_refStrat,v17_Tn_0D,v18_Tn_3D_Outlet,v19_Tn_3D_Ground,v20_Tn_3D_Ceiling,v21_Tn_3D_InletCab,v22_Tn_3D_1m,v23_T0D_H,v24_T_3D_mean_H,v25_T_3D_Outlet_H,v26_T0D_Hn,v27_T_3D_mean_Hn,v28_T_3D_Outlet_Hn,v29_PNorm_HVAC_3D,v30_PNorm_HVAC_0D,v31_T_emitters_3D,v32_T_emitters_0D,v33_T_enveloppe_3D,v34_T_enveloppe_0D,v35_DeltaTStratif,v36_DeltaTStratifNorm,v37_DeltaTCab,v38_DeltaTCabNorm,v39_T_0D_glob,v40_T_0D_globNorm,v41_3D_cvg,v42_n_run_id'

study_name='Study_3D_4_f_2_r_1'

exp_plan_csv_f='./Study_3D_4_exp2.csv'
save_f='./Case_3D_4_f_2_r_1_exp2.xml'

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

