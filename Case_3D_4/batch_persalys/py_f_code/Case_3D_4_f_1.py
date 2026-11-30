#!/gpfsgaia/projets/salome/logiciels/salome/V9_8_0_211215/Salome-V9_8_0-ga/prerequisites/Python-365/bin/python3
# -*- coding: utf-8 -*-
#SBATCH --nodes=1
#SBATCH --ntasks=34
#SBATCH --ntasks-per-core=1
#SBATCH --partition=cn
#SBATCH --exclusive --enable-turbo
#SBATCH --time=3:30:00
#SBATCH --wckey=P120F:PYTHON
#SBATCH --output=job_%j.out.log
#SBATCH --error=job_%j.err.log

# -*- coding: utf-8 -*-
# =============================================================================
# Script to be runned as YACS code for Persalys/OpenTunrs CS case eval

#  Case_3D_4_f_1 : same than f (f_0)  but DeltaTcab is fixed and associated 
#       cab headlossed adjusted during simulation with pid in user routines
#       
# 
#       A TAeZoSyPro model is also runned to compare 0D to 3D
#           Warning : Model to be compiled on used machine because
#                       of dynamic linking
#       
# =============================================================================

# =============================================================================
# Standard module import
# =============================================================================
import sys
import importlib
import os
import shutil
from glob import glob
import matplotlib

def env():
    
    dict_env={}
    root_dir=os.path.join(os.getcwd(),'../')
    dict_env["cs_bin_path"]='/home/d54380/Logiciels/CodeSaturne/CS_7.0.2/install/scibian10/bin'
    dict_env["cs_py_path"]='/home/d54380/Logiciels/CodeSaturne/CS_7.0.2/install/scibian10/lib/python3.9/site-packages'
    
    
    
    root_dir='/scratch/d54380/PSPP/L1.01d_PIRT_3D'
    dict_env["cs_bin_path"]='/projets/saturne/Code_Saturne/7.0/arch/gaia/bin'
    dict_env["cs_py_path"]='/projets/saturne/Code_Saturne/7.0/arch/gaia/lib/python3.6/site-packages'
    
    dict_env["cs_max_cores"]=20
    dict_env["n_cells_per_core"]=10000

    dict_env["run_prefix"]='Study_1/OT_Persalys_'
    dict_env["sucessfull_run"]='RESU/Study_1_sucessfull_run.csv'
    dict_env["needRestart_run"]='RESU/Study_1_needRestartRun.csv'
    dict_env["failed_run"]='RESU/Study_1_failedRun.csv'

    # Relative path, to be populated according to study case structure

    # python lib used for _exec function eval
    py_lib=os.path.join(root_dir,
                        'lib')
    
    dict_env["saturne_OT"]=py_lib
    dict_env["salome_user_function"]=py_lib
    dict_env["ModelicaScripting"]=py_lib

    dict_env["case_path"]=os.path.join(root_dir,
                                       'CS_Case/Case_3D_4')
    dict_env["mesh_script_path"]=os.path.join(root_dir,
            'CS_Case/MESH')

    if dict_env["mesh_script_path"] not in sys.path:
        sys.path.insert(0,dict_env["mesh_script_path"])

        
    dict_env["OM_xml_file"]=os.path.join(root_dir,
            'TAeZoSysPro_Case/Modelica_Models/Persalys/Case_4/SIMU_MAT/',
            'L101d_PIRT_3D.Studies.SteadyState.Case_4_init.xml')
    
    return dict_env


# =============================================================================
# Define _exec function used by OT/Persalys for g function def
# =============================================================================

