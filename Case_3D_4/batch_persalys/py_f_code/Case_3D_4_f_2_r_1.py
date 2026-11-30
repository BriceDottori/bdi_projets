#!/gpfsgaia/projets/salome/logiciels/salome/V9_8_0_211215/Salome-V9_8_0-ga/prerequisites/Python-365/bin/python3


# -*- coding: utf-8 -*-
# =============================================================================
#  Script to read already computed cases, useful to provide other variables
#  of interest than the ones initially output without need to re run the
#   the simulation 
#
#   this script is based on results generated with Case_3D_4_f_2 script
#
# Script to establish detailed output for mean temperature distribution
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
        #sys.exit(1)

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
    profile_T_Room_Vert.dumpHistogramsPlt(-1)
    T_air_p_3d=profile_T_Room_Vert.getProfileValues(-1)



    #retrieve histogram from balances
    histogram_f=os.path.join(case_path,'RESU',run_id,
            'monitoring/histograms/volumes',
            'Room_air.csv')
    Histogram_Room_Air=HistogramBatch(histogram_f,field='temperature')
    Histogram_Room_Air.dumpHistogramPlt(-1)

    histogram_f=os.path.join(case_path,'RESU',run_id,
            'monitoring/histograms/volumes',
            'ElecCab_Inlet.csv')
    Histogram_ElecCab_Inlet=HistogramBatch(histogram_f,field='temperature')
    Histogram_ElecCab_Inlet.dumpHistogramPlt(-1)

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

    v00_T_3D_mean=results_3d_v_b[9]
    v01_T_0D=T_air_0D
    v02_T_3D_Outlet=T_3D_Outlet

    v03_T_pVert_00=T_air_p_3d["mean_f"][0]
    v04_T_pVert_01=T_air_p_3d["mean_f"][1]
    v05_T_pVert_02=T_air_p_3d["mean_f"][2]
    v06_T_pVert_03=T_air_p_3d["mean_f"][3]
    v07_T_pVert_04=T_air_p_3d["mean_f"][4]
    v08_T_pVert_05=T_air_p_3d["mean_f"][5]
    v09_T_pVert_06=T_air_p_3d["mean_f"][6]
    v10_T_pVert_07=T_air_p_3d["mean_f"][7]
    v11_T_pVert_08=T_air_p_3d["mean_f"][8]
    v12_T_pVert_09=T_air_p_3d["mean_f"][9]

    v13_T_1m_3D=profile_T_Room_Vert.getFieldValueDir(-1,1.0)
    v14_T_InletCab_3D=results_3d_v_b[5]
    v15_T_OutletCab_3D=results_3d_v_b[7]

    #compute DT ref and T_0D_glob values
    Room_vol=Room_surface*Room_H
    
    #compute room L (same as input var for CS case notebook var)
    Room_W=(Room_surface/Room_ratio)**(1.0/2.0)
    Room_W=round(Room_W,ndigits=2)
    Room_L=Room_W*Room_ratio
    Room_L=round(Room_L,ndigits=2)

    
    Qsupply=Room_vol*Renewal_Rate/3600.0
    Air_rho=1.29*273.15/(273.15+Tsupply)
    Qm_supply=Qsupply*Air_rho
    Air_cp=1017.24
    n_emitters=Heatloads/Hl_W_per_Cab
    Cab_L=0.8
    Emit_S=Cab_L*0.7*Cabinet_H*0.1*n_emitters
    Beta=1.0/(273.15+Tsupply)
    ksi_cab=ksiCab
    ksi_cab=1.0
    Vel_Emitter=((2.0*Heatloads/2.0*9.81*Cabinet_H)/(ksi_cab*Air_rho*Air_cp*Emit_S*1.0/Beta))**(1.0/3.0)
    QmEmitter_0D=Emit_S*Air_rho*Vel_Emitter
    deltaT=Heatloads/2.0/(QmEmitter_0D*1017)

    KS_walls=[((1/9.1+0.2/2.3+1/9.1)**(-1))*Room_L*Room_H*2.0,
              ((1/9.1+0.2/2.3+1/9.1)**(-1))*Room_W*Room_H*2.0,
              ((1/11.1+0.2/2.3+1/11.1)**(-1))*Room_L*Room_W,
              ((1/5.6+0.2/2.3+1/5.6)**(-1))*Room_L*Room_W]

    T_0D_glob=(Qm_supply*Air_cp*Tsupply+sum(KS_walls)*Tadj+Heatloads)/(Qm_supply*Air_cp+sum(KS_walls)) 

              

    v16_DT_refStrat=v12_T_pVert_09-v03_T_pVert_00
    v16_DT_refStrat=deltaT
    v17_Tn_0D=(v01_T_0D-v00_T_3D_mean)/v16_DT_refStrat
    v18_Tn_3D_Outlet=(v02_T_3D_Outlet-v00_T_3D_mean)/v16_DT_refStrat
    v19_Tn_3D_Ground=(v03_T_pVert_00-v00_T_3D_mean)/v16_DT_refStrat
    v20_Tn_3D_Ceiling=(v12_T_pVert_09-v00_T_3D_mean)/v16_DT_refStrat
    v21_Tn_3D_InletCab=(v14_T_InletCab_3D-v00_T_3D_mean)/v16_DT_refStrat
    v22_Tn_3D_1m=(v13_T_1m_3D-v00_T_3D_mean)/v16_DT_refStrat

    v23_T0D_H=profile_T_Room_Vert.getProfileDirValue(-1,v01_T_0D)
    if len(v23_T0D_H)==1:
        v23_T0D_H=v23_T0D_H[0]
    else:
        v23_T0D_H=0.0

    v24_T_3D_mean_H=profile_T_Room_Vert.getProfileDirValue(-1,v00_T_3D_mean)
    if len(v24_T_3D_mean_H)==1:
        v24_T_3D_mean_H=v24_T_3D_mean_H[0]
    else:
        v24_T_3D_mean_H=0.0

    v25_T_3D_Outlet_H=profile_T_Room_Vert.getProfileDirValue(-1,v02_T_3D_Outlet)
    if len(v25_T_3D_Outlet_H)==1:
        v25_T_3D_Outlet_H=v25_T_3D_Outlet_H[0]
    else:
        v25_T_3D_Outlet_H=0.0

    v26_T0D_Hn=v23_T0D_H/Room_H
    v27_T_3D_mean_Hn=v24_T_3D_mean_H/Room_H
    v28_T_3D_Outlet_Hn=v25_T_3D_Outlet_H/Room_H

    v29_PNorm_HVAC_3D=P_HVAC_3D/Heatloads
    v30_PNorm_HVAC_0D=P_HVAC_0D/Heatloads

    v31_T_emitters_3D=results_3d_v_b[1]
    v32_T_emitters_0D=T_emitter_0D
    v33_T_enveloppe_3D=results_3d_v_b[3]
    v34_T_enveloppe_0D=T_enveloppe_0D
    v35_DeltaTStratif=v12_T_pVert_09-v03_T_pVert_00
    v36_DeltaTStratifNorm=v35_DeltaTStratif/v16_DT_refStrat
    v37_DeltaTCab=v15_T_OutletCab_3D-v14_T_InletCab_3D
    v38_DeltaTCabNorm=v37_DeltaTCab/v16_DT_refStrat

    v39_T_0D_glob=T_0D_glob
    v40_T_0D_globNorm=(v39_T_0D_glob-v00_T_3D_mean)/v16_DT_refStrat

    v41_3D_cvg=abs(results_3d_u_b[1]/Heatloads)
    # discard successful run but not converged (notably due to divergence stop)
    if v41_3D_cvg>0.02:
        v41_3D_cvg=float('nan')
    v42_n_run_id=n_run_id

    return v00_T_3D_mean,v01_T_0D,v02_T_3D_Outlet,v03_T_pVert_00,v04_T_pVert_01,v05_T_pVert_02,v06_T_pVert_03,v07_T_pVert_04,v08_T_pVert_05,v09_T_pVert_06,v10_T_pVert_07,v11_T_pVert_08,v12_T_pVert_09,v13_T_1m_3D,v14_T_InletCab_3D,v15_T_OutletCab_3D,v16_DT_refStrat,v17_Tn_0D,v18_Tn_3D_Outlet,v19_Tn_3D_Ground,v20_Tn_3D_Ceiling,v21_Tn_3D_InletCab,v22_Tn_3D_1m,v23_T0D_H,v24_T_3D_mean_H,v25_T_3D_Outlet_H,v26_T0D_Hn,v27_T_3D_mean_Hn,v28_T_3D_Outlet_Hn,v29_PNorm_HVAC_3D,v30_PNorm_HVAC_0D,v31_T_emitters_3D,v32_T_emitters_0D,v33_T_enveloppe_3D,v34_T_enveloppe_0D,v35_DeltaTStratif,v36_DeltaTStratifNorm,v37_DeltaTCab,v38_DeltaTCabNorm,v39_T_0D_glob,v40_T_0D_globNorm,v41_3D_cvg,v42_n_run_id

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
                 'turbModel_index':3
                 } 

    y=_exec(**dict_inputs)
    print('v00_T_3D_mean: %f'%(y[0]))
    print('v01_T_0D: %f'%(y[1]))
    print('v02_T_3D_Outlet: %f'%(y[2]))
    print('v03_T_pVert_00: %f'%(y[3]))
    print('v04_T_pVert_01: %f'%(y[4]))
    print('v05_T_pVert_02: %f'%(y[5]))
    print('v06_T_pVert_03: %f'%(y[6]))
    print('v07_T_pVert_04: %f'%(y[7]))
    print('v08_T_pVert_05: %f'%(y[8]))
    print('v09_T_pVert_06: %f'%(y[9]))
    print('v10_T_pVert_07: %f'%(y[10]))
    print('v11_T_pVert_08: %f'%(y[11]))
    print('v12_T_pVert_09: %f'%(y[12]))
    print('v13_T_1m_3D: %f'%(y[13]))
    print('v14_T_InletCab_3D: %f'%(y[14]))
    print('v15_T_OutletCab_3D: %f'%(y[15]))
    print('v16_DT_refStrat: %f'%(y[16]))
    print('v17_Tn_0D: %f'%(y[17]))
    print('v18_Tn_3D_Outlet: %f'%(y[18]))
    print('v19_Tn_3D_Ground: %f'%(y[19]))
    print('v20_Tn_3D_Ceiling: %f'%(y[20]))
    print('v21_Tn_3D_InletCab: %f'%(y[21]))
    print('v22_Tn_3D_1m: %f'%(y[22]))
    print('v23_T0D_H: %f'%(y[23]))
    print('v24_T_3D_mean_H: %f'%(y[24]))
    print('v25_T_3D_Outlet_H: %f'%(y[25]))
    print('v26_T0D_Hn: %f'%(y[26]))
    print('v27_T_3D_mean_Hn: %f'%(y[27]))
    print('v28_T_3D_Outlet_Hn: %f'%(y[28]))
    print('v29_PNorm_HVAC_3D: %f'%(y[29]))
    print('v30_PNorm_HVAC_0D: %f'%(y[30]))
    print('v31_T_emitters_3D: %f'%(y[31]))
    print('v32_T_emitters_0D: %f'%(y[32]))
    print('v33_T_enveloppe_3D: %f'%(y[33]))
    print('v34_T_enveloppe_0D: %f'%(y[34]))
    print('v35_DeltaTStratif: %f'%(y[35]))
    print('v36_DeltaTStratifNorm: %f'%(y[36]))
    print('v37_DeltaTCab: %f'%(y[37]))
    print('v38_DeltaTCabNorm: %f'%(y[38]))
    print('v39_T_0D_glob: %f'%(y[39]))
    print('v40_T_0D_globNorm: %f'%(y[40]))
    print('v41_3D_cvg: %f'%(y[41]))
    print('v42_n_run_id: %f'%(y[42]))
