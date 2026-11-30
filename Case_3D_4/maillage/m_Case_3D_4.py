#Mesh script to be runned with following command:
# <path to salome>/salome shell script.py

import sys
import os
import importlib
from io import StringIO

    ###
    ### GEOM component
    ###
def mesh(dumpPath,
        **kwargs):  

    
    #expected kwargs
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
    
    import salome
    salome.salome_init_without_session()

    import GEOM
    from salome.geom import geomBuilder
    import math
    import SALOMEDS
    import salome_user_function
    import salome_user_function.Class_Functions as uCF
    import salome_user_function.Cabinet as uCab
    import salome_user_function.Hood as uHood
    import salome_user_function.Pipe as uPipe
    

    importlib.reload(salome_user_function.Hood)
    importlib.reload(salome_user_function.Pipe)
    importlib.reload(salome_user_function.Class_Functions)
    importlib.reload(salome_user_function.Cabinet)

   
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
    
    import  SMESH, SALOMEDS
    from salome.smesh import smeshBuilder
    smesh = smeshBuilder.New()
    
    ##Initialize Classes
    User_Rooms=uCF.Rooms(geompy=geompy,smesh=smesh)
    Boxes_object=uCF.Boxes(geompy=geompy) #Create class storing volume
    Walls_Object=uCF.Walls(geompy=geompy,smesh=smesh)
    Inlet_Object=uCF.Inlets(geompy=geompy)
    Cabinets_model =uCab.Cabinets_model(geompy=geompy,smesh=smesh)
    
    #Set main room properties
    
    Room = User_Rooms.room(name='Room')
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

    Inlet=Inlet_Object.inlet(name="Room_Inlet")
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
    Outlet=Inlet_Object.inlet(name="Room_Outlet")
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
    
    Wall = Walls_Object.wall(name="Wall_1_1")
    Wall.set_dimension(L=Room.L+2*Wall_thickness,
                       W=Wall_thickness,
                       H=Room.H,
                       DL=-Wall_thickness,
                       DW=-Wall_thickness,
                       DH=0.0,
                       Location='External') #Internal for wall to cut the room
    Wall.set_mesh_parameter(type='HEXA',HexMeshLength=HexMeshSizeWalls)
    
    Wall = Walls_Object.wall(name="Wall_1_2")
    Wall.set_dimension(L=Room.L+2*Wall_thickness,
                       W=Wall_thickness,
                       H=Room.H,
                       DL=-Wall_thickness,
                       DW=Room.W,
                       DH=0.0,
                       Location='External') #Internal for wall to cut the room
    Wall.set_mesh_parameter(type='HEXA',HexMeshLength=HexMeshSizeWalls)
    
    
    Wall = Walls_Object.wall(name="Wall_2_1")
    Wall.set_dimension(L=Wall_thickness,
                       W=Room.W,
                       H=Room.H,
                       DL=-Wall_thickness,
                       DW=0.0,
                       DH=0.0,
                       Location='External')
    Wall.add_cut_box_object(Inlet_Object.inlet(name="Room_Inlet"))
    Wall.set_mesh_parameter(type='HEXA',HexMeshLength=HexMeshSizeWalls)
    
    Wall = Walls_Object.wall(name="Wall_2_2")
    Wall.set_dimension(L=Wall_thickness,
                       W=Room.W,
                       H=Room.H,
                       DL=Room.L,
                       DW=0.0,
                       DH=0.0,
                       Location='External')
    Wall.add_cut_box_object(Inlet_Object.inlet(name="Room_Outlet"))
    Wall.set_mesh_parameter(type='HEXA',HexMeshLength=HexMeshSizeWalls)
    
    Wall = Walls_Object.wall(name="Wall_Ceiling")
    Wall.set_dimension(L=Room.L+2*Wall_thickness,
                       W=Room.W+2*Wall_thickness,
                       H=Wall_thickness,
                       DL=-Wall_thickness,
                       DW=-Wall_thickness,
                       DH=Room.H,
                       Location='External')
    Wall.set_mesh_parameter(type='HEXA',HexMeshLength=HexMeshSizeWalls)
    
    Wall = Walls_Object.wall(name="Wall_Floor")
    Wall.set_dimension(L=Room.L+2*Wall_thickness,
                       W=Room.W+2*Wall_thickness,
                       H=Wall_thickness,
                       DL=-Wall_thickness,
                       DW=-Wall_thickness,
                       DH=-Wall_thickness,
                       Location='External')
    Wall.set_mesh_parameter(type='HEXA',HexMeshLength=HexMeshSizeWalls)
    
    #Generat Cabinet with enveloppe (simple shape)
    Cabinet_L=0.8
    Cabinet_W=0.5
    #parameter provided by global **kwargs are recalled for lisibility (code useless)
    Cabinet_H=Cabinet_H
    Cab_Em_Per=Cab_Em_Per

    Heatloads=Hl_density*Room_surface


    Cabinet_number=Heatloads/Hl_W_per_Cab
    Cabinet_number=int(Cabinet_number)
    if Cabinet_number==0:
        Cabinet_number=1

    #generate back to back cabinet if one row cannot be housed in the room
    btb=False
    if (Cabinet_L+0.06*2)*Cabinet_number>Room_L*0.9:
        btb=True
        Cabinet_number=int(Cabinet_number/2.0)
        if Cabinet_number==0:
            Cabinet_number=1


    
    #Cabinet position
    Cab_min_wall_space=max(HexMeshSizeAir+0.06*2.0,0.1)
    Cab_L_tot=(Cabinet_L+0.06*2.0)*Cabinet_number
    if btb==False:
        Cab_W_tot=Cabinet_W
    else:
        Cab_W_tot=2.0*Cabinet_W

    Cab_X_min=(Cab_L_tot)/2.0+Cab_min_wall_space
    Cab_X_max=Room_L-(Cab_L_tot)/2.0-Cab_min_wall_space

    Cab_Y_min=(Cab_W_tot)/2.0+Cab_min_wall_space-0.06
    Cab_Y_max=Room_W-(Cab_W_tot)/2.0-Cab_min_wall_space-0.06

    Cab_X_center=Cab_X_min+(Cab_X_max-Cab_X_min)*Cab_X_percent
    Cab_Y_center=Cab_Y_min+(Cab_Y_max-Cab_Y_min)*Cab_Y_percent
    
    Cabinet_model1= Cabinets_model.cabinet_model(name='ElecCab')
    Cabinet_model1.set_dimension(L=  Cabinet_L, #Lenght
                                W= Cabinet_W,   #Width
                                H= Cabinet_H,   # Height
                                Thickness = 0.06,
                                Emitter_decal_casing_l = (1-Cab_Em_Per)/2.0*Cabinet_L, # Lenght between emitter and casing,
                                Emitter_decal_casing_w = (1-Cab_Em_Per)/2.0*Cabinet_W, # Lenght between emitter and casing,
                                Emitter_decal_casing_h = (1-Cab_Em_Per)/2.0*Cabinet_H, # Lenght between emitter and casing,
                                Emitter_i =1, # number of emitter in axes i,
                                Emitter_j =1, # number of emitter in axes j,
                                Emitter_k =1, # number of emitter in axes k,
                                Emitter_cut = False, #make channel within emitter
                                Cable_column_l = 0.0, #size of the cable lenght column, put 0 if not wanted
                                grid_i = 0, #number of grid to create in axe i between each floor of the cabinet
                                grid_j = 0, #number of grid to create in axe j between each floor of the cabinet 
                                grid_l = 0.0,#Dimension of grid to create in axe i between each horizontal plate of the cabinet
                                grid_w = 0.0, #Dimension of grid to create in axe j between each horizontal plate of the cabinet 
                                Inlet_pct_l = 0.7, #Inlet ratio 1st dimension (1 : all the lenght of the cabinet)
                                Inlet_pct_h = 0.1, #Inlet ratio 2nd dimension (1 : all the lenght of the cabinet)
                                Inlet_position = 0, # 0:front , 1:bot
                                Outlet_pct_l = 0.7, #Outlet ratio 1st dimension (1 : all the lenght of the cabinet)
                                Outlet_pct_w = 0.3, #Outlet ratio 2nd dimension (1 : all the lenght of the cabinet)
                                Outlet_position = 0) # 0:top , 1:front , 2:right , 3:left, 4:behind
    Cabinet_model1.Create_model()
    Cabinet_model1.setDumpPath(dumpPath)
    
    n_cells_inside=max(int((1-Cab_Em_Per)/2.0*Cabinet_L/HexMeshSizeAir),1)  
    Cabinet_model1.Generate_cabinet(DL_room = Cab_X_center-Cab_L_tot/2.0,
                        DW_room = Cab_Y_center-Cab_W_tot/2.0,
                        DH_room = 0.0,
                        n_cabinet = Cabinet_number,
                        Distance_var = 0.0, # DIstance between each cabinet
                        btb =btb, # True : 1 cabinet is created back to back
                        angle = 0, # rotation angle
                        Solid_mesh = HexMeshSolidSize, # Mesh solid size  : put 0 to not mesh solid part
                        n_cells_inside = n_cells_inside, # number of cells between Emitter and casing
                        n_cells_outside = 1, 
                        Outside_mesh = HexMeshSizeAir, # optional : Size of the mesh outside 
                        H_air_out = HexMeshSizeAir, # optional : high of the total mesh outside 
                        other_boxes = Boxes_object) #object to store global volume to be cut from room 
    
    m_l=Cabinet_model1.export_meshes()
    CabinetMeshes=Cabinet_model1.getMeshes()

    n_cells=0
    for m_smesh in CabinetMeshes.Meshes:
        n_cells+=m_smesh.NbVolumes()
    
    for room in User_Rooms.get_room() :
        room.Generate()
    
    for inlet in Inlet_Object.get_inlet() :
        inlet.Generate()
        Room.Fuse(inlet)
        
    for box in Boxes_object.get_box() :
        box.Generate()
        
        if box.get_cut_bool() == True :
            Room.Cut(box)
        else :
            Room.Fuse(box)
            
    for wall in Walls_Object.get_wall():
        wall.addGlobalGenericVolumeGroupName('Walls_Concrete')
        wall.Generate()
        dumpPath_wall=os.path.join(dumpPath,'Walls')
        wall.setDumpPath(dumpPath_wall)
        if wall.Location == 'Internal' :
            Room.Cut(wall)
        wall.compute_mesh()
        m=wall.export_mesh()
        m_l.append(m)
        m_smesh=wall.getSmeshObject()
        n_cells+=m_smesh.NbVolumes()
        
    Room.Partition()
    
    Room.compute_mesh()
    m=Room.export_mesh()
        
    if salome.sg.hasDesktop():
      salome.sg.updateObjBrowser()
      
    return m_l, n_cells
    