def _exec(hexMeshSize,Inlet_Z_percent,Inlet_Y_percent,Outlet_Z_percent,Outlet_Y_percent,Room_surface,Room_ratio,Room_H,Renewal_Rate,Inlet_Speed,Hl_density,Hl_W_per_Cab,Cabinet_H,Cab_Em_Per,Cab_X_percent,Cab_Y_percent,Tsupply,Tadj,Wall_f_integral,Wall_f_add_on,turbModel_index,DeltaTCab):
    
    # =============================================================================
    # Define case environment : to be done within _exec for YACS py compatibility
    # =============================================================================
    dict_env=env()
    cs_bin_path=dict_env["cs_bin_path"]
    cs_py_path=dict_env["cs_py_path"]
    case_path=dict_env["case_path"]
    run_prefix=dict_env["run_prefix"]
    
    from m_Case_3D_4 import main_mesh
    matplotlib.use('agg')
    
    # =============================================================================
    # saturne_OT python lib to be added to python Path
    # =============================================================================
    lib_path=dict_env["saturne_OT"]
    if lib_path not in sys.path:
        sys.path.insert(0, lib_path)
        
    from saturne_OT.base import ToolBox as tb
    from saturne_OT.base.CsProfileMean import Profile 
    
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
                 'Room_surface':Room_surface,
                 'Room_ratio':Room_ratio,
                 'Room_H':Room_H,
                 'Renewal_Rate':Renewal_Rate,
                 'Inlet_Speed':Inlet_Speed,
                 'Hl_density':Hl_density,
                 'Hl_W_per_Cab':Hl_W_per_Cab,
                 'Cabinet_H':Cabinet_H,
                 'Cab_Em_Per':Cab_Em_Per,
                 'Cab_X_percent':Cab_X_percent,
                 'Cab_Y_percent':Cab_Y_percent,
                 'Tsupply':Tsupply,
                 'Tadj':Tadj,
                 'Wall_f_integral':Wall_f_integral,
                 'Wall_f_add_on':Wall_f_add_on,
                 'turbModel_index':turbModel_index,
                 'DeltaTCab':DeltaTCab
                 } # dict key are CS notebook variables
    
    
    check_run_id=tb.checkSuccessfullRun(case_path=case_path,
                                        file_basename=dict_env["sucessfull_run"], 
                                        **dict_inputs)
    
    checkRestart_run_id=tb.checkSuccessfullRun(case_path=case_path,
                                               file_basename=dict_env["needRestart_run"],
                                               **dict_inputs)
    
    #compute input var for CS case notebook var
    Room_W=(Room_surface/Room_ratio)**(1.0/2.0)
    Room_W=round(Room_W,ndigits=2)
    Room_L=Room_W*Room_ratio
    Room_L=round(Room_L,ndigits=2)

    
    Room_vol=Room_surface*Room_H
    Qsupply=Room_vol*Renewal_Rate/3600.0
    Heatloads=Room_surface*Hl_density
    
    dict_inputs_CS={'Qsupply':Qsupply,
                    'Heatloads':Heatloads,
                    'Tadj':Tadj,
                    'Wall_f_integral':Wall_f_integral,
                    'Wall_f_add_on':Wall_f_add_on,
                    'Tsupply':Tsupply,
                    'Room_H':Room_H,
                    'Room_W':Room_W,
                    'Room_L':Room_L,
                    'DeltaTCab':DeltaTCab
                    }
    
    #generate inputs/outputs for TAeZoSysPro Models
    dict_inputs_OM ={'exp_parameters.HL_Cab_Em_per':Cab_Em_Per*1.0+0.0,
                   'exp_parameters.HL_Cab_H':Cabinet_H*1.0+0.0,
                   'exp_parameters.HL_W_per_cabinet':Hl_W_per_Cab*1.0+0.0,
                   'exp_parameters.HL_density_cabinets':Hl_density*1.0+0.0,
                   'exp_parameters.HVAC_T_supply':Tsupply*1.0+273.15,
                   'exp_parameters.LC_T_Adj':Tadj*1.0+273.15,
                   'exp_parameters.Renewal_Rate':Renewal_Rate*1.0+0.0,
                   'exp_parameters.Room_H':Room_H*1.0+0.0,
                   'exp_parameters.Room_ratio':Room_ratio*1.0+0.0,
                   'exp_parameters.Room_surface':Room_surface*1.0+0.0}
    
    output_OM = ['Air.medium.T',
            'IC_cabinet.mass_casing.T',
            'IC_cabinet.mass_emitter.T',
            'P_Emitter_Cv',
            'P_Emitter_Cv_norm',
            'P_Emitter_Rad',
            'P_Emitter_Rad_norm',
            'P_EnveloppeExt_Cv',
            'P_EnveloppeExt_Cv_norm',
            'P_EnveloppeExt_Rad',
            'P_EnveoppExt_Rad_norm',
            'P_HVAC',
            'P_HVAC_norm',
            'P_HeatLoads',
            'P_HeatLoads_norm',
            'P_Walls',
            'P_Walls_CeilingCv',
            'P_Walls_CeilingCv_norm',
            'P_Walls_CeilingRad',
            'P_Walls_CeilingRad_norm',
            'P_Walls_GroundCv',
            'P_Walls_GroundCv_norm',
            'P_Walls_GroundRad',
            'P_Walls_GroundRad_norm',
            'P_Walls_VertCv',
            'P_Walls_VertCv_norm',
            'P_Walls_VertRad',
            'P_Walls_VertRad_norm',
            'P_Walls_conv',
            'P_Walls_conv_norm',
            'P_Walls_norm',
            'P_Walls_rad_norm',
            'T_wall',
            'P_Walls_rad']

    ExtractTime_OM=['10']    
    OM_xml_file=dict_env["OM_xml_file"]
    
    #not a problem to pass unused **kwargs to mesh script
    dict_inputs_mesh=dict_inputs.copy()
    dict_inputs_mesh['HexMeshSizeAir']=dict_inputs['hexMeshSize']
    dict_inputs_mesh['HexMeshSizeWalls']=dict_inputs['hexMeshSize']
    dict_inputs_mesh['HexMeshSolidSize']=dict_inputs['hexMeshSize']
      
    #Compute rough 0D order of magnitude : for Catalyst Script settings

    Air_rho=1.29*273.15/(273.15+Tsupply)
    Air_cp=1017.24
    Air_mflow=Qsupply*Air_rho
    n_emitters=Heatloads/Hl_W_per_Cab
    Cab_L=0.8
    Emit_S=Cab_L*0.7*Cabinet_H*0.1*n_emitters
    Beta=1.0/(273.15+Tsupply)
    ksi_cab=20.0
    Room_Walls_S=(Room_L*Room_H+Room_L*Room_W+Room_H*Room_W)*2.0
    K_Walls=3.3

    v2_T_0D=(Air_mflow*Air_cp*Tsupply+K_Walls*Room_Walls_S*Tadj+Heatloads)/(Air_mflow*Air_cp+Room_Walls_S*K_Walls)
    Vel_Emitter=((2.0*Heatloads*9.81*Cabinet_H)/(ksi_cab*Air_rho*Air_cp*Emit_S*1.0/Beta))**(1.0/3.0)
    QmEmitter_0D=Emit_S*Air_rho*Vel_Emitter
    deltaT=Heatloads/(QmEmitter_0D*1017)
    deltaT=DeltaTCab*1.1

    Cab_L=0.8
    Cab_W=0.5
    btb=0.0
    if (Cab_L+0.06*2)*int(n_emitters)>Room_L*0.9:
        btb=1.0

    if btb==0.0:
        Cab_W_tot=Cab_W
    else:
        Cab_W_tot=2.0*Cab_W
    
    Cab_min_wall_space=max(hexMeshSize+0.06*2.0,0.1)
    Cab_Y_min=(Cab_W_tot)/2.0+Cab_min_wall_space-0.06
    Cab_Y_max=Room_W-(Cab_W_tot)/2.0-Cab_min_wall_space-0.06
    Cab_Y_center=Cab_Y_min+(Cab_Y_max-Cab_Y_min)*Cab_Y_percent


    catalyst_dict={'@Tmin':Tsupply,
                   '@Tmax':v2_T_0D+deltaT,
                   '@Tmiddle':Tsupply+deltaT/2.0,
                   '@TQ1':Tsupply+deltaT/4.0,
                   '@TQ3':Tsupply+3.0*deltaT/4.0,
                   '@Y1':Cab_Y_center/2.0,
                   '@Y2':Cab_Y_center-Cab_W/2.0*btb,
                   '@Y3':(Room_W-Cab_Y_center)/2.0+Cab_Y_center,
                   '@Vmin':0.0,
                   '@Vmax':Inlet_Speed*1.3,
                   '@kmin':0.0,
                   '@kmax':1.0/2.0*((Inlet_Speed*1.3)**2.0)*0.05
                  }
    # ignore checkRestart if run not found in successfull runs
    if check_run_id==None:
        checkRestart_run_id=None

    if check_run_id==checkRestart_run_id:
        run_id=tb.createResultDir(case_path=case_path,run_prefix=run_prefix)
        
        #dump in file case parameter values (usefull for debugging)
        tb.dumpFinishComputation(case_path=case_path,
                                 run_id=run_id,
                                 dict_inputs=dict_inputs,
                                 file_basename=os.path.join('RESU',run_id,'uncertain_parameters.csv'))
        
        ref_setup=os.path.join(case_path,
                               'DATA',
                               'setup.xml')
        run_setup=os.path.join(case_path,
                                'RESU',
                                run_id,
                                'setup_'+os.path.basename(run_id)+'.xml')
        shutil.copy(ref_setup, run_setup)
        
        mesh_dir=os.path.join(case_path,
                              'RESU',
                              run_id,
                              'MESH')

        catalyst_dict_f=os.path.join(case_path,
                                    'RESU',
                                    run_id,
                                    'Catalyst_dict.txt'
                                    )
        #Catalyst dict used by cs_user_script.py stored in DATA folder
        # of each case
        with open(catalyst_dict_f,'w') as f:
            for elt in catalyst_dict.items():
                f.write(str(elt[0])+':'+str(elt[1])+'\n')


        
        # compute meshes or set restart path

        if checkRestart_run_id==None:
            meshesList, n_cells=main_mesh(mesh_dir,
                                          **dict_inputs_mesh)
            # modify CS xml to link generated meshes
            tb.setMeshesCsXml(cs_py_path=cs_py_path,
                          setup_xml=run_setup,
                          meshesList=meshesList,
                          delExistingMeshes=True)

        else:
            restart_run_id_pattern=os.path.join(case_path,
                                        'RESU',
                                        checkRestart_run_id,
                                        'MESH/*.txt')
            
            mesh_dir=os.path.join(case_path,
                                       'RESU',
                                       run_id,
                                       'MESH')
            checkpoint_dir=os.path.join(case_path,
                                        'RESU',
                                        run_id,
                                        'checkpoint')
            m_input=os.path.join(case_path,
                                 'RESU',
                                 checkRestart_run_id,
                                 'checkpoint/mesh_input.csm')
            os.makedirs(mesh_dir)
            os.makedirs(checkpoint_dir)

            shutil.copy(m_input,checkpoint_dir)
            for f in glob(restart_run_id_pattern):
                dest=os.path.join(mesh_dir,
                                 os.path.basename(f))
                shutil.copy(f,dest)

                    
            n_cells_f=os.path.join(mesh_dir,
                           'n_cells.txt')
            
            with open(n_cells_f,'r') as f:
                    n_cells=int(f.readline())
            
            restartPath=os.path.join(case_path,
                                     'RESU',
                                     checkRestart_run_id,
                                     'checkpoint')
            tb.setRestartPathCsXml(cs_py_path=cs_py_path,
                                   setup_xml=run_setup,
                                   restartPath=restartPath)

            #reset mesh in setup, mesh from checkpoint used
            tb.setMeshesCsXml(cs_py_path=cs_py_path,
                              setup_xml=run_setup,
                              meshesList=[],
                              delExistingMeshes=True)

        # set n_procs
        nprocs=int(n_cells/dict_env["n_cells_per_core"])
        nprocs=min(nprocs,dict_env["cs_max_cores"])
        nprocs=max(nprocs,1)
        
        # modify turbulence model
        turbModel_l=['off',
                     'k-epsilon',
                     'k-omega-SST',
                     'Rij-EBRSM']
        tb.setTurbModelCsXml(cs_py_path=cs_py_path,
                             setup_xml=run_setup,
                             turbModel=turbModel_l[int(turbModel_index)],
                             scheme='upwind')
        
        r=tb.run_CS_model(case_path=case_path,
                          run_id=run_id,
                          cs_bin_path=cs_bin_path,
                          nprocs=nprocs,
                          dict_inputs=dict_inputs_CS,
                          setup=run_setup,
                          OM_xml_file=OM_xml_file,
                          dict_inputs_OM=dict_inputs_OM)
        
    else: #_exec already runned,  only perform result reading
        run_id=check_run_id
        r=0
    
    # retrieve results from Monitoring balances
    results_3d_v_b=tb.getUncertainResults(case_path=case_path,
                                         run_id=run_id,
                                         n_values=50,
                                         fileName='monitoring/volumes_balances.csv'
                                         )

    results_3d_u_b=tb.getUncertainResults(case_path=case_path,
                                         run_id=run_id,
                                         n_values=50,
                                         fileName='monitoring/unsteady_fluxes.csv'
                                         )

    results_3d_w_b=tb.getUncertainResults(case_path=case_path,
                                         run_id=run_id,
                                         n_values=50,
                                         fileName='monitoring/walls_balances.csv'
                                         )

    results_3d_o_b=tb.getUncertainResults(case_path=case_path,
                                         run_id=run_id,
                                         n_values=50,
                                         fileName='monitoring/outlet_balance.csv'
                                         )
    
    results_3d_HeadLosses=tb.getUncertainResults(case_path=case_path,
                                                 run_id=run_id,
                                                 n_values=50,
                                                 fileName='monitoring/headloss.csv')
    #retrieve mean profiles
    profile_path=os.path.join(case_path,
                              'RESU',
                              run_id,
                              'profiles/T_vertical_profile')
    profile_T_Room_Vert=Profile(profile_path)
    profile_T_Room_Vert.read_profil_setup() 
    profile_T_Room_Vert.read_csv_results()
    profile_T_Room_Vert.plot_graph(time_index=-1)
    
    profile_T_Room_Vert_Values=profile_T_Room_Vert.getProfileValues(-1)

    # retrieve 0D results
    #create an object to extract and store result from .mat (0D model)
    dir_0D=os.path.join(case_path,
                        'RESU',
                        run_id,
                        'Modelica')
    OM_result_file=os.path.join(dir_0D,
                                os.path.basename(run_id)+'.mat')
    matValues=MatValues(name='run_id', matFile=OM_result_file)
    matValues.addVars(Vars=output_OM)
    matValues.extractTimes=ExtractTime_OM
    
    
    if r==0:
        matValues.ExtractValuesFromMat()
        T_air_0D=matValues.RawValues[0][0]*1.0+-273.15
        T_enveloppe_0D=matValues.RawValues[0][1]*1.0+-273.15
        T_emitter_0D=matValues.RawValues[0][2]*1.0+-273.15
        P_Emitter_Cv_0D=matValues.RawValues[0][3]*1.0+0.0
        P_Emitter_Cv_norm_0D=matValues.RawValues[0][4]*1.0+0.0
        P_Emitter_Rad_0D=matValues.RawValues[0][5]*1.0+0.0
        P_Emitter_Rad_norm_0D=matValues.RawValues[0][6]*1.0+0.0
        P_EnveloppeExt_Cv_0D=matValues.RawValues[0][7]*1.0+0.0
        P_EnveloppeExt_Cv_norm_0D=matValues.RawValues[0][8]*1.0+0.0
        P_EnveloppeExt_Rad_0D=matValues.RawValues[0][9]*1.0+0.0
        P_EnveoppExt_Rad_norm_0D=matValues.RawValues[0][10]*1.0+0.0
        P_HVAC_0D=matValues.RawValues[0][11]*1.0+0.0
        P_HVAC_norm_0D=matValues.RawValues[0][12]*1.0+0.0
        P_HeatLoads_0D=matValues.RawValues[0][13]*1.0+0.0
        P_HeatLoads_norm_0D=matValues.RawValues[0][14]*1.0+0.0
        P_Walls_0D=matValues.RawValues[0][15]*1.0+0.0
        P_Walls_CeilingCv_0D=matValues.RawValues[0][16]*1.0+0.0
        P_Walls_CeilingCv_norm_0D=matValues.RawValues[0][17]*1.0+0.0
        P_Walls_CeilingRad_0D=matValues.RawValues[0][18]*1.0+0.0
        P_Walls_CeilingRad_norm_0D=matValues.RawValues[0][19]*1.0+0.0
        P_Walls_GroundCv_0D=matValues.RawValues[0][20]*1.0+0.0
        P_Walls_GroundCv_norm_0D=matValues.RawValues[0][21]*1.0+0.0
        P_Walls_GroundRad_0D=matValues.RawValues[0][22]*1.0+0.0
        P_Walls_GroundRad_norm_0D=matValues.RawValues[0][23]*1.0+0.0
        P_Walls_VertCv_0D=matValues.RawValues[0][24]*1.0+0.0
        P_Walls_VertCv_norm_0D=matValues.RawValues[0][25]*1.0+0.0
        P_Walls_VertRad_0D=matValues.RawValues[0][26]*1.0+0.0
        P_Walls_VertRad_norm_0D=matValues.RawValues[0][27]*1.0+0.0
        P_Walls_conv_0D=matValues.RawValues[0][28]*1.0+0.0
        P_Walls_conv_norm_0D=matValues.RawValues[0][29]*1.0+0.0
        P_Walls_norm_0D=matValues.RawValues[0][30]*1.0+0.0
        P_Walls_rad_norm_0D=matValues.RawValues[0][31]*1.0+0.0
        T_wall_0D=matValues.RawValues[0][32]*1.0+-273.15
        P_Walls_rad_0D=matValues.RawValues[0][33]*1.0+0.0
        
    if r!=0:
        T_air_0D=float('nan')
        T_enveloppe_0D=float('nan')
        T_emitter_0D=float('nan')
        P_Emitter_Cv_0D=float('nan')
        P_Emitter_Cv_norm_0D=float('nan')
        P_Emitter_Rad_0D=float('nan')
        P_Emitter_Rad_norm_0D=float('nan')
        P_EnveloppeExt_Cv_0D=float('nan')
        P_EnveloppeExt_Cv_norm_0D=float('nan')
        P_EnveloppeExt_Rad_0D=float('nan')
        P_EnveoppExt_Rad_norm_0D=float('nan')
        P_HVAC_0D=float('nan')
        P_HVAC_norm_0D=float('nan')
        P_HeatLoads_0D=float('nan')
        P_HeatLoads_norm_0D=float('nan')
        P_Walls_0D=float('nan')
        P_Walls_CeilingCv_0D=float('nan')
        P_Walls_CeilingCv_norm_0D=float('nan')
        P_Walls_CeilingRad_0D=float('nan')
        P_Walls_CeilingRad_norm_0D=float('nan')
        P_Walls_GroundCv_0D=float('nan')
        P_Walls_GroundCv_norm_0D=float('nan')
        P_Walls_GroundRad_0D=float('nan')
        P_Walls_GroundRad_norm_0D=float('nan')
        P_Walls_VertCv_0D=float('nan')
        P_Walls_VertCv_norm_0D=float('nan')
        P_Walls_VertRad_0D=float('nan')
        P_Walls_VertRad_norm_0D=float('nan')
        P_Walls_conv_0D=float('nan')
        P_Walls_conv_norm_0D=float('nan')
        P_Walls_norm_0D=float('nan')
        P_Walls_rad_norm_0D=float('nan')
        T_wall_0D=float('nan')
        P_Walls_rad_0D=float('nan')
        
        
        

    # Perform post proccessing on extracted results
    v00_T_3D_mean=results_3d_v_b[9]
    v01_T_3D_Outlet=results_3d_o_b[1]

    #Power balances
    P_Walls_cv_3D=0.0
    P_Walls_rad_3D=0.0
    P_Wall_VertCv_3D=0.0
    P_Wall_VertRad_3D=0.0
    P_wall_CeilingCv_3D=0.0
    P_wall_CeilingRad_3D=0.0
    P_wall_GroundCv_3D=0.0
    P_wall_GroundRad_3D=0.0
    P_wall_extCv_3D=0.0
    P_wall_GroundCond_3D=0.0

    P_emitter_Cv_3D=0.0
    P_emitter_Rad_3D=0.0
    P_enveloppeExtCv_3D=0.0
    P_enveloppeExtRad_3D=0.0

    
    for w_id in range(6):
        P_Walls_cv_3D+=results_3d_w_b[2*w_id+1]
        P_Walls_rad_3D+=results_3d_w_b[2*w_id+2]
        P_wall_extCv_3D+=results_3d_w_b[2*w_id+13]
        if w_id<4:
            P_Wall_VertCv_3D+=results_3d_w_b[2*w_id+1]
            P_Wall_VertRad_3D+=results_3d_w_b[2*w_id+2]
        if w_id==4:
            P_wall_CeilingCv_3D=results_3d_w_b[2*w_id+1]
            P_wall_CeilingRad_3D=results_3d_w_b[2*w_id+2]
        if w_id==5:
            P_wall_GroundCv_3D=results_3d_w_b[2*w_id+1]
            P_wall_GroundRad_3D=results_3d_w_b[2*w_id+2]

    P_wall_GroundCond_3D=P_wall_extCv_3D-P_Walls_cv_3D-P_Walls_rad_3D
    P_HVAC_3D=results_3d_o_b[2]*1017.24*(Tsupply-v01_T_3D_Outlet)

    P_emitter_Cv_3D=results_3d_w_b[25]
    P_emitter_Rad_3D=results_3d_w_b[26]
    P_enveloppeExtCv_3D=results_3d_w_b[27]
    P_enveloppeExtRad_3D=results_3d_w_b[28]


    Global_balance_3D=Heatloads+P_HVAC_3D-P_Walls_cv_3D-P_Walls_rad_3D
    Global_balance_ext=Heatloads-P_wall_extCv_3D+P_HVAC_3D
    
    print('Emitter cv : %f - rad : %f'%(P_emitter_Cv_3D,P_emitter_Rad_3D))
    print('wall cv : %f - wall rad : %f'%(P_Walls_cv_3D,P_Walls_rad_3D))
    print('wall ground cv : %f - wall ground rad : %f'%(P_wall_GroundCv_3D,P_wall_GroundRad_3D))
    print('Cond Ground - Cab : %f'%(P_wall_GroundCond_3D))

    
    v02_T_0D=T_air_0D
    v03_T_3D_mean_H=profile_T_Room_Vert.getProfileDirValue(-1,v00_T_3D_mean)
    if len(v03_T_3D_mean_H)==1:
        v03_T_3D_mean_H=v03_T_3D_mean_H[0]
    else:
        v03_T_3D_mean_H=float('nan')

    print('v03_T_3D_mean_H :%f'%(v03_T_3D_mean_H))

    v04_T0D_H=profile_T_Room_Vert.getProfileDirValue(-1,v02_T_0D)
    if len(v04_T0D_H)==1:
        v04_T0D_H=v04_T0D_H[0]
    else:
        v04_T0D_H=float('nan')
    print('v04_T0D_H : %f'%(v04_T0D_H))
    #v3_delta_Qm_adim=abs(Qm_Emitter_3D-QmEmitter_0D)/QmEmitter_0D

    v05_deltaT_3D_0D_admin=(v00_T_3D_mean-v02_T_0D)/(v02_T_0D+273.15)
    v06_T_3D_1m_mean=profile_T_Room_Vert.getFieldValueDir(-1,1.0)

    v07_PwallCv_3D=P_Walls_cv_3D
    v08_PwallRad_3D=P_Walls_rad_3D
    v09_PwallCv_0D=P_Walls_conv_0D
    v10_PwallRad_0D=P_Walls_rad_0D
    v11_PemitCv_3D=P_emitter_Cv_3D
    v12_PemitRad_3D=P_emitter_Rad_3D
    v13_PemitCv_0D=P_Emitter_Cv_0D
    v14_PemitRad_0D=P_Emitter_Rad_0D
    #compute adim number 
    #Ri=9.81*(v2_T_0D-Tsupply)*Room_H/Vmax_3D**2.0
    #v6_Ri=Ri
    v15_CabHeadLossCoeff=results_3d_HeadLosses[1]

    Flux_3D_UnsteadyGlob=results_3d_u_b[1]
    v16_3D_cvg=abs(Flux_3D_UnsteadyGlob/Heatloads)
    
    v17_DeltaTCab_cvg=(results_3d_v_b[7]-results_3d_v_b[5])/DeltaTCab

    n_run_id=int(run_id.split('_')[-1])
    v18_n_run_id=n_run_id
    print('v18_n_run_id:%f'%(v18_n_run_id))
    #set criteria for restart need
    restart_need=False
    if v16_3D_cvg>0.005:
        restart_need=True

    #dump state of computation
    if r==0:
        if check_run_id==checkRestart_run_id: #record only if new run
            tb.dumpFinishComputation(case_path=case_path,
                                     run_id=run_id,
                                     dict_inputs=dict_inputs,
                                     file_basename=dict_env["sucessfull_run"])
        if restart_need==True:
            tb.dumpFinishComputation(case_path=case_path,
                                     run_id=run_id,
                                     dict_inputs=dict_inputs,
                                     file_basename=dict_env["needRestart_run"])
    if r!=0:
        tb.dumpFinishComputation(case_path=case_path,
                                 run_id=run_id,
                                 dict_inputs=dict_inputs,
                                 file_basename=dict_env["failed_run"])
    
    

    # return to be sorted alphabetically to be inline with IdeFix result file

    return v00_T_3D_mean,v01_T_3D_Outlet,v02_T_0D,v03_T_3D_mean_H,v04_T0D_H,v05_deltaT_3D_0D_admin,v06_T_3D_1m_mean,v07_PwallCv_3D,v08_PwallRad_3D,v09_PwallCv_0D,v10_PwallRad_0D,v11_PemitCv_3D,v12_PemitRad_3D,v13_PemitCv_0D,v14_PemitRad_0D,v15_CabHeadLossCoeff,v16_3D_cvg,v17_DeltaTCab_cvg,v18_n_run_id

