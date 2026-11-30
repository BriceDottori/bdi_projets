#!/gpfsgaia/projets/salome/logiciels/salome/V9_8_0_211215/Salome-V9_8_0-ga/prerequisites/Python-365/bin/python3


# -*- coding: utf-8 -*-
# =============================================================================
#  Script to read already computed cases, useful to provide other variables
#  of interest than the ones initially output without need to re run the
#   the simulation 
# 
#   this script is based on results generated with Case_3D_4_f_1 script
#     
#
# Script to establish detailed output for wall heat fluxes (rad and conv)
# =============================================================================

import sys
import os
import matplotlib

def getRootDir():
    root_dir=os.path.join(os.getcwd(),'../')
    root_dir='/scratch/d54380/PSPP/L1.01d_PIRT_3D'
    return root_dir

# =============================================================================
# Define _exec function used by OT/Persalys for g function def
# =============================================================================

def _exec(hexMeshSize,Inlet_Z_percent,Inlet_Y_percent,Outlet_Z_percent,Outlet_Y_percent,Room_surface,Room_ratio,Room_H,Renewal_Rate,Inlet_Speed,Hl_density,Hl_W_per_Cab,Cabinet_H,Cab_Em_Per,Cab_X_percent,Cab_Y_percent,Tsupply,Tadj,Wall_f_integral,Wall_f_add_on,turbModel_index,DeltaTCab):

    # =============================================================================
    # Define case environment : to be done within _exec for YACS py compatibility
    # =============================================================================
    root_dir=getRootDir()
    lib_path=os.path.join(root_dir,'py_f_code')
    if lib_path not in sys.path:
        sys.path.insert(0, lib_path)

    #import from main py_f code 
    from Case_3D_4_f_1 import env
    matplotlib.use('agg')

    
    dict_env=env()
    cs_bin_path=dict_env["cs_bin_path"]
    cs_py_path=dict_env["cs_py_path"]
    case_path=dict_env["case_path"]
    
    # =============================================================================
    # saturne_OT python lib to be added to python Path
    # =============================================================================
    lib_path=dict_env["saturne_OT"]
    if lib_path not in sys.path:
        sys.path.insert(0, lib_path)
        
    from saturne_OT.base import ToolBox as tb
    from saturne_OT.base.CsProfileMean import Profile
    from saturne_OT.base.CsProfileMean import HistogramBatch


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
                 } 

    check_run_id=tb.checkSuccessfullRun(case_path=case_path,
                                        file_basename=dict_env["sucessfull_run"], 
                                        **dict_inputs)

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

    if check_run_id==None:
        print('only alread computed _exec function can read')
        #let function crash, persalys does not allow None return
    else:
        u_param_file=os.path.join(case_path,'RESU',check_run_id,'uncertain_parameters.csv')
        if not(os.path.isfile(u_param_file)):
            tb.dumpFinishComputation(case_path=case_path,
                                     run_id=check_run_id,
                                     dict_inputs=dict_inputs,
                                     file_basename=os.path.join('RESU',check_run_id,'uncertain_parameters.csv'))
            


    run_id=check_run_id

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

    #retrieve mean profiles
    profile_path=os.path.join(case_path,
                              'RESU',
                              run_id,
                              'profiles/T_vertical_profile')
    profile_T_Room_Vert=Profile(profile_path)
    profile_T_Room_Vert.read_profil_setup() 
    profile_T_Room_Vert.read_csv_results()
    profile_T_Room_Vert.plot_graph(time_index=-1)
    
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
    
    
    if check_run_id!=None:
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

    #perform post processing on wall balances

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
    T_3D_Outlet=results_3d_o_b[1]

    Heatloads=Room_surface*Hl_density
    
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

    P_HVAC_3D=results_3d_o_b[2]*1017.24*(Tsupply-T_3D_Outlet)
    
    P_emitter_Cv_3D=results_3d_w_b[25]
    P_emitter_Rad_3D=results_3d_w_b[26]
    P_enveloppeExtCv_3D=results_3d_w_b[27]
    P_enveloppeExtRad_3D=results_3d_w_b[28]


    n_run_id=int(run_id.split('_')[-1])

    v00_PwallVertCv_3D=P_Wall_VertCv_3D
    v01_PwallVertRad_3D=P_Wall_VertRad_3D
    v02_PwallVertCv_0D=P_Walls_VertCv_0D
    v03_PwallVertRad_0D=P_Walls_VertRad_0D
    v04_PwallCeilingCv_3D=P_wall_CeilingCv_3D
    v05_PwallCeilingRad_3D=P_wall_CeilingRad_3D
    v06_PwallCeilingCv_0D=P_Walls_CeilingCv_0D
    v07_PwallCeilingRad_0D=P_Walls_CeilingRad_0D
    v08_PwallGroundCv_3D=P_wall_GroundCv_3D
    v09_PwallGroundRad_3D=P_wall_GroundRad_3D
    v10_PwallGroundCv_0D=P_Walls_GroundCv_0D
    v11_PwallGroundRad_0D=P_Walls_GroundRad_0D
    v12_P_HVAC_3D=P_HVAC_3D
    v13_P_HVAC_0D=P_HVAC_0D
    v14_PwallCv_3D=P_Walls_cv_3D
    v15_PwallRad_3D=P_Walls_rad_3D
    v16_PwallCv_0D=P_Walls_conv_0D
    v17_PwallRad_0D=P_Walls_rad_0D
    v18_PwallTot_3D=v14_PwallCv_3D+v15_PwallRad_3D
    v19_PwallTot_0D=v16_PwallCv_0D+v17_PwallRad_0D
    v20_PemittersCv_3D=P_emitter_Cv_3D
    v21_PemittersRad_3D=P_emitter_Rad_3D
    v22_PemittersCv_0D=P_Emitter_Cv_0D
    v23_PemittersRad_0D=P_Emitter_Rad_0D
    
    v24_PwallNormVertCv_3D=P_Wall_VertCv_3D/Heatloads
    v25_PwallNormVertRad_3D=P_Wall_VertRad_3D/Heatloads
    v26_PwallNormVertCv_0D=P_Walls_VertCv_0D/Heatloads
    v27_PwallNormVertRad_0D=P_Walls_VertRad_0D/Heatloads
    v28_PwallNormCeilingCv_3D=P_wall_CeilingCv_3D/Heatloads
    v29_PwallNormCeilingRad_3D=P_wall_CeilingRad_3D/Heatloads
    v30_PwallNormCeilingCv_0D=P_Walls_CeilingCv_0D/Heatloads
    v31_PwallNormCeilingRad_0D=P_Walls_CeilingRad_0D/Heatloads
    v32_PwallNormGroundCv_3D=P_wall_GroundCv_3D/Heatloads
    v33_PwallNormGroundRad_3D=P_wall_GroundRad_3D/Heatloads
    v34_PwallNormGroundCv_0D=P_Walls_GroundCv_0D/Heatloads
    v35_PwallNormGroundRad_0D=P_Walls_GroundRad_0D/Heatloads
    v36_PNorm_HVAC_3D=P_HVAC_3D/Heatloads
    v37_PNorm_HVAC_0D=P_HVAC_0D/Heatloads
    v38_PwallNormCv_3D=P_Walls_cv_3D/Heatloads
    v39_PwallNormRad_3D=P_Walls_rad_3D/Heatloads
    v40_PwallNormCv_0D=P_Walls_conv_0D/Heatloads
    v41_PwallNormRad_0D=P_Walls_rad_0D/Heatloads
    v42_PwallNormTot_3D=(v14_PwallCv_3D+v15_PwallRad_3D)/Heatloads
    v43_PwallNormTot_0D=(v16_PwallCv_0D+v17_PwallRad_0D)/Heatloads
    v44_PemittersNormCv_3D=P_emitter_Cv_3D/Heatloads
    v45_PemittersNormRad_3D=P_emitter_Rad_3D/Heatloads
    v46_PemittersNormCv_0D=P_Emitter_Cv_0D/Heatloads
    v47_PemittersNormRad_0D=P_Emitter_Rad_0D/Heatloads

    v48_T_0D=T_air_0D
    v49_T_3D_mean=results_3d_v_b[9]
    v50_T_3D_Outlet=T_3D_Outlet
    
    v51_T0D_H=profile_T_Room_Vert.getProfileDirValue(-1,v48_T_0D)
    if len(v51_T0D_H)==1:
        v51_T0D_H=v51_T0D_H[0]
    else:
        v51_T0D_H=-1.0
    
    v52_T3D_mean_H=profile_T_Room_Vert.getProfileDirValue(-1,v49_T_3D_mean)
    if len(v52_T3D_mean_H)==1:
        v52_T3D_mean_H=v52_T3D_mean_H[0]
    else:
        v52_T3D_mean_H=-1.0

    v53_T3D_outlet_H=profile_T_Room_Vert.getProfileDirValue(-1,v50_T_3D_Outlet)
    if len(v53_T3D_outlet_H)==1:
        v53_T3D_outlet_H=v53_T3D_outlet_H[0]
    else:
        v53_T3D_outlet_H=-1.0

    v54_3D_cvg=abs(results_3d_u_b[1]/Heatloads)
    # discard successful run but not converged (notably due to divergence stop)
    if v54_3D_cvg>0.02:
        v54_3D_cvg=float('nan')
    v55_n_run_id=n_run_id

    #dump some results in csv file for LaTeX report generation

    dumpPathResult=os.path.join(case_path,'RESU',run_id,'PersalysOutput')
    fileResult=os.path.join(dumpPathResult,'variables_output_r0.csv')

    try:
        os.makedirs(dumpPathResult)
    except:
        pass

    dict_results={}
    dict_results["v48_T_0D"]=v48_T_0D
    dict_results["v36_PNorm_HVAC_3D"]=v36_PNorm_HVAC_3D
    dict_results["v38_PwallNormCv_3D"]=v38_PwallNormCv_3D
    dict_results["v39_PwallNormRad_3D"]=v39_PwallNormRad_3D
    dict_results["v37_PNorm_HVAC_0D"]=v37_PNorm_HVAC_0D
    dict_results["v40_PwallNormCv_0D"]=v40_PwallNormCv_0D
    dict_results["v41_PwallNormRad_0D"]=v41_PwallNormRad_0D
    with open(fileResult,'w') as f:
        line=''
        header=''
        for elt in dict_results.items():
            header+='%s,'%(str(elt[0]))
            line+='%f,'%(elt[1])

        f.write(header.rstrip(',')+'\n')
        f.write(line.rstrip(',')+'\n')





    return v00_PwallVertCv_3D, v01_PwallVertRad_3D, v02_PwallVertCv_0D, v03_PwallVertRad_0D, v04_PwallCeilingCv_3D,v05_PwallCeilingRad_3D,v06_PwallCeilingCv_0D,v07_PwallCeilingRad_0D,v08_PwallGroundCv_3D,v09_PwallGroundRad_3D,v10_PwallGroundCv_0D,v11_PwallGroundRad_0D,v12_P_HVAC_3D,v13_P_HVAC_0D,v14_PwallCv_3D,v15_PwallRad_3D,v16_PwallCv_0D,v17_PwallRad_0D,v18_PwallTot_3D,v19_PwallTot_0D,v20_PemittersCv_3D,v21_PemittersRad_3D,v22_PemittersCv_0D,v23_PemittersRad_0D,v24_PwallNormVertCv_3D,v25_PwallNormVertRad_3D,v26_PwallNormVertCv_0D,v27_PwallNormVertRad_0D,v28_PwallNormCeilingCv_3D,v29_PwallNormCeilingRad_3D,v30_PwallNormCeilingCv_0D,v31_PwallNormCeilingRad_0D,v32_PwallNormGroundCv_3D,v33_PwallNormGroundRad_3D,v34_PwallNormGroundCv_0D,v35_PwallNormGroundRad_0D,v36_PNorm_HVAC_3D,v37_PNorm_HVAC_0D,v38_PwallNormCv_3D,v39_PwallNormRad_3D,v40_PwallNormCv_0D,v41_PwallNormRad_0D,v42_PwallNormTot_3D,v43_PwallNormTot_0D,v44_PemittersNormCv_3D,v45_PemittersNormRad_3D,v46_PemittersNormCv_0D,v47_PemittersNormRad_0D,v48_T_0D,v49_T_3D_mean,v50_T_3D_Outlet,v51_T0D_H,v52_T3D_mean_H,v53_T3D_outlet_H,v54_3D_cvg,v55_n_run_id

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
                 'Hl_density':121,
                 'Hl_W_per_Cab':1000,
                 'Cabinet_H':2.0,
                 'Cab_Em_Per':0.5,
                 'Cab_X_percent':0.5,
                 'Cab_Y_percent':0.5,
                 'Tsupply':16.0,
                 'Tadj':20.0,
                 'Wall_f_integral':1,
                 'Wall_f_add_on':1.0,
                 'turbModel_index':3,
                 'DeltaTCab':20.0
                 } 

    y=_exec(**dict_inputs)
    print('v00_PwallVertCv_3D : %f'%(y[0]))
    print('v01_PwallVertRad_3D: %f'%(y[1]))
    print('v02_PwallVertCv_0D: %f'%(y[2]))
    print('v03_PwallVertRad_0D: %f'%(y[3]))
    print('v04_PwallCeilingCv_3D: %f'%(y[4]))
    print('v05_PwallCeilingRad_3D: %f'%(y[5]))
    print('v06_PwallCeilingCv_0D: %f'%(y[6]))
    print('v07_PwallCeilingRad_0D: %f'%(y[7]))
    print('v08_PwallGroundCv_3D: %f'%(y[8]))
    print('v09_PwallGroundRad_3D: %f'%(y[9]))
    print('v10_PwallGroundCv_0D: %f'%(y[10]))
    print('v11_PwallGroundRad_0D: %f'%(y[11]))
    print('v12_P_HVAC_3D: %f'%(y[12]))
    print('v13_P_HVAC_0D: %f'%(y[13]))
    print('v14_PwallCv_3D: %f'%(y[14]))
    print('v15_PwallRad_3D: %f'%(y[15]))
    print('v16_PwallCv_0D: %f'%(y[16]))
    print('v17_PwallRad_0D: %f'%(y[17]))
    print('v18_PwallTot_3D: %f'%(y[18]))
    print('v19_PwallTot_0D: %f'%(y[19]))
    print('v20_PemittersCv_3D: %f'%(y[20]))
    print('v21_PemittersRad_3D: %f'%(y[21]))
    print('v22_PemittersCv_0D: %f'%(y[22]))
    print('v23_PemittersRad_0D: %f'%(y[23]))
    print('v24_PwallNormVertCv_3D: %f'%(y[24]))
    print('v25_PwallNormVertRad_3D: %f'%(y[25]))
    print('v26_PwallNormVertCv_0D: %f'%(y[26]))
    print('v27_PwallNormVertRad_0D: %f'%(y[27]))
    print('v28_PwallNormCeilingCv_3D: %f'%(y[28]))
    print('v29_PwallNormCeilingRad_3D: %f'%(y[29]))
    print('v30_PwallNormCeilingCv_0D: %f'%(y[30]))
    print('v31_PwallNormCeilingRad_0D: %f'%(y[31]))
    print('v32_PwallNormGroundCv_3D: %f'%(y[32]))
    print('v33_PwallNormGroundRad_3D: %f'%(y[33]))
    print('v34_PwallNormGroundCv_0D: %f'%(y[34]))
    print('v35_PwallNormGroundRad_0D: %f'%(y[35]))
    print('v36_PNorm_HVAC_3D: %f'%(y[36]))
    print('v37_PNorm_HVAC_0D: %f'%(y[37]))
    print('v38_PwallNormCv_3D: %f'%(y[38]))
    print('v39_PwallNormRad_3D: %f'%(y[39]))
    print('v40_PwallNormCv_0D: %f'%(y[40]))
    print('v41_PwallNormRad_0D: %f'%(y[41]))
    print('v42_PwallNormTot_3D: %f'%(y[42]))
    print('v43_PwallNormTot_0D: %f'%(y[43]))
    print('v44_PemittersNormCv_3D: %f'%(y[44]))
    print('v45_PemittersNormRad_3D: %f'%(y[45]))
    print('v46_PemittersNormCv_0D: %f'%(y[46]))
    print('v47_PemittersNormRad_0D: %f'%(y[47]))
    print('v48_T_0D: %f'%(y[48]))
    print('v49_T_3D_mean: %f'%(y[49]))
    print('v50_T_3D_Outlet: %f'%(y[50]))
    print('v51_T0D_H: %f'%(y[51]))
    print('v52_T3D_mean_H: %f'%(y[52]))
    print('v53_T3D_outlet_H: %f'%(y[53]))
    print('v54_3D_cvg: %f'%(y[54]))
    print('v55_n_run_id: %f'%(y[55]))
