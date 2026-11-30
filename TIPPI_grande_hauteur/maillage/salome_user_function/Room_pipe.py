import sys
import os
import importlib
import salome
import  SMESH, SALOMEDS
from salome.smesh import smeshBuilder
from salome.geom import geomBuilder
import time

user_library="/home/md8041bn/Modelisation/SCRIPT/SALOME/Salome_git/"
sys.path.insert(0,user_library)

import salome_user_function
import salome_user_function.Class_Functions as uCF
import salome_user_function.Cabinet as uCab
import salome_user_function.Hood as uHood
import salome_user_function.Pipe as uPipe

importlib.reload(salome_user_function.Hood)
importlib.reload(salome_user_function.Pipe)
importlib.reload(salome_user_function.Class_Functions)
importlib.reload(salome_user_function.Cabinet)

salome.salome_init()
theStudy = salome.myStudy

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

smesh = smeshBuilder.New()

##Initialize Classes
User_Rooms=uCF.Rooms(geompy=geompy,smesh=smesh)
Boxes_object=uCF.Boxes(geompy=geompy) #Create class storing volume
Walls_Object=uCF.Walls(geompy=geompy,smesh=smesh)
Inlet_Object=uCF.Inlets(geompy=geompy)
Cabinets_model =uCab.Cabinets_model(geompy=geompy,smesh=smesh)
Hood_object = uHood.Hoods(geompy=geompy,smesh=smesh)
Pipes_Object = uPipe.Pipes(geompy=geompy,smesh=smesh)

Room = User_Rooms.room(name='Room')
Room.set_dimension(L=20.0,W=20.0,H=20.0,DL=0.0,DW=0.0,DH=0.0)
Room.set_mesh_parameter(type='HEXA',HexMeshLength=0.2)
for room in User_Rooms.get_room() :
    room.Generate()
    
#Inlet1=Inlet_Object.inlet(name="Inlet1")
#Inlet1.set_dimension(Orientation=[0,0,1],L=0.2,W=0.4,H=0.0,DL=2.0,DW=2.0,DH=Room.H,DuctL=1.0)

#Hood1 = Hood_object.hood(name="hood1")
#Hood1.set_dimension(Outlet_L = Inlet1.L, Outlet_W = Inlet1.W, Outlet_DL = Inlet1.DL, Outlet_DW = Inlet1.DW, Outlet_DH = Inlet1.DH, Thickness = 0.06, H1 = 0.4, H2 = 0.8,Hood_L=1.0,Hood_W =1.0, Duct_angle=0.0,Exhaust_hood_test=1 ,other_boxes=Boxes_object)

#Inlet2=Inlet_Object.inlet(name="Inlet2")
#Inlet2.set_dimension(Orientation=[1,0,0],L=0.0,W=0.2,H=0.4,DL=Room.L,DW=2.0,DH=1.0,DuctL=0.0)

#Inlet3=Inlet_Object.inlet(name="Inlet3")
#Inlet3.set_dimension(Orientation=[-1,0,0],L=0.0,W=0.2,H=0.4,DL=0.0,DW=2.0,DH=2.0,DuctL=0.0)

#Inlet4=Inlet_Object.inlet(name="Inlet4")
#Inlet4.set_dimension(Orientation=[0,1,0],L=0.2,W=0.0,H=0.4,DL=4.0,DW=Room.W,DH=1.0,DuctL=0.0)

#Inlet5=Inlet_Object.inlet(name="Inlet5")
#Inlet5.set_dimension(Orientation=[0,-1,0],L=0.2,W=0.0,H=0.4,DL=2.0,DW=0.0,DH=1.0,DuctL=0.0)

#Inlet6=Inlet_Object.inlet(name="Inlet6")
#Inlet6.set_dimension(Orientation=[0,0,-1],L=0.2,W=0.4,H=0.0,DL=2.0,DW=2.0,DH=0.0,DuctL=0.0)

#Box1 = Boxes_object.box(name="Box1")
#Box1.set_dimension(L=1.0,W=1.0,H=1.0,DL=2.0,DW=3.0,DH=1.0,Cut=False)

#Box2 = Boxes_object.box(name="Box2")
#Box2.set_dimension(L=1.0,W=1.0,H=1.0,DL=2.0,DW=5.0,DH=1.0,Cut=True)

#Wall1 = Walls_Object.wall(name="Wall1")
#Wall1.set_dimension(L=4.0,W=0.6,H=2.3,DL=0.0,DW=3.6,DH=0.0)
#Wall1.add_cut_box(Name='Transfer_1',L=1.0,W=Wall1.W,H=0.5,DL=2.3,DW=Wall1.DW,DH=0.5,other_boxes=Boxes_object,other_boxes_cut=False)
#Wall1.set_mesh_parameter(type='HEXA',HexMeshLength=0.2)
#Wall1.Generate()
#Wall1.compute_mesh()

