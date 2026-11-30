#!/gpfsgaia/projets/salome/logiciels/salome/V9_10_0/BINARIES-DB09/Python/bin/python3
# # -*- coding: utf-8 -*-
#SBATCH --nodes=1
#SBATCH --ntasks-per-node=35
#SBATCH --ntasks=1
#SBATCH --ntasks-per-core=1
#SBATCH --partition=bm
#SBATCH --exclusive --enable-turbo
#SBATCH --time=3:50:00
#SBATCH --wckey=P12EV:PYTHON
#SBATCH --output=job_%j.out.log
#SBATCH --error=job_%j.err.log
#SBATCH --mem=170G

import sys
from pathlib import Path
user_library = str(Path(__file__).resolve().parents[1] / "lib_py")
sys.path.insert(0,user_library)

import os
import salome
import traceback
import GEOM
import math
from io import StringIO
import SMESH, SALOMEDS
from salome.smesh import smeshBuilder
from salome.geom import geomBuilder
import salome_user_function
import salome_user_function.Class_Functions as uCF
import salome_user_function.Cabinet as uCab
import salome_user_function.Hood as uHood
import salome_user_function.Pipe as uPipe
from tippi_parameters import cabinet_base_height, cabinet_rows, wall_layers as get_wall_layers
import json
import gc


