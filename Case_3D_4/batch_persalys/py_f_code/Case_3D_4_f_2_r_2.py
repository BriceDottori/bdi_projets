#!/gpfsgaia/projets/salome/logiciels/salome/V9_8_0_211215/Salome-V9_8_0-ga/prerequisites/Python-365/bin/python3


# -*- coding: utf-8 -*-
# =============================================================================
#  Script to read already computed cases, useful to provide other variables
#  of interest than the ones initially output without need to re run the
#   the simulation 
#
#   this script is based on results generated with Case_3D_4_f_2 script

# Script to compute dimensioless number usefull for dimensional analysis 
#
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

def _exec(hexMeshSize,Inlet_Z_percent,Inlet_Y_percent,Outlet_Z_percent,Outlet_Y_percent,Room_surface,Room_ratio,Room_H,Renewal_Rate,Inlet_Speed,Hl_density,Hl_W_per_Cab,Cabinet_H,Cab_Em_Per,Cab_X_percent,Cab_Y_percent,Tsupply,Tadj,Wall_f_integral,Wall_f_add_on,turbModel_index,ksiCab):

    # =============================================================================
    # Define case environment : to be done within _exec for YACS py compatibility
    # =============================================================================
    root_dir=getRootDir()
    lib_path=os.path.join(root_dir,'py_f_code')
    if lib_path not in sys.path:
        sys.path.insert(0, lib_path)

    #import from main py_f code 
    from Case_3D_4_f_2 import env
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
                 'ksiCab':ksiCab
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
    T_air_p_3d=profile_T_Room_Vert.getProfileValues(-1)
    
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

    #compute room properties
    Room_W=(Room_surface/Room_ratio)**(1.0/2.0)
    Room_W=round(Room_W,ndigits=2)
    Room_L=Room_W*Room_ratio
    Room_L=round(Room_L,ndigits=2)
    Room_vol=Room_surface*Room_H
    Qsupply=Room_vol*Renewal_Rate/3600.0
    Heatloads=Room_surface*Hl_density
    n_emitters=Heatloads/Hl_W_per_Cab
    Cab_L=0.8
    Emit_S=Cab_L*0.7*Cabinet_H*0.1*n_emitters
    ksi_cab=1.0
    
    #physical properties (for dimensionless number computation) 
    prop_lambda_air = 0.0271
    prop_mu_air=1.85*1e-5
    prop_g=9.81
    prop_cp_air=1017.24
    prop_rho_air=1.29*273.15/(273.15+Tsupply)
    prop_nu_air=prop_mu_air/prop_rho_air
    prop_alpha_air=prop_lambda_air/(prop_rho_air*prop_cp_air)
    i00_DeltaT_sa=Tadj-Tsupply
    Inlet_S=(Qsupply/Inlet_Speed)
    Inlet_a=Inlet_S**0.5
    i01_Ds=4*Inlet_S/(4*Inlet_a)
    i02_Beta=1.0/(273.15+Tsupply)

    Vel_Emitter=((2.0*Heatloads/2.0*9.81*Cabinet_H)/(ksi_cab*prop_rho_air*prop_cp_air*Emit_S*1.0/i02_Beta))**(1.0/3.0)
    QmEmitter_0D=Emit_S*prop_rho_air*Vel_Emitter
    i03_deltaTref=Heatloads/2.0/(QmEmitter_0D*prop_cp_air)

    pi00_Pr=prop_nu_air/prop_alpha_air
    pi01_Re=Inlet_Speed*i01_Ds/prop_nu_air
    pi02_Ri=prop_g*i02_Beta*i03_deltaTref*Cabinet_H/Inlet_Speed**2.0
    pi03_HeatLoadsNorm=Heatloads/Hl_W_per_Cab
    pi04_DeltaTStratifNorm=(T_air_p_3d["mean_f"][9]-T_air_p_3d["mean_f"][0])/i03_deltaTref
    pi05_HInletNorm=Room_H*Inlet_Z_percent #to be improved
    pi06_DsNorm=i01_Ds/Cabinet_H
    pi07_DeltaTsupplyAdjNorm=i00_DeltaT_sa/i03_deltaTref

    v00_deltaTstrat=pi04_DeltaTStratifNorm*i03_deltaTref
    
    v01_3D_cvg=abs(results_3d_u_b[1]/Heatloads)
    # discard successful run but not converged (notably due to divergence stop)
    if v01_3D_cvg>0.02:
        v01_3D_cvg=float('nan')
    v02_n_run_id=n_run_id

    return i00_DeltaT_sa,i01_Ds,i02_Beta,i03_deltaTref,pi00_Pr,pi01_Re,pi02_Ri,pi03_HeatLoadsNorm,pi04_DeltaTStratifNorm,pi05_HInletNorm,pi06_DsNorm,pi07_DeltaTsupplyAdjNorm,v00_deltaTstrat,v01_3D_cvg,v02_n_run_id

