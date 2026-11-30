"""CS_transfos_1_TIPPI : local avec transformateurs et une hotte par appareil.

Structure issue de m_Case_3D_4 : mesh(), main_mesh(), paramètres de lancement.
Lancement : <path to salome>/salome shell script.py
"""

import sys
import os
import importlib
import json
import math
from io import StringIO

# Noms des groupes conservés pour le setup et les SRC.
GROUPS = {
    "ROOM": "Room",
    "WALL_SOUTH": "Wall_1_1",
    "WALL_NORTH": "Wall_1_2",
    "WALL_WEST": "Wall_2_1",
    "WALL_EAST": "Wall_2_2",
    "CEILING": "Wall_Ceiling",
    "FLOOR": "Wall_Floor",
    "INLET": "Room_Inlet",
    "OUTLET": "Room_Outlet",
    "EQUIPMENT":"ElecCab"
}

# 1. Paramètres et initialisation SALOME
def mesh(dumpPath,
        **kwargs):  

    # Paramètres du modèle, transmis aussi par le futur pilote OpenTURNS.
    HexMeshSizeAir=float(kwargs["HexMeshSizeAir"])
    HexMeshSizeWalls=float(kwargs["HexMeshSizeWalls"])
    HexMeshSolidSize=float(kwargs["HexMeshSolidSize"])
    
    Hl_W_per_Cab=float(kwargs["Hl_W_per_Cab"])
    Hl_density=float(kwargs["Hl_density"])
    
    Cabinet_H=float(kwargs["Cabinet_H"])
    Cab_Em_Per=float(kwargs["Cab_Em_Per"])
    Cab_X_percent=float(kwargs["Cab_X_percent"])
    Cab_Y_percent=float(kwargs["Cab_Y_percent"])

    Inlet_Z_percent=float(kwargs["Inlet_Z_percent"])
    Inlet_Y_percent=float(kwargs["Inlet_Y_percent"])
    Outlet_Y_percent=float(kwargs["Outlet_Y_percent"])
    Outlet_Z_percent=float(kwargs["Outlet_Z_percent"])
    Room_H=float(kwargs["Room_H"])
    Room_surface=float(kwargs["Room_surface"])
    Room_ratio=float(kwargs["Room_ratio"])
    Renewal_Rate=float(kwargs["Renewal_Rate"])
    Inlet_Speed=float(kwargs["Inlet_Speed"])
    
    # Reference method: total heatload from density and room floor area.
    Heatloads = Hl_density*Room_surface
    if not math.isfinite(Heatloads) or Heatloads <= 0 or Hl_W_per_Cab <= 0:
        raise ValueError('Heatloads and Hl_W_per_Cab must be positive')
    Nombre_transfos = max(1, int(math.ceil(Heatloads/Hl_W_per_Cab)))
    repartition = kwargs.get('Repartition_heatload', 50.0)
    if isinstance(repartition, str):
        repartition = [float(v) for v in repartition.strip('[]()').split(',')]
    elif isinstance(repartition, (int, float)):
        repartition = [float(repartition)]
    else:
        repartition = [float(v) for v in repartition]
    if Nombre_transfos == 1:
        repartition = [100.0]
    elif Nombre_transfos == 2 and len(repartition) == 1:
        repartition = [repartition[0], 100.0-repartition[0]]
    if (len(repartition) != Nombre_transfos
            or any(not math.isfinite(v) or v < 0.0 or v > 100.0 for v in repartition)
            or abs(sum(repartition)-100.0) > 1.e-8):
        raise ValueError('Repartition_heatload: one percentage per transformer; sum must be 100')
    os.makedirs(dumpPath, exist_ok=True)

    import salome
    salome.salome_init_without_session()

    from salome.geom import geomBuilder
    import salome_user_function.Class_Functions as uCF
    import salome_user_function.Cabinet as uCab
    import salome_user_function.Hood as uHood
    

    importlib.reload(uHood)
    importlib.reload(uCF)
    importlib.reload(uCab)

   
    #Initialize geom builder
    
    geompy = geomBuilder.New()
    O = geompy.MakeVertex(0, 0, 0)
    OY = geompy.MakeVectorDXDYDZ(0, 1, 0)
    OX = geompy.MakeVectorDXDYDZ(1, 0, 0)
    OZ = geompy.MakeVectorDXDYDZ(0, 0, 1)
    
    geompy.addToStudy( O, 'O' )
    geompy.addToStudy( OX, 'OX' )
    geompy.addToStudy( OY, 'OY' )
    geompy.addToStudy( OZ, 'OZ' )
    
    ###
    ### SMESH component
    ###
    
    import SMESH
    from salome.smesh import smeshBuilder
    smesh = smeshBuilder.New()
    
    ##Initialize Classes
    User_Rooms=uCF.Rooms(geompy=geompy,smesh=smesh)
    Boxes_object=uCF.Boxes(geompy=geompy) #Create class storing volume
    Walls_Object=uCF.Walls(geompy=geompy,smesh=smesh)
    Inlet_Object=uCF.Inlets(geompy=geompy)
    Cabinets_model =uCab.Cabinets_model(geompy=geompy,smesh=smesh)
    Hoods_model =uHood.Hoods(geompy=geompy,smesh=smesh)
    
    # 2. Local, bouches de ventilation et murs (méthode Case_3D_4)
    
    Room = User_Rooms.room(name=GROUPS["ROOM"])
    Room_W=(Room_surface/Room_ratio)**(1.0/2.0)
    Room_W=round(Room_W,ndigits=2)
    Room_L=Room_W*Room_ratio
    Room_L=round(Room_L,ndigits=2)
    Room_Volume=Room_L*Room_W*Room_H
    Room.set_dimension(L=Room_L,
                       W=Room_W,
                       H=Room_H,
                       DL=0.0,
                       DW=0.0,
                       DH=0.0)
    
    Room.set_mesh_parameter(type='HEXA',HexMeshLength=HexMeshSizeAir)
    Room.setDumpPath(dumpPath)
    
    #set hvac inlet and outlet

    
    #compute InletSize
    Qv_hvac=Room_Volume*Renewal_Rate/3600.0
    A_inlet=Qv_hvac/Inlet_Speed
    Inlet_W=A_inlet**(0.5)
    Inlet_H=Inlet_W
    Inlet_L=0.4
    
    Inlet_Center_min_Z=Inlet_H/2.0
    Inlet_Center_max_Z=Room_H-Inlet_H/2.0
    Inlet_Center_Z=Inlet_Center_min_Z+(Inlet_Center_max_Z-Inlet_Center_min_Z)*Inlet_Z_percent

    
    Inlet_Center_min_Y=Inlet_W/2.0
    Inlet_Center_max_Y=Room_W-Inlet_W/2.0
    Inlet_Center_Y=Inlet_Center_min_Y+(Inlet_Center_max_Y-Inlet_Center_min_Y)*Inlet_Y_percent

    Inlet=Inlet_Object.inlet(name=GROUPS["INLET"])
    Inlet.set_dimension(Orientation=[-1,0,0],
                        L=Inlet_L,
                        W=Inlet_W,
                        H=Inlet_H,
                        DL=0.0,
                        DW=Inlet_Center_Y-Inlet_W/2.0,
                        DH=Inlet_Center_Z-Inlet_H/2.0,
                        DuctL=Inlet_L)
    
    

    Outlet_L=Inlet_L
    Outlet_W=Inlet_W
    Outlet_H=Inlet_H
    
    Outlet_Center_Z=Inlet_Center_min_Z+(Inlet_Center_max_Z-Inlet_Center_min_Z)*Outlet_Z_percent

    Outlet_Center_Y=Inlet_Center_min_Y+(Inlet_Center_max_Y-Inlet_Center_min_Y)*Outlet_Y_percent
    Outlet=Inlet_Object.inlet(name=GROUPS["OUTLET"])
    Outlet.set_dimension(Orientation=[1,0,0],
                        L=Outlet_L,
                        W=Outlet_W,
                        H=Outlet_H,
                        DL=Room.L,
                        DW=Outlet_Center_Y-Outlet_W/2.0,
                        DH=Outlet_Center_Z-Outlet_H/2.0,
                        DuctL=Outlet_L)
    
    
    
    #Set room surrounding walls
    
    Wall_thickness=0.2
    
    Wall = Walls_Object.wall(name=GROUPS["WALL_SOUTH"])
    Wall.set_dimension(L=Room.L+2*Wall_thickness,
                       W=Wall_thickness,
                       H=Room.H,
                       DL=-Wall_thickness,
                       DW=-Wall_thickness,
                       DH=0.0,
                       Location='External') #Internal for wall to cut the room
    Wall.set_mesh_parameter(type='HEXA',HexMeshLength=HexMeshSizeWalls)
    
    Wall = Walls_Object.wall(name=GROUPS["WALL_NORTH"])
    Wall.set_dimension(L=Room.L+2*Wall_thickness,
                       W=Wall_thickness,
                       H=Room.H,
                       DL=-Wall_thickness,
                       DW=Room.W,
                       DH=0.0,
                       Location='External') #Internal for wall to cut the room
    Wall.set_mesh_parameter(type='HEXA',HexMeshLength=HexMeshSizeWalls)
    
    
    Wall = Walls_Object.wall(name=GROUPS["WALL_WEST"])
    Wall.set_dimension(L=Wall_thickness,
                       W=Room.W,
                       H=Room.H,
                       DL=-Wall_thickness,
                       DW=0.0,
                       DH=0.0,
                       Location='External')
    Wall.add_cut_box_object(Inlet_Object.inlet(name=GROUPS["INLET"]))
    Wall.set_mesh_parameter(type='HEXA',HexMeshLength=HexMeshSizeWalls)
    
    Wall = Walls_Object.wall(name=GROUPS["WALL_EAST"])
    Wall.set_dimension(L=Wall_thickness,
                       W=Room.W,
                       H=Room.H,
                       DL=Room.L,
                       DW=0.0,
                       DH=0.0,
                       Location='External')
    Wall.add_cut_box_object(Inlet_Object.inlet(name=GROUPS["OUTLET"]))
    Wall.set_mesh_parameter(type='HEXA',HexMeshLength=HexMeshSizeWalls)
    
    Wall = Walls_Object.wall(name=GROUPS["CEILING"])
    Wall.set_dimension(L=Room.L+2*Wall_thickness,
                       W=Room.W+2*Wall_thickness,
                       H=Wall_thickness,
                       DL=-Wall_thickness,
                       DW=-Wall_thickness,
                       DH=Room.H,
                       Location='External')
    Wall.set_mesh_parameter(type='HEXA',HexMeshLength=HexMeshSizeWalls)
    
    Wall = Walls_Object.wall(name=GROUPS["FLOOR"])
    Wall.set_dimension(L=Room.L+2*Wall_thickness,
                       W=Room.W+2*Wall_thickness,
                       H=Wall_thickness,
                       DL=-Wall_thickness,
                       DW=-Wall_thickness,
                       DH=-Wall_thickness,
                       Location='External')
    Wall.set_mesh_parameter(type='HEXA',HexMeshLength=HexMeshSizeWalls)
    
    # 3. Implantation des transformateurs et de leurs hottes
    Cabinet_L=2.940
    Cabinet_W=1.690

    # Same interpolation of admissible positions as the reference, for the whole array.
    # A 0.60 m gap keeps the two 0.20 m exterior-air bands disjoint.
    spacing = 0.60
    outer_L = Cabinet_L+2.0*0.06
    outer_W = Cabinet_W+2.0*0.06
    wall_space = max(HexMeshSizeAir+0.06*2.0, 0.20)
    columns_available = int((Room.L-2.0*wall_space+spacing)/(outer_L+spacing))
    rows_available = int((Room.W-2.0*wall_space+spacing)/(outer_W+spacing))
    if columns_available < 1 or rows_available < 1 or Nombre_transfos > columns_available*rows_available:
        raise ValueError('Transformers and clearance do not fit this room; enlarge it or reduce Nombre_transfos')
    columns = min(Nombre_transfos, columns_available)
    rows = int(math.ceil(float(Nombre_transfos)/columns))
    array_L = columns*outer_L+(columns-1)*spacing
    array_W = rows*outer_W+(rows-1)*spacing
    array_X_min = array_L/2.0+wall_space
    array_X_max = Room.L-array_L/2.0-wall_space
    array_Y_min = array_W/2.0+wall_space-0.06
    array_Y_max = Room.W-array_W/2.0-wall_space+0.06
    array_X = array_X_min+(array_X_max-array_X_min)*Cab_X_percent
    array_Y = array_Y_min+(array_Y_max-array_Y_min)*Cab_Y_percent
    if not (0.0 <= Cab_X_percent <= 1.0 and 0.0 <= Cab_Y_percent <= 1.0):
        raise ValueError('Cab_X_percent and Cab_Y_percent must lie in [0, 1]')
    combined_meshes = {key: [] for key in ['Outside', 'Inside', 'Emitter', 'Enveloppe', 'Hood_air']}
    all_equipment_meshes = []
    equipment_cell_count = 0
    for transfo_index in range(1, Nombre_transfos+1):
        row = (transfo_index-1)//columns
        col = (transfo_index-1)%columns
        row_columns = min(columns, Nombre_transfos-row*columns)
        row_L = row_columns*outer_L+(row_columns-1)*spacing
        Cabinet_DL_room = array_X-row_L/2.0+col*(outer_L+spacing)
        Cabinet_DW_room = array_Y-array_W/2.0+row*(outer_W+spacing)
        # Retain the original single-cabinet placement convention.
        Cab_X_center = Cabinet_DL_room+outer_L/2.0
        Cab_Y_center = Cabinet_DW_room+Cabinet_W/2.0
        Cab_L_tot = outer_L
        Cab_W_tot = Cabinet_W
        cabinet_name = 'ElecCab_%d' % transfo_index
        hood_name = 'Hood_%d' % transfo_index
        equipment_dump = os.path.join(dumpPath, 'Transfo_%d' % transfo_index)

        Cabinet_model1= Cabinets_model.cabinet_model(name=cabinet_name)
        Cabinet_model1.set_dimension(L=  Cabinet_L, #Length
                                    W= Cabinet_W,   #Width
                                    H= Cabinet_H,   # Height
                                    Thickness = 0.06,
                                    Emitter_decal_casing_l = (1-Cab_Em_Per)/2.0*Cabinet_L, # Length between emitter and casing,
                                    Emitter_decal_casing_w = (1-Cab_Em_Per)/2.0*Cabinet_W, # Length between emitter and casing,
                                    Emitter_decal_casing_h = (1-Cab_Em_Per)/2.0*Cabinet_H, # Length between emitter and casing,
                                    Emitter_i =3, # number of emitter in axes i,
                                    Emitter_j =1, # number of emitter in axes j,
                                    Emitter_k =1, # number of emitter in axes k,
                                    Emitter_cut = True, #make channel within emitter
                                    Cable_column_l = 0.0, #size of the cable length column, put 0 if not wanted
                                    grid_i = 0, #number of grid to create in axe i between each floor of the cabinet
                                    grid_j = 0, #number of grid to create in axe j between each floor of the cabinet 
                                    grid_l = 0.0,#Dimension of grid to create in axe i between each horizontal plate of the cabinet
                                    grid_w = 0.0, #Dimension of grid to create in axe j between each horizontal plate of the cabinet 
                                    Inlet_pct_l = 0.7, #Inlet ratio 1st dimension (1 : all the length of the cabinet)
                                    Inlet_pct_h = 0.1, #Inlet ratio 2nd dimension (1 : all the length of the cabinet)
                                    Inlet_position = 0, # 0:front , 1:bot
                                    Outlet_pct_l = 0.7, #Outlet ratio 1st dimension (1 : all the length of the cabinet)
                                    Outlet_pct_w = 0.3, #Outlet ratio 2nd dimension (1 : all the length of the cabinet)
                                    Outlet_position = 0) # 0:top , 1:front , 2:right , 3:left, 4:behind
        Cabinet_model1.Create_model()
        Cabinet_model1.setDumpPath(equipment_dump)

        # Réserver le passage de la hotte dans la bande d'air extérieure.
        Cabinet_DH_room = 0.0
        Cabinet_Thickness = 0.06
        Cabinet_Outlet_pct_l = 0.7
        Cabinet_Outlet_pct_w = 0.3
        Hood_L = Cabinet_L * Cabinet_Outlet_pct_l
        Hood_W = Cabinet_W * Cabinet_Outlet_pct_w
        Cabinet_DL_room = Cab_X_center-Cab_L_tot/2.0
        Cabinet_DW_room = Cab_Y_center-Cab_W_tot/2.0
        Hood_DL = Cabinet_DL_room + Cabinet_Thickness + (Cabinet_L-Hood_L)/2.0
        Hood_DW = Cabinet_DW_room + Cabinet_Thickness + (Cabinet_W-Hood_W)/2.0
        Cabinet_Outlet_Z = Cabinet_DH_room + Cabinet_H + 2.0*Cabinet_Thickness
        Cabinet_H_air_out = HexMeshSizeAir

        Hood_outside_air_cut = geompy.MakeBoxDXDYDZ(
            Hood_L + 2.0*Cabinet_Thickness,
            Hood_W + 2.0*Cabinet_Thickness,
            Room.H-Cabinet_Outlet_Z
        )
        geompy.TranslateDXDYDZ(
            Hood_outside_air_cut,
            Hood_DL-Cabinet_Thickness,
            Hood_DW-Cabinet_Thickness,
            Cabinet_Outlet_Z
        )
        geompy.addToStudy(Hood_outside_air_cut, 'Hood_outside_air_cut')
    
        n_cells_inside=3
        # Same spacing formula as Cabinet.Generate_cabinet for its inside-air mesh.
        Cabinet_inside_mesh_size = min(
            (1.0-Cab_Em_Per)/2.0*Cabinet_L,
            (1.0-Cab_Em_Per)/2.0*Cabinet_W,
            (1.0-Cab_Em_Per)/2.0*Cabinet_H
        ) / n_cells_inside
        Cabinet_outside_mesh = 0.10
        Cabinet_outside_thickness = 0.20
        Cabinet_n_cells_outside = Cabinet_outside_thickness / Cabinet_outside_mesh

        # Use the same exterior-air mesh as the cabinet around the hood steel.
        # This filled box is fused to the cabinet's exterior-air envelope; the
        # hood footprint is then removed by outside_air_cut_shapes below.
        # Its copy in Boxes_object also removes this region from Room.med.
        # Align the rear edge with the room outlet edge: two nearly coincident
        # partition planes otherwise create a 1.7 mm air slice across the room.
        Hood_outside_air_DW = Hood_DW-Cabinet_Thickness-Cabinet_outside_thickness
        Hood_outside_air_Y_max = Hood_DW+Hood_W+Cabinet_Thickness+Cabinet_outside_thickness
        if abs(Hood_outside_air_Y_max-(Outlet.DW+Outlet.W)) < 0.01:
            Hood_outside_air_Y_max = Outlet.DW+Outlet.W
        Hood_outside_air_box = Boxes_object.box(name=hood_name+'_outside_air')
        Hood_outside_air_box.set_dimension(
            L=Hood_L+2.0*(Cabinet_Thickness+Cabinet_outside_thickness),
            W=Hood_outside_air_Y_max-Hood_outside_air_DW,
            H=Room.H-Cabinet_Outlet_Z,
            DL=Hood_DL-Cabinet_Thickness-Cabinet_outside_thickness,
            DW=Hood_outside_air_DW,
            DH=Cabinet_Outlet_Z,
            Cut=True)
        Hood_outside_air_extension = geompy.MakeBoxDXDYDZ(
            Hood_outside_air_box.L,
            Hood_outside_air_box.W,
            Hood_outside_air_box.H)
        geompy.TranslateDXDYDZ(
            Hood_outside_air_extension,
            Hood_outside_air_box.DL,
            Hood_outside_air_box.DW,
            Hood_outside_air_box.DH)
        geompy.addToStudy(Hood_outside_air_extension, 'Hood_outside_air_extension')
    
        Cabinet_model1.Generate_cabinet(DL_room = Cab_X_center-Cab_L_tot/2.0,
                            DW_room = Cab_Y_center-Cab_W_tot/2.0,
                            DH_room = 0.0,
                            n_cabinet = 1,
                            Distance_var = 0.0, # DIstance between each cabinet
                            btb = False,
                            angle = 0, # rotation angle
                            Solid_mesh = HexMeshSolidSize, # Mesh solid size  : put 0 to not mesh solid part
                            n_cells_inside = n_cells_inside, # number of cells between Emitter and casing
                            n_cells_outside = Cabinet_n_cells_outside, # conserve une bande geometrique de 0.20 m
                            Outside_mesh = Cabinet_outside_mesh,
                            H_air_out = Cabinet_H_air_out,
                            other_boxes = Boxes_object,
                            outside_air_cut_shapes=[Hood_outside_air_cut],
                            outside_air_extension_shapes=[Hood_outside_air_extension])

        # Preserve historical generic groups used by setup/SRC and add numbered selections.
        CabinetMeshes = Cabinet_model1.getMeshes()
        for mesh_object in CabinetMeshes.Meshes:
            for mesh_group in list(mesh_object.GetGroups()):
                if mesh_group.GetName().startswith(cabinet_name+'_'):
                    common_name = 'ElecCab'+mesh_group.GetName()[len(cabinet_name):]
                    if common_name not in {g.GetName() for g in mesh_object.GetGroups()}:
                        alias = mesh_object.CreateEmptyGroup(mesh_group.GetType(), common_name)
                        alias.Add(mesh_group.GetIDs())
            for original_name, suffix in [('Emitter_solid', 'Emitter_solid'),
                                          ('Air_inside_volume', 'Air_inside_volume'),
                                          ('Air_outside_enveloppe_faces', 'metal_local_face')]:
                original = next((g for g in mesh_object.GetGroups() if g.GetName() == original_name), None)
                if original is not None:
                    alias = mesh_object.CreateEmptyGroup(original.GetType(), 'Transfo_%d_%s' % (transfo_index, suffix))
                    alias.Add(original.GetIDs())
        # Hotte air + métal, raccordée directement à Outlet_face.
        Hood_protrusion = Inlet_L - Wall_thickness
        Hood_top_Z = Room.H + Wall_thickness + Hood_protrusion
        Hood_DuctL = Hood_top_Z - Cabinet_Outlet_Z
        if Hood_DuctL <= 0.0:
            raise ValueError('The hood outlet must be above the cabinet Outlet_face')

        Hood = Hoods_model.hood(name=hood_name)

        # Match the hood-air inlet grid to the existing cabinet Outlet_face.
        cabinet_inside_mesh = None
        for mesh_name, mesh_object in zip(CabinetMeshes.Names, CabinetMeshes.Meshes):
            if mesh_name == cabinet_name+'_Inside_mesh0':
                cabinet_inside_mesh = mesh_object
                break
        if cabinet_inside_mesh is None:
            raise RuntimeError('ElecCab_Inside_mesh0 was not generated')

        outlet_group = None
        for mesh_group in cabinet_inside_mesh.GetGroups():
            if mesh_group.GetName() == 'Outlet_face':
                outlet_group = mesh_group
                break
        if outlet_group is None:
            raise RuntimeError('Outlet_face is missing from ElecCab_Inside_mesh0')

        interface_nodes = {}
        interface_face_ids = []
        for element_id in outlet_group.GetIDs():
            node_ids = cabinet_inside_mesh.GetElemNodes(element_id)
            xyz = [cabinet_inside_mesh.GetNodeXYZ(node_id) for node_id in node_ids]
            if xyz and all(abs(point[2]-Cabinet_Outlet_Z) < 1.0e-7 for point in xyz):
                interface_face_ids.append(element_id)
                for x, y, _ in xyz:
                    interface_nodes[(x, y)] = (x, y)

        def merge_close_coordinates(values, tolerance=1.0e-7):
            merged = []
            for value in sorted(values):
                if not merged or abs(value-merged[-1]) > tolerance:
                    merged.append(value)
            return merged

        Hood_interface_X_nodes = merge_close_coordinates(
            x for x, _ in interface_nodes
        )
        Hood_interface_Y_nodes = merge_close_coordinates(
            y for _, y in interface_nodes
        )
        if len(Hood_interface_X_nodes) < 2 or len(Hood_interface_Y_nodes) < 2:
            raise RuntimeError('Could not read the cabinet Outlet_face node grid')
        expected_outlet_faces = ((len(Hood_interface_X_nodes)-1) *
                                 (len(Hood_interface_Y_nodes)-1))
        if len(interface_face_ids) != expected_outlet_faces:
            raise RuntimeError(
                'Outlet_face is not a complete Cartesian interface grid '
                '(%d faces found, %d expected)' %
                (len(interface_face_ids), expected_outlet_faces)
            )

        Hood_Thickness = Cabinet_Thickness
        Hood.set_dimension(Outlet_L=Hood_L,
                           Outlet_W=Hood_W,
                           Outlet_DL=Hood_DL,
                           Outlet_DW=Hood_DW,
                           Outlet_DH=Cabinet_Outlet_Z,
                           Thickness=Hood_Thickness,
                           H1=Hood_DuctL,
                           H2=Hood_DuctL,
                           Hood_L=Hood_L,
                           Hood_W=Hood_W,
                           Duct_angle=0.0,
                           Exhaust_hood_test=3,
                           other_boxes=Boxes_object,
                           Room_H=Room.H,
                           Wall_thickness=Wall_thickness,
                           Interface_mesh_size=Cabinet_inside_mesh_size,
                           Solid_mesh_size=HexMeshSolidSize,
                           Interface_X_nodes=Hood_interface_X_nodes,
                           Interface_Y_nodes=Hood_interface_Y_nodes)
        Hood.setDumpPath(equipment_dump)
        Hood.Generate()

        for mesh_object, mesh_name in Hood.get_mesh_objects():
            for mesh_group in list(mesh_object.GetGroups()):
                if mesh_group.GetName().startswith(hood_name+'_'):
                    common_name = 'Hood'+mesh_group.GetName()[len(hood_name):]
                    alias = mesh_object.CreateEmptyGroup(mesh_group.GetType(), common_name)
                    alias.Add(mesh_group.GetIDs())
                    if common_name == 'Hood_solid_local_face':
                        alias = mesh_object.CreateEmptyGroup(mesh_group.GetType(), 'Transfo_%d_metal_local_face' % transfo_index)
                        alias.Add(mesh_group.GetIDs())


        # Même assemblage SMESH que pour les murs, groupes de volumes conservés.
        envelope_mesh_index = CabinetMeshes.Names.index(cabinet_name+'_Enveloppe_mesh0')
        envelope_mesh = CabinetMeshes.Meshes[envelope_mesh_index]
        hood_solid_mesh = next(
            mesh_object for mesh_object, mesh_name in Hood.get_mesh_objects()
            if mesh_name.endswith('_solid')
        )
        volumes_before = envelope_mesh.NbVolumes() + hood_solid_mesh.NbVolumes()
        nodes_before = envelope_mesh.NbNodes() + hood_solid_mesh.NbNodes()
        Metal_mesh = smesh.Concatenate(
            [envelope_mesh.GetMesh(), hood_solid_mesh.GetMesh()],
            1, 1, 1.0e-5, False
        )
        smesh.SetName(Metal_mesh.GetMesh(), cabinet_name+'_Enveloppe_mesh0')
        if Metal_mesh.NbVolumes() != volumes_before:
            raise RuntimeError('Concatenating the cabinet and hood changed the cell count')
        merged_nodes = nodes_before-Metal_mesh.NbNodes()
        if merged_nodes <= 0:
            raise RuntimeError('No coincident nodes found at the cabinet/hood metal junction')
        metal_group_names = set(group.GetName() for group in Metal_mesh.GetGroups())
        required_metal_groups = {
            'ElecCab_Enveloppe_solid',
            'Hood_solid_volume',
            'Hood_solid_air_face',
            'Hood_solid_local_face',
            'Hood_solid_wall_face',
            'Hood_solid_ext_face'
        }
        missing_metal_groups = required_metal_groups - metal_group_names
        if missing_metal_groups:
            raise RuntimeError(
                'Missing cabinet/hood metal groups after concatenation: %s' %
                ', '.join(sorted(missing_metal_groups))
            )
        CabinetMeshes.Meshes[envelope_mesh_index] = Metal_mesh
        Hood.use_combined_solid_mesh()
        print('Cabinet/hood metal junction: %d coincident nodes merged' % merged_nodes)

        # Cut the ceiling around the hood metal using a dedicated wall cut box.
        # Only its four lateral faces are exported as Hood_solid_wall_face; the
        # generic all-faces group created by Box.Generate_Geom is deliberately
        # removed so it cannot masquerade as a second interface group.
        Hood_solid_wall_cut = uCF.Boxes(geompy=geompy).box(
            name=hood_name+'_solid_wall_cut'
        )
        Hood_solid_wall_cut.set_dimension(
            L=Hood_L+2.0*Hood_Thickness,
            W=Hood_W+2.0*Hood_Thickness,
            H=Wall_thickness,
            DL=Hood_DL-Hood_Thickness,
            DW=Hood_DW-Hood_Thickness,
            DH=Room.H,
            Cut=True)
        Hood_solid_wall_cut.Generate()
        Hood_solid_wall_cut.get__Group()[:] = [
            group for group in Hood_solid_wall_cut.get__Group()
            if group.name != hood_name+'_solid_wall_cut_faces'
        ]

        Hood_wall_interface_faces = geompy.CreateGroup(
            Hood_solid_wall_cut.get_Geom(), geompy.ShapeType['FACE']
        )
        geompy.UnionIDs(Hood_wall_interface_faces, [3, 13, 23, 27])
        Hood_solid_wall_cut.get__Group().append(
            uCF.Group(
                group=Hood_wall_interface_faces,
                name='Hood_solid_wall_face',
                type='FACE'
            )
        )
        Walls_Object.wall(name=GROUPS['CEILING']).add_cut_box_object(
            Hood_solid_wall_cut
        )

        envelope_mesh = CabinetMeshes.Meshes[envelope_mesh_index]
        metal_volume = envelope_mesh.CreateEmptyGroup(SMESH.VOLUME,
                                                      'Transfo_%d_metal_volume' % transfo_index)
        metal_volume.AddFrom(envelope_mesh.GetMesh())
        # Retain per-transformer files for inspection; setup imports stable combined names.
        Cabinet_model1.export_meshes()
        for part in ['Outside', 'Inside', 'Emitter', 'Enveloppe']:
            obj = next(m for name, m in zip(CabinetMeshes.Names, CabinetMeshes.Meshes)
                       if name == cabinet_name+'_'+part+'_mesh0')
            combined_meshes[part].append(obj)
        Hood.export_meshes()
        combined_meshes['Hood_air'].extend(m for m, name in Hood.get_mesh_objects()
                                          if name.endswith('_air'))
        for mesh_object in Cabinet_model1.getMeshes().Meshes:
            equipment_cell_count += mesh_object.NbVolumes()
        equipment_cell_count += Hood.get_air_cell_count()

    # 4. Exports des équipements : un MED par composant pour tous les transfos.
    # Reuse the native concatenation method used for Walls: one MED per component,
    # independently of the number of transformers. Preserve numbered/common groups.
    for part, objects in combined_meshes.items():
        if not objects:
            continue
        joined = objects[0] if len(objects) == 1 else smesh.Concatenate(
            [obj.GetMesh() for obj in objects], 1, 1, 1.e-5, False)
        if joined.NbVolumes() != sum(obj.NbVolumes() for obj in objects):
            raise RuntimeError('Combining '+part+' changed the number of volume cells')
        directory = 'Hood' if part == 'Hood_air' else 'ElecCab'
        name = 'Hood_air' if part == 'Hood_air' else 'ElecCab_'+part+'_mesh0'
        destination = os.path.join(dumpPath, directory, name+'.med')
        os.makedirs(os.path.dirname(destination), exist_ok=True)
        joined.ExportMED(destination, 0, 41, 1, None, 1)
        all_equipment_meshes.append(destination)
    m_l = all_equipment_meshes
    n_cells = equipment_cell_count

    # 5. Domaine du local : Generate, Cut/Fuse, Partition, compute_mesh, export
    for room in User_Rooms.get_room() :
        room.Generate()

    # Creation du maillage de la bouche de soufflage et d'extraction (outlet est un objet inlet)
    for inlet in Inlet_Object.get_inlet() :
        inlet.Generate()
        Room.Fuse(inlet)
    
    # Construction du domaine fluide final
    for box in Boxes_object.get_box() :
        box.Generate()
        
        if box.get_cut_bool() == True :
            Room.Cut(box)
        else :
            Room.Fuse(box)

    # Creation du maillage des murs
    for wall in Walls_Object.get_wall():
        wall.Generate()
        if wall.Location == 'Internal' :
            Room.Cut(wall)
        wall.compute_mesh()
        wall.setDumpPath(dumpPath)
        wall.export_mesh()

    Room.Partition()

    Room.compute_mesh()
    m=Room.export_mesh()
    m_l.append(m)
    n_cells += Room.getSmeshObject().NbVolumes()

    # 6. Assemblage des murs et groupes de faces extérieures
    wall_meshes = []

    for wall in Walls_Object.get_wall():
        wall_meshes.append(wall.getSmeshObject().GetMesh())

    Walls = smesh.Concatenate(wall_meshes,1,1,1e-5,False)
    smesh.SetName(Walls.GetMesh(),"Walls")

    # ==========================================================
    # Rebuild exterior wall groups using historical definition
    # ==========================================================

    Wall_Floor_ext = Walls.CreateEmptyGroup(SMESH.FACE,"Wall_Floor_ext")
    Wall_Ceiling_ext = Walls.CreateEmptyGroup(SMESH.FACE,"Wall_Ceiling_ext")
    Wall_1_1_ext = Walls.CreateEmptyGroup(SMESH.FACE,"Wall_1_1_ext")
    Wall_1_2_ext = Walls.CreateEmptyGroup(SMESH.FACE,"Wall_1_2_ext")
    Wall_2_1_ext = Walls.CreateEmptyGroup(SMESH.FACE,"Wall_2_1_ext")
    Wall_2_2_ext = Walls.CreateEmptyGroup(SMESH.FACE,"Wall_2_2_ext")

    groups = {}
    for grp in Walls.GetGroups():
        groups[grp.GetName()] = grp

    Wall_Floor_ext.Add(groups["Wall_Floor_face_3_1"].GetIDs())
    Wall_Ceiling_ext.Add(groups["Wall_Ceiling_face_3_2"].GetIDs())

    Wall_1_1_ext.Add(groups["Wall_1_1_face_1_1"].GetIDs())
    Wall_1_1_ext.Add(groups["Wall_Ceiling_face_1_1"].GetIDs())
    Wall_1_1_ext.Add(groups["Wall_Floor_face_1_1"].GetIDs())

    Wall_1_2_ext.Add(groups["Wall_1_2_face_1_2"].GetIDs())
    Wall_1_2_ext.Add(groups["Wall_Ceiling_face_1_2"].GetIDs())
    Wall_1_2_ext.Add(groups["Wall_Floor_face_1_2"].GetIDs())

    Wall_2_1_ext.Add(groups["Wall_2_1_face_2_1"].GetIDs())
    Wall_2_1_ext.Add(groups["Wall_Ceiling_face_2_1"].GetIDs())
    Wall_2_1_ext.Add(groups["Wall_Floor_face_2_1"].GetIDs())
    Wall_2_1_ext.Add(groups["Wall_1_1_face_2_1"].GetIDs())
    Wall_2_1_ext.Add(groups["Wall_1_2_face_2_1"].GetIDs())

    Wall_2_2_ext.Add(groups["Wall_2_2_face_2_2"].GetIDs())
    Wall_2_2_ext.Add(groups["Wall_Ceiling_face_2_2"].GetIDs())
    Wall_2_2_ext.Add(groups["Wall_Floor_face_2_2"].GetIDs())
    Wall_2_2_ext.Add(groups["Wall_1_1_face_2_2"].GetIDs())
    Wall_2_2_ext.Add(groups["Wall_1_2_face_2_2"].GetIDs())

    Walls_concrete = Walls.CreateEmptyGroup(SMESH.VOLUME,"Walls_concrete")
    Walls_concrete.AddFrom(Walls.GetMesh())
    Walls.ExportMED(os.path.join(dumpPath, "Walls.med"), 0, 41, 1, None, 1)
    m_l.append(os.path.join(dumpPath, 'Walls.med'))
    n_cells += Walls.NbVolumes()
    if not all(path and os.path.isfile(path) for path in m_l):
        raise RuntimeError('One or more MED exports failed')
    configuration = {'Nombre_transfos': Nombre_transfos,
                     'Heatloads': Heatloads, 'Hl_W_per_Cab': Hl_W_per_Cab,
                     'Room_dimensions': [Room.L, Room.W, Room.H],
                     'Repartition_heatload': repartition,
                     'mesh_files': [os.path.relpath(path, dumpPath) for path in m_l]}
    with open(os.path.join(dumpPath, 'configuration.json'), 'w') as f:
        json.dump(configuration, f, indent=2)
    # Configuration JSON is a generation trace only. Setup and SRC remain fixed.



    if salome.sg.hasDesktop():
      salome.sg.updateObjBrowser()
      
    return m_l, n_cells