class RoomMesh :
    """
    Manage mesh propeties for 2-D Axisymmetric mesh of Orifice flow

    Parameters:
    -----------
    dumpPath : str
      Path in which output meshes and log file
    meshParameters : dict
      python dictionnary with key and value to be replaced in parameterTemplateOrificeFlow
    """

    def __init__(self, dumpPath, **meshParameters):
        # Fixed properties
      
        self.dumpPath = dumpPath
        self.meshDir = os.path.dirname(os.path.realpath(__file__))
        self.meshParameters = meshParameters

        # Result structure
        self.meshes_list = None
        self.n_cells = None
        self.returnCode = (
            None  # return code of mesh generation, if None Gmsh has not be run
        )

    def cleanup_salome_memory(self):
        # Nettoyage minimal de la mémoire SALOME
        # Primordial pour eviter les crash lors de multi call
        try:
            # Nettoyer l'étude SALOME
            if hasattr(salome, 'myStudy') and salome.myStudy:
                salome.myStudy.Clear()
                salome.myStudy.Init()  # réinitialise proprement l'étude vide
            
            # Forcer garbage collection
            gc.collect()
            gc.collect()  # Double GC pour SALOME
            
        except Exception as e:
            print(f"Erreur nettoyage SALOME: {e}")
    def mesh(self):
        """
        Function to create mesh  of the current configuration
    
        Parameters:
        -----------
        dumpPath : str
          Path in which dump the generated meshes
        kwargs : dict
          Python dict which contains all the required quantities to generate the mesh
    
        Returns:
        --------
        meshes_list : array of str
          list of pathes to meshes file genereted
        n_cells : int
          total number of cells of the joined meshes
        """
        
        # General fixed properties
        # Dimension du hall
        Room_W = 10
        Room_L = 10
    
        salome.salome_init_without_session()
    
    
        """
        meshParameters
        """
        HexMeshSizeAir = self.meshParameters["HexMeshSizeAir"]
        Room_H = self.meshParameters["Room_H"]
        Wall_thickness = self.meshParameters.get("Wall_thickness", 0.3)
        wall_layers = get_wall_layers(self.meshParameters)
 
        Inlet_1_L=0.2
        Inlet_1_W = self.meshParameters['inlet_W']
        Inlet_1_H=1
        
        Outlet_1_L=0.2
        Outlet_1_W=self.meshParameters.get('outlet_W', 1.0)
        Outlet_1_H=1
        
        cab_H = self.meshParameters['cab_H']
        cabinet_z = self.meshParameters.get('cabinet_base_z_m', 0.)
        if 'eta_cabinet_elevation' in self.meshParameters:
            expected_z = cabinet_base_height(Room_H, cab_H, self.meshParameters['eta_cabinet_elevation'])
            if not math.isclose(cabinet_z, expected_z, abs_tol=1.e-9):
                raise ValueError('Cabinet elevation does not match campaign parameters')
        if not math.isfinite(cabinet_z) or cabinet_z < 0 or cabinet_z+cab_H+.12 > Room_H:
            raise ValueError('Complete cabinet and its upper air collar must fit in the room')
        Inlet_1_Distance_from_ceiling = min(Room_H - Room_H*self.meshParameters['inlet_H_percent'], Room_H - Inlet_1_H - 0.05)
        Outlet_1_Distance_from_ceiling = min(Room_H - Room_H*self.meshParameters['outlet_H_percent'], Room_H - Outlet_1_H - 0.05)
        # Independent usable-height coordinates; retain legacy input compatibility.
        for opening in ("inlet", "outlet"):
            if opening + "_eta" in self.meshParameters:
                eta = self.meshParameters[opening + "_eta"]
                if not 0 <= eta <= 1:
                    raise ValueError("Opening eta must be in [0, 1]")
                base_z = .05 + eta * (Room_H - 1.0 - .10)
                distance = Room_H - base_z - 1.0
                if opening == "inlet":
                    Inlet_1_Distance_from_ceiling = distance
                else:
                    Outlet_1_Distance_from_ceiling = distance

        
        # Initialize geom builder
        geompy = geomBuilder.New()
        O = geompy.MakeVertex(0, 0, 0)
        OY = geompy.MakeVectorDXDYDZ(0, 1, 0)
        OX = geompy.MakeVectorDXDYDZ(1, 0, 0)
        OZ = geompy.MakeVectorDXDYDZ(0, 0, 1)
        geompy.addToStudy(O, "O")
        geompy.addToStudy(OX, "OX")
        geompy.addToStudy(OY, "OY")
        geompy.addToStudy(OZ, "OZ")
    
        ###
        ### SMESH component
        ###
        smesh = smeshBuilder.New()
    
        ##Initialize Classes
        User_Rooms = uCF.Rooms(geompy=geompy, smesh=smesh)
        Boxes_object = uCF.Boxes(geompy=geompy)  # Create class storing volume
        Walls_Object = uCF.Walls(geompy=geompy, smesh=smesh)
        Inlet_Object = uCF.Inlets(geompy=geompy)
        Cabinets_model = uCab.Cabinets_model(geompy=geompy, smesh=smesh)
    
        # Set main room properties
        Room = User_Rooms.room(name="Room")
        Room.set_dimension(L=Room_L, W=Room_W, H=Room_H, DL=0.0, DW=0.0, DH=0.0)
        Room.set_mesh_parameter(type="HEXA", HexMeshLength=HexMeshSizeAir)
        Room.setDumpPath(self.dumpPath)

        # Inlet_1_Distance_from_ceiling = 1
        Inlet=Inlet_Object.inlet(name="Room_Inlet")
        Inlet.set_dimension(Orientation=[-1,0,0],
                            L=Inlet_1_L,
                            W=Inlet_1_W,
                            H=Inlet_1_H,
                            DL=0.0,
                            DW=Room.W/2-Inlet_1_W/2.0,
                            DH=Room.H-Inlet_1_Distance_from_ceiling-Inlet_1_H,
                            DuctL=Wall_thickness)

        # Outlet_1_Distance_from_ceiling = 1
        Outlet=Inlet_Object.inlet(name="Room_Outlet")
        Outlet.set_dimension(Orientation=[1,0,0],
                            L=Outlet_1_L,
                            W=Outlet_1_W,
                            H=Outlet_1_H,
                            DL=Room.L,
                            DW=Room.W/2.0-Outlet_1_W/2.0,
                            DH=Room.H-Outlet_1_Distance_from_ceiling-Inlet_1_H,
                            DuctL=Wall_thickness)
    
    
    

        #Generat Cabinet with enveloppe (simple shape)
        Cabinet_L=1
        Cabinet_W=1
        Cabinet_H=cab_H
        Cabinet_number = self.meshParameters.get("cabinet_count", 5)
        layout = self.meshParameters.get("cabinet_layout", "two_centered_rows")
        if layout == "two_centered_rows":
            rows = cabinet_rows(Cabinet_number, Room.L, Room.W)
        elif layout == "legacy_single_row" and Cabinet_number == 5:
            rows = [{"count": 5, "x": (Room.L - 5 * Cabinet_L) / 2,
                     "y": (Room.W - Cabinet_W) / 2, "gap": .1}]
        else:
            raise ValueError("Unsupported cabinet layout")
        
        Cabinet_model1= Cabinets_model.cabinet_model(name='ElecCab')
        Cabinet_model1.set_dimension(L=  Cabinet_L, #Lenght
                                    W= Cabinet_W,   #Width
                                    H= Cabinet_H,   # Height
                                    Thickness = 0.01,
                                    Emitter_decal_casing_l = (1-0.8)/2.0*Cabinet_L, # Lenght between emitter and casing,
                                    Emitter_decal_casing_w = (1-0.8)/2.0*Cabinet_W, # Lenght between emitter and casing,
                                    Emitter_decal_casing_h = (1-0.8)/2.0*Cabinet_H, # Lenght between emitter and casing,
                                    Emitter_i =1, # number of emitter in axes i,
                                    Emitter_j =1, # number of emitter in axes j,
                                    Emitter_k =2, # number of emitter in axes k, 4
                                    Emitter_cut = False, #make channel within emitter
                                    Cable_column_l = 0.0, #size of the cable lenght column, put 0 if not wanted
                                    grid_i = 1, #number of grid to create in axe i between each floor of the cabinet 2 
                                    grid_j = 1, #number of grid to create in axe j between each floor of the cabinet 
                                    grid_l = 0.5,#Dimension of grid to create in axe i between each horizontal plate of the cabinet
                                    grid_w = 0.5, #Dimension of grid to create in axe j between each horizontal plate of the cabinet 
                                    Inlet_pct_l = 0.9, #Inlet ratio 1st dimension (1 : all the lenght of the cabinet)
                                    Inlet_pct_h = 0.1, #Inlet ratio 2nd dimension (1 : all the lenght of the cabinet)
                                    Inlet_position = 0, # 0:front , 1:bot
                                    Outlet_pct_l = 0.8, #Outlet ratio 1st dimension (1 : all the lenght of the cabinet)
                                    Outlet_pct_w = 0.8, #Outlet ratio 2nd dimension (1 : all the lenght of the cabinet)
                                    Outlet_position = 0) # 0:top , 1:front , 2:right , 3:left, 4:behind
        Cabinet_model1.Create_model()
        Cabinet_model1.setDumpPath(self.dumpPath)
    
        for row in rows:
            Cabinet_model1.Generate_cabinet(DL_room = row["x"],
                        DW_room = row["y"],
                        DH_room = cabinet_z,
                        n_cabinet = row["count"],
                        Distance_var = row["gap"], # Distance between each cabinet
                        btb = False, # True : 1 cabinet is created back to back
                        angle = 0, # rotation angle
                        Solid_mesh = 0.1, # Mesh solid size  : put 0 to not mesh solid part
                        n_cells_inside = 2, # number of cells between Emitter and casing
                        n_cells_outside = 2, 
                        Outside_mesh = 0.1, # optional : Size of the mesh outside 
                        H_air_out = 0.1, # optional : high of the total mesh outside  #0.1
                        other_boxes = Boxes_object) #object to store global volume to be cut from room 
    
        
        m_l=Cabinet_model1.export_meshes()
        
        
        # Wall_thickness and normal layers are campaign parameters above.
        
        
        Wall = Walls_Object.wall(name="Wall_1")
        Wall.set_dimension(L=Room.L+2*Wall_thickness,
                           W=Wall_thickness,
                           H=Room.H,
                           DL=-Wall_thickness,
                           DW=-Wall_thickness,
                           DH=0.0,
                           Location='External') #Internal for wall to cut the room
        Wall.set_mesh_parameter(type='HEXA',HexMeshLength=0.1)
        
        Wall = Walls_Object.wall(name="Wall_2")
        Wall.set_dimension(L=Room.L+2*Wall_thickness,
                           W=Wall_thickness,
                           H=Room.H,
                           DL=-Wall_thickness,
                           DW=Room.W,
                           DH=0.0,
                           Location='External') #Internal for wall to cut the room
        Wall.set_mesh_parameter(type='HEXA',HexMeshLength=0.1)
        
        
        Wall = Walls_Object.wall(name="Wall_3")
        Wall.set_dimension(L=Wall_thickness,
                           W=Room.W,
                           H=Room.H,
                           DL=-Wall_thickness,
                           DW=0.0,
                           DH=0.0,
                           Location='External')
        Wall.add_cut_box_object(Inlet_Object.inlet(name="Room_Inlet"))
        
        
        Wall.set_mesh_parameter(type='HEXA',HexMeshLength=0.1)
        
        Wall = Walls_Object.wall(name="Wall_4")
        Wall.set_dimension(L=Wall_thickness,
                           W=Room.W,
                           H=Room.H,
                           DL=Room.L,
                           DW=0.0,
                           DH=0.0,
                           Location='External')
        Wall.add_cut_box_object(Inlet_Object.inlet(name="Room_Outlet"))
        Wall.set_mesh_parameter(type='HEXA',HexMeshLength=0.1)
        
        Wall = Walls_Object.wall(name="Wall_Ceiling")
        Wall.set_dimension(L=Room.L+2*Wall_thickness,
                           W=Room.W+2*Wall_thickness,
                           H=Wall_thickness,
                           DL=-Wall_thickness,
                           DW=-Wall_thickness,
                           DH=Room.H,
                           Location='External')
        Wall.set_mesh_parameter(type='HEXA',HexMeshLength=0.1)
        
        Wall = Walls_Object.wall(name="Wall_Floor")
        Wall.set_dimension(L=Room.L+2*Wall_thickness,
                           W=Room.W+2*Wall_thickness,
                           H=Wall_thickness,
                           DL=-Wall_thickness,
                           DW=-Wall_thickness,
                           DH=-Wall_thickness,
                           Location='External')
        Wall.set_mesh_parameter(type='HEXA',HexMeshLength=0.1)
       
    
      
    
      
        
        for room in User_Rooms.get_room():
            room.Generate()
    
        for inlet in Inlet_Object.get_inlet():
            inlet.Generate()
            Room.Fuse(inlet)
    
        for box in Boxes_object.get_box():
            box.Generate()
            if box.get_cut_bool() == True:
                Room.Cut(box)
            else:
                Room.Fuse(box)
        
        for wall in Walls_Object.get_wall():
            wall.set_thickness_layers(wall_layers)
            wall.Generate()
            wall.setDumpPath(self.dumpPath)
            
            if wall.Location == 'Internal':
                Room.Cut(wall) 
            
            wall.compute_mesh()
            m = wall.export_mesh()
            if not m:
                raise RuntimeError("Wall export failed")
            m_l.append(m)
    
                
        Room.Partition()
        Room.compute_mesh()
        m = Room.export_mesh()
        m_l.append(m)

    
        if salome.sg.hasDesktop():
            salome.sg.updateObjBrowser()
            
        #n_cells = 500000
        m_smesh=Room.getSmeshObject()
        n_cells = m_smesh.NbVolumes()        

        
        meshes_list = [os.path.abspath(os.path.join(self.dumpPath, m)) for m in m_l]
        n_cells_f = os.path.join(self.dumpPath, "n_cells.txt")
        with open(n_cells_f, "w") as f:
            f.write("%d\n" % n_cells)

        self.meshes_list = meshes_list
        self.n_cells = n_cells

        # nettoyage memoire avant de renvoyer mesh
        self.cleanup_salome_memory()
        return meshes_list, n_cells


    
    def computeMesh(self):
        """
        Main function to be called to generate mesh.
        Wrap the mesh function to capture output and output it to log files
    
        Parameters:
        -----------
        dumpPath : str
          Path in which dump the generated meshes
        kwargs : dict
          Python dict which contains all the required quantities to generate the mesh
    
    
        Returns:
        --------
        meshes_list : array of str
          list of pathes to meshes file genereted
        n_cells : int
          total number of cells of the joined meshes
        """
        meshes_list = ""
        n_cells = 0
        exc = None
    
        log = os.path.join(self.dumpPath, "log_salome_script.txt")
        meshes_list_f = os.path.join(self.dumpPath, "meshes_list.txt")
        n_cells_f = os.path.join(self.dumpPath, "n_cells.txt")
        os.makedirs(self.dumpPath, exist_ok=True)
        
        # Run mesh script
        try:
            with Capturing() as output:
                meshes_list, n_cells = self.mesh()
                #with open(self.meshes_list_f, "w") as f:
                with open(meshes_list_f, "w") as f:
                    for m in meshes_list:
                        f.write(m + "\n")
                with open(n_cells_f, "w") as f:
                    f.write(str(n_cells))
        except Exception:
            exc = traceback.format_exc()
    
        with open(log, "w") as f:
            f.write("log of salome mesh script : %s \n" % (__file__))
            for line in output[0]:
                f.write(line + "\n")
            if exc != None:
                f.write(exc)
            for line in output[1]:
                f.write(line + "\n")
        if exc is not None:
            raise RuntimeError("SALOME mesh generation failed; see " + log)
    

        return meshes_list, n_cells


