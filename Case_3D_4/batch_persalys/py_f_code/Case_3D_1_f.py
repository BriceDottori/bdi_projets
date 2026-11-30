#!/gpfsgaia/projets/salome/logiciels/salome/V9_8_0_211215/Salome-V9_8_0-ga/prerequisites/Python-365/bin/python3
# -*- coding: utf-8 -*-
#SBATCH --nodes=1
#SBATCH --ntasks-per-node=34
#SBATCH --ntasks=10
#SBATCH --ntasks-per-core=1
#SBATCH --partition=cn
#SBATCH --exclusive --enable-turbo
#SBATCH --time=0:30:00
#SBATCH --wckey=P120F:PYTHON
#SBATCH --output=job_%j.out.log
#SBATCH --error=job_%j.err.log

# -*- coding: utf-8 -*-
# =============================================================================
# Script to be runned as YACS code for Persalys/OpenTunrs CS case eval
#  
#  Case_3D_1 : Case with adiabatic wall, ventilation in operation and 
#              thermal load in the room 
#       Uncertain parameter : 
#           see _exec functions parameters
#       
#       0D temperature are calculated analytically (simple power balance)
#       
#   Warning FIXME : compare to Case_3D_4 script, restart in case of non convergency 
#               is not yet implemented  
#               Catalyst script generation is not implemented 
# =============================================================================

# =============================================================================
# Standard module import
# =============================================================================
import sys
import importlib
import os
import shutil

def env():
    
    dict_env={}
    root_dir='/scratch/d54380/PSPP/L1.01d_PIRT_3D'
    dict_env["cs_bin_path"]='/projets/saturne/Code_Saturne/7.0/arch/gaia/bin'
    dict_env["cs_py_path"]='/projets/saturne/Code_Saturne/7.0/arch/gaia/lib/python3.6/site-packages'
    dict_env["cs_max_cores"]=50
    dict_env["n_cells_per_core"]=5000

    # Relative path, to be populated according to study case structure

    # python lib used for _exec function eval
    py_lib=os.path.join(root_dir,
                        'lib')
    
    dict_env["saturne_OT"]=py_lib
    dict_env["salome_user_function"]=py_lib
    dict_env["ModelicaScripting"]=py_lib

    dict_env["case_path"]=os.path.join(root_dir,
                                       'CS_Case/Case_3D_1')
    dict_env["mesh_script_path"]=os.path.join(root_dir,
            'CS_Case/MESH')

    if dict_env["mesh_script_path"] not in sys.path:
        sys.path.insert(0,dict_env["mesh_script_path"])

        
    #dict_env["OM_xml_file"]=os.path.join(root_dir,
    #                                     'TaeZoSysPro_Case/Persalys_OT/SIMU_MAT/CS_HVAC_tutorial.Simple_Thermal.Models.Case_3_init.xml')
    
    return dict_env


# =============================================================================
# Define _exec function used by OT/Persalys for g function def
# =============================================================================