# Creation du log dedie a ce script
class Capturing(list):
    def __enter__(self):
        self._stdout = sys.stdout
        self._stderr = sys.stderr
        sys.stdout = self._redir_stdout = StringIO()
        sys.stderr = self._redir_stderr = StringIO()
        self.redir_stdout=[]
        self.redir_stderr=[]
        return self.redir_stdout, self.redir_stderr
    def __exit__(self, *args):
        self.redir_stdout.extend(self._redir_stdout.getvalue().splitlines())
        self.redir_stderr.extend(self._redir_stderr.getvalue().splitlines())
        sys.stdout = self._stdout
        sys.stderr = self._stderr

def main_mesh(dumpPath,
              **kwargs):

    meshes_list=[]
    n_cells=0
    exc=None

    log=os.path.join(dumpPath,
                     'log_salome_script.txt')
    
    meshes_list_f=os.path.join(dumpPath,
                               'meshes_list.txt')
    n_cells_f=os.path.join(dumpPath,
                           'n_cells.txt')
    # Même interface que Case_3D_4 ; conserver stdout, stderr et le traceback.
    os.makedirs(dumpPath, exist_ok=True)
    try:
        with Capturing() as output:
            meshes_list, n_cells= mesh(dumpPath,**kwargs)
            with open(meshes_list_f,'w') as f:
                for m in meshes_list:
                    f.write(m+'\n')
            with open(n_cells_f,'w') as f:
                f.write(str(n_cells))
    except Exception:
        import traceback
        exc = traceback.format_exc()

    with open(log,'w') as f:
        f.write('log of salome mesh script : %s \n'%(__file__))
        for line in output[0]:
            f.write(line+'\n')
        for line in output[1]:
            f.write(line+'\n')
        if exc is not None:
            f.write(exc)
       
    if exc is not None:
        raise RuntimeError('Mesh generation failed; see '+log+'\n'+exc)
    return meshes_list, n_cells