class Capturing(list):
    def __enter__(self):
        self._stdout = sys.stdout
        self._stderr = sys.stderr
        sys.stdout = self._redir_stdout = StringIO()
        sys.stderr = self._redir_stderr = StringIO()
        self.redir_stdout = []
        self.redir_stderr = []
        return self.redir_stdout, self.redir_stderr

    def __exit__(self, *args):
        self.redir_stdout.extend(self._redir_stdout.getvalue().splitlines())
        self.redir_stderr.extend(self._redir_stderr.getvalue().splitlines())
        # del self._stringio    # free up some memory
        sys.stdout = self._stdout
        sys.stderr = self._stderr


if __name__ == "__main__":
    # Test the script and generate an example of meshes (purpose is to generate meshes for each case of a parametric study)

    dumpPath = os.path.join("./", "Case_0_Example")

    # Parameters to be used to generate mesh
    meshParameters= {"HexMeshSizeAir" : 0.1,
                     "Room_H" : 6, 
                     'inlet_H_percent' : 0.2,
                     'outlet_H_percent' : 0.7,
                     'cab_H' : 2.5 ,
                     'inlet_W' : 2
                         }
    
    
    orificeFlowMesh = RoomMesh(dumpPath, **meshParameters)
    orificeFlowMesh.computeMesh()
    

    