def _exec(hexMeshSize,Inlet_Z_percent,Inlet_Y_percent,Outlet_Z_percent,Outlet_Y_percent,Renewal_Rate,Inlet_Speed,Heatload_vol_density,Heatload_Room_density,Heatload_X_percent,Heatload_Y_percent,Heatload_Z_percent,Tsupply,turbModel_index):
    
    # =============================================================================
    # Define case environment : to be done within _exec for YACS py compatibility
    # =============================================================================
    dict_env=env()
    cs_bin_path=dict_env["cs_bin_path"]
    cs_py_path=dict_env["cs_py_path"]
    case_path=dict_env["case_path"]
    
    from Case_3D_1 import main_mesh

    
    # =============================================================================
    # saturne_OT python lib to be added to python Path
    # =============================================================================
    lib_path=dict_env["saturne_OT"]
    if lib_path not in sys.path:
        sys.path.insert(0, lib_path)
        
    from saturne_OT.base import ToolBox as tb
    
    # For dev Purpose, enable to reload module inside Salome instance
    importlib.reload(tb)
    
    # =============================================================================
    #     ModelicaScripting import for running OpenModelica Models
    # =============================================================================
    lib_path=dict_env["ModelicaScripting"]
    if lib_path not in sys.path:
        sys.path.insert(0, lib_path)
        
    from ModelicaScripting.base.ToolBox import MatValues
    
    
    
    dict_inputs={'hexMeshSize':hexMeshSize,
                 'Inlet_Z_percent':Inlet_Z_percent,
                 'Inlet_Y_percent':Inlet_Y_percent,
                 'Outlet_Z_percent':Outlet_Z_percent,
                 'Outlet_Y_percent':Outlet_Y_percent,
                 'Renewal_Rate':Renewal_Rate,
                 'Inlet_Speed':Inlet_Speed,
                 'Heatload_vol_density':Heatload_vol_density,
                 'Heatload_Room_density':Heatload_Room_density,
                 'Heatload_X_percent':Heatload_X_percent,
                 'Heatload_Y_percent':Heatload_Y_percent,
                 'Heatload_Z_percent':Heatload_Z_percent,
                 'Tsupply':Tsupply,
                 'turbModel_index':turbModel_index
                 } # dict key are CS notebook variables
    
    
    check_run_id=tb.checkSuccessfullRun(case_path=case_path,
                                        file_basename='successful_run.csv', 
                                        **dict_inputs)
    
    #compute input var for CS case notebook var
    Room_surface=32.0
    Room_H=2.5
    Room_vol=Room_surface*Room_H
    Qsupply=Room_vol*Renewal_Rate/3600.0
    Heatloads=Room_surface*Heatload_Room_density
    
    dict_inputs_CS={'Qsupply':Qsupply,
                    'Heatloads':Heatloads}
    
    #not a problem to pass unused **kwargs to mesh script
    dict_inputs_mesh=dict_inputs
      
    if check_run_id==None:
        run_id=tb.createResultDir(case_path=case_path)
        
        ref_setup=os.path.join(case_path,
                               'DATA',
                               'setup.xml')
        run_setup=os.path.join(case_path,
                                'RESU',
                                run_id,
                                'setup_'+run_id+'.xml')
        shutil.copy(ref_setup, run_setup)
        
        mesh_dir=os.path.join(case_path,
                              'RESU',
                              run_id,
                              'MESH')
        
        # compute meshes 

        meshesList, n_cells=main_mesh(mesh_dir,
                                      **dict_inputs_mesh)
        
        # set n_procs
        nprocs=int(n_cells/dict_env["n_cells_per_core"])
        nprocs=min(nprocs,dict_env["cs_max_cores"])
        nprocs=max(nprocs,1)
        
        # modify CS xml to link generated meshes
        tb.setMeshesCsXml(cs_py_path=cs_py_path,
                          setup_xml=run_setup,
                          meshesList=meshesList,
                          delExistingMeshes=True)

        # modify turbulence model
        turbModel_l=['off',
                     'k-epsilon',
                     'k-omega-SST',
                     'Rij-EBRSM']
        tb.setTurbModelCsXml(cs_py_path=cs_py_path,
                             setup_xml=run_setup,
                             turbModel=turbModel_l[int(turbModel_index)])
        
        r=tb.run_CS_model(case_path=case_path,
                          run_id=run_id,
                          cs_bin_path=cs_bin_path,
                          nprocs=nprocs,
                          dict_inputs=dict_inputs_CS,
                          setup=run_setup)
        
    else: #_exec already runned,  only perform result reading
        run_id=check_run_id
        r=0
    
    # retrieve results (either from previous computation or just done computation)
    results=tb.getUncertainResults(case_path=case_path,
                                   run_id=run_id,
                                   n_values=14)
    
    # retrieve results from Monitoring balances
    results_3d_b_u_fluxes=tb.getUncertainResults(case_path=case_path,
                                                 run_id=run_id,
                                                 n_values=3,
                                                 fileName='monitoring/unsteady_fluxes.csv'
                                                 )

    if r==0:
        if check_run_id==None: #record only if new run
            tb.dumpFinishComputation(case_path=case_path,
                                     run_id=run_id,
                                     dict_inputs=dict_inputs,
                                     file_basename='successful_run.csv')
        
    if r!=0:
        tb.dumpFinishComputation(case_path=case_path,
                                 run_id=run_id,
                                 dict_inputs=dict_inputs,
                                 file_basename='failed_run.csv')
        
    # Results are CS notebook output variables. Order is CS notebook order
    v0_T_3D_mean=results[0]
    v1_T_3D_Outlet=results[13]
    Qm_Emitter_3D=abs(results[11])
    T_pR_0=results[1]
    T_pR_1=results[2]
    T_pR_2=results[3]
    T_pR_3=results[4]
    T_pR_4=results[5]
    T_pR_5=results[6]
    T_pR_6=results[7]
    T_pR_7=results[8]
    T_pR_8=results[9]
    T_pR_9=results[10]
    Vmax_3D=results[12]

    Flux_3D_UnsteadyGlob=results_3d_b_u_fluxes[1]

    v7_3D_cvg=abs(Flux_3D_UnsteadyGlob/Heatloads)
    
    #Compute 0D balances - TAeZoSysPro model not needed
    Air_rho=1.29*273.15/(273.15+Tsupply)
    Air_cp=1017.24
    Air_mflow=Qsupply*Air_rho
    dist_Emit_Ceiling=(1.0-Heatload_Z_percent)*Room_H
    Emit_L=(Heatloads/Heatload_vol_density)**(1.0/3.0)
    Emit_S=Emit_L**2.0
    Beta=1.0/(273.15+Tsupply)

    
    v2_T_0D=Tsupply+(Heatloads)/(Air_mflow*Air_cp)
    Vel_Emitter=((2.0*Heatloads*9.81*dist_Emit_Ceiling)/(Air_rho*Air_cp*Emit_S*1.0/Beta))**(1.0/3.0)
    QmEmitter_0D=Emit_S*Air_rho*Vel_Emitter
    v3_delta_Qm_adim=abs(Qm_Emitter_3D-QmEmitter_0D)/QmEmitter_0D

    v4_deltaT_3D_0D_admin=(v0_T_3D_mean-v2_T_0D)/(v2_T_0D+273.15)

    v5_delTap0=(T_pR_0-v2_T_0D)/(v2_T_0D+273.15)

    #compute adim number 
    Ri=9.81*(v2_T_0D-Tsupply)*Room_H/Vmax_3D**2.0
    v6_Ri=Ri



    # return to be sorted alphabetically to be inline with IdeFix result file
    return v0_T_3D_mean, v1_T_3D_Outlet, v2_T_0D, v3_delta_Qm_adim, v4_deltaT_3D_0D_admin, v5_delTap0, v6_Ri, v7_3D_cvg