class Capturing(list):
    def __enter__(self):
        self._stdout = sys.stdout
        self._stderr = sys.stdout
        sys.stdout = self._redir_stdout = StringIO()
        sys.stderr = self._redir_stderr = StringIO()
        self.redir_stdout=[]
        self.redir_stderr=[]
        return self.redir_stdout, self.redir_stderr
    def __exit__(self, *args):
        self.redir_stdout.extend(self._redir_stdout.getvalue().splitlines())
        self.redir_stderr.extend(self._redir_stderr.getvalue().splitlines())
        # del self._stringio    # free up some memory
        sys.stdout = self._stdout
        sys.stderr = self._stderr

def main_mesh(dumpPath,
              **kwargs):

    meshes_list=''
    n_cells=0
    exc=None

    log=os.path.join(dumpPath,
                     'log_salome_script.txt')
    
    meshes_list_f=os.path.join(dumpPath,
                               'meshes_list.txt')
    n_cells_f=os.path.join(dumpPath,
                           'n_cells.txt')
    #Run mesh script
    try:
        with Capturing() as output:
            meshes_list, n_cells= mesh(dumpPath,**kwargs)
            with open(meshes_list_f,'w') as f:
                for m in meshes_list:
                    f.write(m+'\n')
            with open(n_cells_f,'w') as f:
                f.write(str(n_cells))
    except:
        import traceback
        exc = traceback.format_exc()
        output=[[],[]]           
    


    try:
        os.makedirs(dumpPath)
    except:
        pass

    with open(log,'w') as f:
        f.write('log of salome mesh script : %s \n'%(__file__))
        for line in output[0]:
            f.write(line+'\n')
        if exc !=None:
            for line in exc:
                f.write(exc)
       
    return meshes_list, n_cells
   