# =============================================================================
# Test function : to be launched within salome shell (smesh, geom needed)
# =============================================================================
    
if __name__=='__main__':
    dict_inputs={'hexMeshSize':0.18,
                 'Inlet_Z_percent':0.75,
                 'Inlet_Y_percent':0.5,
                 'Outlet_Z_percent':0.8,
                 'Outlet_Y_percent':0.5,
                 'Room_surface':41.4,
                 'Room_ratio':3.28,
                 'Room_H':2.8,
                 'Renewal_Rate':4.0,
                 'Inlet_Speed':1.0,
                 'Hl_density':121.0,
                 'Hl_W_per_Cab':1000.0,
                 'Cabinet_H':2.0,
                 'Cab_Em_Per':0.5,
                 'Cab_X_percent':0.5,
                 'Cab_Y_percent':0.5,
                 'Tsupply':16.0,
                 'Tadj':20.0,
                 'Wall_f_integral':1.0,
                 'Wall_f_add_on':1.0,
                 'turbModel_index':2.0,
                 'DeltaTCab':20.0
                 } 

    y=_exec(**dict_inputs)
    print('v00_T_3D_mean0 : %f'%(y[0]))
    print('v01_T_3D_Outlet: %f'%(y[1]))
    print('v02_T_0D: %f'%(y[2]))
    print('v03_T_3D_mean_H: %f'%(y[3]))
    print('v04_T0D_H: %f'%(y[4]))
    print('v05_deltaT_3D_0D_admin: %f'%(y[5]))
    print('v06_T_3D_1m_mean: %f'%(y[6]))
    print('v07_PwallCv_3D: %f'%(y[7]))
    print('v08_PwallRad_3D: %f'%(y[8]))
    print('v09_PwallCv_0D: %f'%(y[9]))
    print('v10_PwallRad_0D: %f'%(y[10]))
    print('v11_PemitCv_3D: %f'%(y[11]))
    print('v12_PemitRad_3D: %f'%(y[12]))
    print('v13_PemitCv_0D: %f'%(y[13]))
    print('v14_PemitRad_0D: %f'%(y[14]))
    print('v15_CabHeadLossCoeff: %f'%(y[15]))
    print('v16_3D_cvg: %f'%(y[16]))
    print('v17_DeltaTCab_cvg: %f'%(y[17]))
    print('v18_n_run_id: %f'%(y[18]))
    
    