# =============================================================================
# Test function : to be launched within salome shell (smesh, geom needed)
# =============================================================================
    
if __name__=='__main__':
    dict_inputs={'hexMeshSize':0.2,
                 'Inlet_Z_percent':0.5,
                 'Inlet_Y_percent':0.5,
                 'Outlet_Z_percent':0.8,
                 'Outlet_Y_percent':0.1,
                 'Renewal_Rate':5,
                 'Inlet_Speed':2.5,
                 'Heatload_vol_density':30000,
                 'Heatload_Room_density':100,
                 'Heatload_X_percent':0.5,
                 'Heatload_Y_percent':0.5,
                 'Heatload_Z_percent':0.5,
                 'Tsupply':16,
                 'turbModel_index':2
                 } 
    args=[]
    for elt in dict_inputs.items():
        args.append(elt[1])

    y=_exec(*args)
    print('v0_T_3D_mean0 : %f'%(y[0]))
    print('v1_T_3D_Outlet: %f'%(y[1]))
    print('v2_T_0D: %f'%(y[2]))
    print('v3_delta_Qm_adim: %f'%(y[3]))
    print('v4_deltaT_3D_0D_admin: %f'%(y[4]))
    print('v5_delTap0: %f'%(y[5]))
    print('v6_Ri: %f'%(y[6]))
    print('v7_3D_cvg: %f'%(y[7]))
    
    