##
### Configuration du cas, emplacement du fichier et lancement du maillage
##
if __name__=='__main__':
    
    filedir=os.path.dirname(__file__)
    user_library=os.path.join(filedir,
                              '../../lib')
    
    user_library=os.path.abspath(user_library)
    if user_library not in sys.path:
        sys.path.insert(0,user_library)
    if filedir not in sys.path:
        sys.path.insert(0,filedir)
 
    #Emplacement du maillage (.med) qui va etre cree
    dumpPath = os.path.abspath(
        os.path.join(filedir, '../../MESH/CS_transfos_1_TIPPI')
    )

    dict_inputs_mesh={'dumpPath':dumpPath,
                      'Repartition_heatload':50.0,
                      'HexMeshSizeAir':0.2,
                      'HexMeshSizeWalls':0.1,
                      'HexMeshSolidSize':0.06,
                      'Inlet_Z_percent':1.0,
                      'Inlet_Y_percent':0.0,
                      'Outlet_Z_percent':0.2,
                      'Outlet_Y_percent':0.6,
                      'Room_surface':32,
                      'Room_ratio':2,
                      'Room_H':3.5,
                      'Renewal_Rate':4.0,
                      'Inlet_Speed':1.5,
                      'Hl_W_per_Cab':21800,
                      'Hl_density':500,
                      'Cabinet_H':2.55,
                      'Cab_Em_Per':0.85,
                      'Cab_X_percent':0.5,
                      'Cab_Y_percent':0.5
                     }

    # Mise à jour des paramètres utilisateur (depuis les arguments de la ligne de commande)
    for kwargs in sys.argv[1:]:
        kwargs=kwargs.split('=')
        dict_inputs_mesh[kwargs[0]]=kwargs[1]

    main_mesh(**dict_inputs_mesh)