#Wall2 = Walls_Object.wall(name="Wall_ext")
#Wall2.set_dimension(L=4.0,W=0.6,H=2.3,DL=0.0,DW=-0.6,DH=0.0,Location='External')
#Wall2.set_mesh_parameter(type='HEXA',HexMeshLength=0.2)
#Wall2.Generate()
#Wall2.compute_mesh()


#Cabinet_model1= Cabinets_model.cabinet_model(name='model1')
#Cabinet_model1.set_dimension(L=  1.5,
                            #W= 0.8, 
                            #H= 1.8, 
                            #Thickness = 0.06,
                            #Emitter_decal_casing_l = 0.1,
                            #Emitter_decal_casing_w = 0.2,
                            #Emitter_decal_casing_h = 0.3,
                            #Emitter_i =1,
                            #Emitter_j =1,
                            #Emitter_k =1,
                            #Emitter_cut = False,
                            #Cable_column_l = 0.0,
                            #grid_i = 0,
                            #grid_j = 0,
                            #grid_l = 0.0,
                            #grid_w = 0.0,
                            #Inlet_pct_l = 0.8,
                            #Inlet_pct_h = 0.2,
                            #Inlet_position = 0,
                            #Outlet_pct_l = 0.8,
                            #Outlet_pct_w = 0.2,
                            #Outlet_position = 1)
#Cabinet_model1.Create_model()

#Cabinet_model2= Cabinets_model.cabinet_model(name='model2')
#Cabinet_model2.set_dimension(L=  1.5,
                            #W= 0.8, 
                            #H= 1.8,
                            #Thickness = 0.06,
                            #Emitter_decal_casing_l = 0.1,
                            #Emitter_decal_casing_w = 0.1,
                            #Emitter_decal_casing_h = 0.1,
                            #Emitter_i =1,
                            #Emitter_j =1,
                            #Emitter_k =1,
                            #Emitter_cut = False,
                            #Cable_column_l = 0.0,
                            #grid_i = 0,
                            #grid_j = 0,
                            #grid_l = 0.0,
                            #grid_w = 0.0,
                            #Inlet_pct_l = 0.8,
                            #Inlet_pct_h = 0.2,
                            #Inlet_position = 0,
                            #Outlet_pct_l = 0.8,
                            #Outlet_pct_w = 0.2,
                            #Outlet_position = 1)
#Cabinet_model2.Create_model()

#Cabinet_model1.Generate_cabinet(DL_room = 1.0,
                    #DW_room = 1.0,
                    #DH_room = 0.0,
                    #n_cabinet = 2,
                    #Distance_var = 0.0,
                    #btb = True,
                    #angle = 0,
                    #Solid_mesh = 0.2,
                    #n_cells_inside = 2,
                    #n_cells_outside = 2,
                    #Outside_mesh = 0.1,
                    #H_air_out = 0.2,
                    #other_boxes = Boxes_object) 

#Cabinet_model1.Generate_cabinet(DL_room = 1.0,
                    #DW_room = 5.0,
                    #DH_room = 0.0,
                    #n_cabinet = 2,
                    #Distance_var = 0.0,
                    #btb = True,
                    #angle = 0,
                    #Solid_mesh = 0.2,
                    #n_cells_inside = 2,
                    #n_cells_outside = 2,
                    #Outside_mesh = 0.1,
                    #H_air_out = 0.2,
                    #other_boxes = Boxes_object) 

#Cabinet_model2.Generate_cabinet(DL_room = 1.0,
                    #DW_room = 8.0,
                    #DH_room = 0.0,
                    #n_cabinet = 2,
                    #Distance_var = 0.0,
                    #btb = True,
                    #angle = 0,
                    #Solid_mesh = 0.2,
                    #n_cells_inside = 2,
                    #n_cells_outside = 2,
                    #Outside_mesh = 0.1,
                    #H_air_out = 0.2,
                    #other_boxes = Boxes_object) 
                    
#Pipes_Object.Generate_Pipe_from_csv('/home/md8041bn/Modelisation/SCRIPT/SALOME/Salome_git/salome_user_function/Salome_tools/modified_point.csv')
#for box in Pipes_Object.Cut_objects :
    #Room.Cut(box)

#for inlet in Inlet_Object.get_inlet() :
    #inlet.Generate()
    #Room.Fuse(inlet)
    
#for hood in Hood_object.get_hood() :
    #hood.Generate()
    
#for box in Boxes_object.get_box() :
    #box.Generate()
    
    #if box.get_cut_bool() == True :
        #Room.Cut(box)
    #else :
        #Room.Fuse(box)
        
#for wall in Walls_Object.get_wall():
    #if wall.Location == 'Internal' :
        #Room.Cut(wall)
    


pipe1 = uPipe.Straight_pipe(geompy=geompy,smesh=smesh,name='pipe1')

pipe1.set_dimension(shape='circular',diameter=0.3,pipe_thick=0.01,ins_thick=0.1,L= None,W=None,Outlet_normal=None, Inlet_position = [1,2,3], Outlet_position= [2,2,3],Length = None,Ext_air_size=0.2)