if __name__=='__main__':
    
    filedir=os.path.dirname(__file__)
    user_library=os.path.join(filedir,
                              '../../lib')
    
    user_library=os.path.abspath(user_library)
    if user_library not in sys.path:
        sys.path.insert(0,user_library)
 
    #define input arg for meshing
    dumpPath=os.path.join(filedir,
                          'Case_3D_4')

    dict_inputs_mesh={'dumpPath':dumpPath,
                      'HexMeshSizeAir':0.2,
                      'HexMeshSizeWalls':0.2,
                      'HexMeshSolidSize':0.2,
                      'Inlet_Z_percent':1.0,
                      'Inlet_Y_percent':0.0,
                      'Outlet_Z_percent':0.2,
                      'Outlet_Y_percent':0.6,
                      'Room_surface':20.4,
                      'Room_ratio':1.5,
                      'Room_H':2.8,
                      'Renewal_Rate':4.0,
                      'Inlet_Speed':1.5,
                      'Hl_W_per_Cab':300,
                      'Hl_density':121,
                      'Cabinet_H':2.0,
                      'Cab_Em_Per':0.41,
                      'Cab_X_percent':1.0,
                      'Cab_Y_percent':0.0
                     }

        
    #Get input args if any
    for kwargs in sys.argv[1:]:
        kwargs=kwargs.split('=')
        dict_inputs[kwargs[0]]=kwargs[1]

    main_mesh(**dict_inputs_mesh)