pipe1.External_air.set_mesh_parameter(n_cells_thick=3,n_cells_larg=10,cells_size_long = 0.2)
pipe1.Insulation.set_mesh_parameter(n_cells_thick=3,n_cells_larg=10,cells_size_long = 0.2)
pipe1.Steel.set_mesh_parameter(n_cells_thick=3,n_cells_larg=10,cells_size_long = 0.2)
pipe1.Internal_fluid.set_mesh_parameter(n_cells_thick=3,n_cells_larg=10,cells_size_long = 0.2)

pipe1.Generate_Geom(Compute_Internal_fluid=True,Compute_Steel=True,Compute_Insulation=True,Compute_External_air=True)

pipe1.Generate_Mesh()

coude1 = uPipe.Elbow(geompy=geompy,smesh=smesh,name='coude1')

coude1.set_dimension(shape='circular',diameter=0.3,pipe_thick=0.01,ins_thick=0.1,L= None,W=None,Outlet_normal=[0,-1,0],Inlet_normal=[-i for i in pipe1.Outlet_normal], Inlet_position = pipe1.Outlet_position, Outlet_position= None,RC = 1.0,Ext_air_size=0.2)

coude1.Generate_Geom(Compute_Internal_fluid=True,Compute_Steel=True,Compute_Insulation=True,Compute_External_air=True,Compute_Elbow_box = True)

coude1.External_air.set_mesh_parameter(n_cells_thick=3,n_cells_larg=10,cells_size_long = 0.2)
coude1.Insulation.set_mesh_parameter(n_cells_thick=3,n_cells_larg=10,cells_size_long = 0.2)
coude1.Steel.set_mesh_parameter(n_cells_thick=3,n_cells_larg=10,cells_size_long = 0.2)
coude1.Internal_fluid.set_mesh_parameter(n_cells_thick=3,n_cells_larg=10,cells_size_long = 0.2)
coude1.Elbow_box.set_mesh_parameter(max_cell_size=0.1,min_cell_size=0.05)

coude1.Generate_Mesh(Compute_Internal_fluid=True,Compute_Steel=True,Compute_Insulation=True,Compute_External_air=True,Compute_Elbow_box=True)

for box in pipe1.Cut_objects :
    Room.Cut(box)

for box in coude1.Cut_objects :
    Room.Cut(box)

pipe2 = uPipe.Straight_pipe(geompy=geompy,smesh=smesh,name='pipe2')

pipe2.set_dimension(shape='circular',diameter=0.3,pipe_thick=0.01,ins_thick=0.1,L= None,W=None,Outlet_normal=None, Inlet_position = [4,4,4], Outlet_position= [4,5,4],Length = None,Ext_air_size=0.2)

pipe2.External_air.set_mesh_parameter(n_cells_thick=3,n_cells_larg=10,cells_size_long = 0.2)
pipe2.Insulation.set_mesh_parameter(n_cells_thick=3,n_cells_larg=10,cells_size_long = 0.2)
pipe2.Steel.set_mesh_parameter(n_cells_thick=3,n_cells_larg=10,cells_size_long = 0.2)
pipe2.Internal_fluid.set_mesh_parameter(n_cells_thick=3,n_cells_larg=10,cells_size_long = 0.2)

pipe2.Generate_Geom(Compute_Internal_fluid=True,Compute_Steel=True,Compute_Insulation=True,Compute_External_air=True)
pipe2.Generate_Mesh()

for box in pipe2.Cut_objects :
    Room.Cut(box)

pipe3 = uPipe.Straight_pipe(geompy=geompy,smesh=smesh,name='pipe3')

pipe3.set_dimension(shape='circular',diameter=0.3,pipe_thick=0.01,ins_thick=0.1,L= None,W=None,Outlet_normal=None, Inlet_position = [6,6,6], Outlet_position= [6,6,7],Length = None,Ext_air_size=0.2)
pipe3.External_air.set_mesh_parameter(n_cells_thick=3,n_cells_larg=10,cells_size_long = 0.2)
pipe3.Insulation.set_mesh_parameter(n_cells_thick=3,n_cells_larg=10,cells_size_long = 0.2)
pipe3.Steel.set_mesh_parameter(n_cells_thick=3,n_cells_larg=10,cells_size_long = 0.2)
pipe3.Internal_fluid.set_mesh_parameter(n_cells_thick=10,n_cells_larg=10,cells_size_long = 0.2)

pipe3.Generate_Geom(Compute_Internal_fluid=True,Compute_Steel=False,Compute_Insulation=False,Compute_External_air=False)
pipe3.Generate_Mesh(Compute_Steel=False,Compute_Insulation=False,Compute_External_air=False)

#for box in pipe3.Cut_objects :
    #Room.Cut(box)
    
    
Room.Partition()
Room.compute_mesh()
    
if salome.sg.hasDesktop():
  salome.sg.updateObjBrowser()
  

