import sys
import os
import csv
import math
import salome_user_function.Class_Functions as uCF
from salome.smesh import smeshBuilder
import  SMESH

def Vector_base(P1,P2) : 
	x = P2[0] - P1[0]
	y = P2[1] - P1[1]
	z = P2[2] - P1[2]
	
	return [x,y,z]
	
def norm(V) :
	normV = pow((pow(V[0],2) + pow(V[1],2) + pow(V[2],2)),1/2)
	return normV

def cross(V1, V2):
	c = [V1[1]*V2[2] - V1[2]*V2[1],V1[2]*V2[0] - V1[0]*V2[2],V1[0]*V2[1] - V1[1]*V2[0]]
	return c
	
def prod_scal(V1,V2) : 
	c = V1[0]*V2[0] + V1[1]*V2[1] + V1[2]*V2[2]
	return c
	
def proj_vector(V1,V2) : 
	c = prod_scal(V1,V2)/pow(norm(V2),2)
	X = V2[0] * c
	Y = V2[1] * c
	Z = V2[2] * c
	return [X,Y,Z]

def colin(V1,V2) : 
	if cross(V1,V2) == [0,0,0] :
		return True
	else :
		return False
		
def ortho(V1,V2) : 
	ortho_test = prod_scal(V1,V2)
	print('test_cross')
	print(cross(V1,V2))
	print(ortho_test)
	if ortho_test == 0.0 :
		return True 
	else :
		return False 
	
def Generate_Mesh(self) :
		smesh = self.smesh
		Mesh_1 = smesh.Mesh(self.Geom)
		Regular_1D_1 = Mesh_1.Segment()
		if self.Parent_object.Obj_type == 'Straight_pipe' :
			Local_Length_1 = Regular_1D_1.LocalLength(self.cells_size_long,None,1e-07)
		else : 
			Number_of_Segments_1 = Regular_1D_1.NumberOfSegments(math.ceil(math.pi*self.RC/(2*self.cells_size_long)))
			
		Quadrangle_2D_1 = Mesh_1.Quadrangle(algo=smeshBuilder.QUADRANGLE)
		
		Hexa_3D_1 = Mesh_1.Hexahedron(algo=smeshBuilder.Hexa)

		Regular_1D_2 = Mesh_1.Segment(geom=self.Line_1D1)
		Number_of_Segments_2 = Regular_1D_2.NumberOfSegments(self.n_cells_thick)
		
		Regular_1D_3 = Mesh_1.Segment(geom=self.Line_1D2)
		Number_of_Segments_3 = Regular_1D_3.NumberOfSegments(self.n_cells_larg)
		
		if self.Line_1D3 != None  : 
			Regular_1D_4 = Mesh_1.Segment(geom=self.Line_1D3)
			Number_of_Segments_3 = Regular_1D_3.NumberOfSegments(math.ceil(self.RC/self.cells_size_long))
			Sub_mesh_3 = Regular_1D_4.GetSubMesh()
			smesh.SetName(Sub_mesh_3, 'Sub-mesh_3')
		
		Sub_mesh_1 = Regular_1D_2.GetSubMesh()
		Sub_mesh_2 = Regular_1D_3.GetSubMesh()
		smesh.SetName(Sub_mesh_1, 'Sub-mesh_1')
		smesh.SetName(Sub_mesh_2, 'Sub-mesh_2')
		smesh.SetName(Mesh_1.GetMesh(), self.Name)
		isDone = Mesh_1.Compute()
		self.mesh = Mesh_1

def set_mesh_group_from_geom(self):        
		smesh=self.smesh #import the mesh builder
		
		#create the groups associated to the base object group
		for group in self.Group :
			aCriteria = []
			if group.type=="FACE" : #Detect if the group is face
				aCriterion = smesh.GetCriterion(SMESH.FACE, # type is face
												SMESH.FT_BelongToGeom, #Any Geom object can be used
												SMESH.FT_Undefined,
												group.group,
												SMESH.FT_Undefined,
												SMESH.FT_LogicalAND # And condition for selection
												)
				aCriteria.append(aCriterion)
				aFilter = smesh.GetFilterFromCriteria(aCriteria)
				aFilter.SetMesh(self.mesh.GetMesh())
				group.mesh = self.mesh.GroupOnFilter(SMESH.FACE, group.name, aFilter)
				
			
			if group.type=="SOLID" : #Detect if the group is face
				aCriterion = smesh.GetCriterion(SMESH.VOLUME, # type is face
												SMESH.FT_BelongToGeom, #Any Geom object can be used
												SMESH.FT_Undefined, # ? to be explained
												group.group,
												SMESH.FT_Undefined,
												SMESH.FT_LogicalAND # And condition for selection
												);
				aCriteria.append(aCriterion)
				aFilter = smesh.GetFilterFromCriteria(aCriteria)
				aFilter.SetMesh(self.mesh.GetMesh())
				group.mesh = self.mesh.GroupOnFilter(SMESH.VOLUME, group.name, aFilter)
		
		#Create a group composed by all the volume
		Volume_all = self.mesh.CreateEmptyGroup(SMESH.VOLUME, self.Name + '_volume')
		Volume_all.AddFrom(self.mesh.GetMesh())
		
		
def get_group_by_name(object,name):
	for group in object.Group :
		if name == group.name :
			return group
		
def export_Mesh(self,dumpPath=None):
		self.dumpPath = dumpPath
		filename=os.path.join(self.dumpPath,
								self.Name+'.med')
		try:
			os.makedirs(self.dumpPath)
		except:
			pass
		try :
			self.mesh.ExportMED(filename,
								auto_groups=0,
								version=41,
								overwrite=1,
								meshPart=None,
								autoDimension=1)
			print('mesh created : %s'%(filename))
			return filename
		except:
			print('ExportMED() failed. Invalid file name?')
			return None

class Pipes() :
	def __init__(self,geompy,smesh):
		self.__Names=[] #list of name of created pipes
		self.__Pipes = [] # list of Pipes object
		self.__n_Pipes=0 # Number of wall
		self.Cut_objects = []
		self.Partition_plane = []
		
		#geom and mesh builder
		self.__geompy=geompy
		self.__smesh=smesh
		
	#Function to select a pipe, the pipe object is created if not already existed
	def pipe(self,name):
		pipe_index=0
		if name not in self.__Names:
			self.__Pipes.append(Pipe(geompy=self.__geompy,smesh=self.__smesh,name=name))
			self.__Names.append(name)
			self.__n_Pipes += 1
	
		hood_index=self.__Names.index(name)
		
		return self.__Pipes[pipe_index] #Return the wall object
	
	def Generate_Pipe_from_csv(self,file_point) :
		
		file_input = file_point
		geompy = self.__geompy
		## Base coordonate
		O = geompy.MakeVertex(0, 0, 0)
		OX = geompy.MakeVectorDXDYDZ(1, 0, 0)
		OY = geompy.MakeVectorDXDYDZ(0, 1, 0)
		OZ = geompy.MakeVectorDXDYDZ(0, 0, 1)

		Box_cut_room = [] #list of shapes to to get the shape to be cutted inside the room.
		Pipe_plan = [] #list of plan for partition in the room.
		Pipe_return = [0,0]

		###Check the number of pipe to create inside the csv file
		with open(file_input) as csv_file:
			csv_reader = csv.reader(csv_file, delimiter=',')
			n_pipe = 0
			for row in csv_reader :
				test_n_pipe = len(row)/3
				if test_n_pipe > n_pipe :
					n_pipe = test_n_pipe
			csv_file.close	

		### Creation of the path 
		compt_pipe = 0
		while compt_pipe < n_pipe :
			X_csv = []
			Y_csv = []
			Z_csv = []
			sketch_list = []
			Box_tetra_list = []
			compt_point = 0
			Line_1D_list = []
			Line_1D_list2 = []
			
			### get the pipe data from the csv file
			with open(file_input) as csv_file:
				csv_reader = csv.reader(csv_file, delimiter=',')
				for row in csv_reader :
					if row[0+compt_pipe*3] != '' : 
						X_csv.append(row[0+compt_pipe*3])
						Y_csv.append(row[1+compt_pipe*3])
						Z_csv.append(row[2+compt_pipe*3])
				pipe_r = Y_csv[1]
				pipe_r = float(pipe_r)
				n_cells= int(Y_csv[0])
				size_cells = float(Z_csv[0])
				X_csv = [float(i) for i in X_csv[3:]]
				Y_csv = [float(i) for i in Y_csv[3:]]
				Z_csv = [float(i) for i in Z_csv[3:]]
				n_points = len(X_csv)
				csv_file.close
				
				RC = 2*pipe_r
				
			### Creation of the pipe if there is only 2 point (without coude)
			
			if n_points == 2 :
				points_sketch = []
				X=[]
				Y=[]
				Z=[]
				X = [i for i in X_csv[compt_point:]]
				Y = [i for i in Y_csv[compt_point:]]
				Z = [i for i in Z_csv[compt_point:]]
				
				###Detect the pipe orientation	
				comptX0 = 0					
				for i in X :
					if (comptX0+1) < len(X) :
						if X[comptX0] != X[comptX0+1] :
							break
						comptX0 = comptX0 +1
						
				comptY0 = 0 				
				for i in Y :
					if (comptY0+1) < len(Y) :
						if Y[comptY0] != Y[comptY0+1] :
							break
						comptY0 = comptY0 +1
					
				comptZ0 = 0				
				for i in Z :
					if(comptZ0+1) < len(Z) :
						if Z[comptZ0] != Z[comptZ0+1] :
							break
						comptZ0 = comptZ0 +1
					
				compt0 = min(comptX0,comptY0,comptZ0)
				
				###Create the path and base element
				
				if comptX0 == compt0 :
					if X[1] > X[0] : 
						begin_coordonate = geompy.MakeMarker(X_csv[0],Y_csv[0],Z_csv[0], 1, 0, 0, 0, 1, 0)
					elif X[1] < X[0] :
						begin_coordonate = geompy.MakeMarker(X_csv[0],Y_csv[0],Z_csv[0], -1, 0, 0, 0, 1, 0)
					sk = geompy.Sketcher2D()
					sk.addPoint(0,0)
					sk.addSegmentRelative(abs(X_csv[1]-X_csv[0])-RC,abs(Y_csv[1]-Y_csv[0]))
					
					signe = (X_csv[1]-X_csv[0])/(abs(X_csv[1]-X_csv[0]))
					Vertex_0 = geompy.MakeVertex(X_csv[0],Y_csv[0],Z_csv[0])
					Vertex_0p1 = geompy.MakeVertex(X_csv[1]-signe*RC,Y_csv[1],Z_csv[1])
					Vertex_0bisp1 = Vertex_0p1
					Vertex_1 = geompy.MakeVertex(X_csv[0],Y_csv[0]+pipe_r,Z_csv[0])
					Vertex_2 = geompy.MakeVertex(X_csv[0],Y_csv[0],Z_csv[0]+pipe_r)
					Vertex_3 = geompy.MakeVertex(X_csv[0],Y_csv[0]-pipe_r,Z_csv[0])
					Vertex_4 = geompy.MakeVertex(X_csv[0],Y_csv[0],Z_csv[0]-pipe_r)
					
					DX_inletbox = - signe*pipe_r
					DY_inletbox = 0.0
					DZ_inletbox = 0.0
					
					DX_outletbox = signe*pipe_r
					DY_outletbox = 0.0
					DZ_outletbox = 0.0
									
					Vertex_V0 = Vertex_0
					Vertex_V1 = geompy.MakeVertex(X_csv[1],Y_csv[1],Z_csv[1])
					
					Vector_rotate = geompy.MakeVector(Vertex_V0, Vertex_V1)
				
					geompy.addToStudy(Vector_rotate,'Vector_rotate')
					
					if X[comptX0+1] > X[comptX0] : 
						angle_rotate = -45
					elif X[comptX0+1] < X[comptX0] :
						angle_rotate = +45
					Vertex_1 = geompy.MakeRotation(Vertex_1, Vector_rotate, angle_rotate*math.pi/180.0)
					Vertex_2 = geompy.MakeRotation(Vertex_2, Vector_rotate, angle_rotate*math.pi/180.0)
					Vertex_3 = geompy.MakeRotation(Vertex_3, Vector_rotate, angle_rotate*math.pi/180.0)
					Vertex_4 = geompy.MakeRotation(Vertex_4, Vector_rotate, angle_rotate*math.pi/180.0)
					
					geompy.addToStudy(Vertex_0,'Vertex_0')
					geompy.addToStudy(Vertex_1,'Vertex_1')
					geompy.addToStudy(Vertex_2,'Vertex_2')
					geompy.addToStudy(Vertex_3,'Vertex_3')
					geompy.addToStudy(Vertex_4,'Vertex_4')
					
					Vertex_f1_ext = geompy.MakeVertex(X_csv[0],Y_csv[0]+3/2*pipe_r,Z_csv[0]-3/2*pipe_r)
					Vertex_f2_ext = geompy.MakeVertex(X_csv[0],Y_csv[0]+3/2*pipe_r,Z_csv[0]+3/2*pipe_r)
					Vertex_f3_ext = geompy.MakeVertex(X_csv[0],Y_csv[0]-3/2*pipe_r,Z_csv[0]+3/2*pipe_r)
					Vertex_f4_ext = geompy.MakeVertex(X_csv[0],Y_csv[0]-3/2*pipe_r,Z_csv[0]-3/2*pipe_r)
					
					geompy.addToStudy(Vertex_f1_ext,'Vertex_f1_ext')
					geompy.addToStudy(Vertex_f2_ext,'Vertex_f2_ext')
					geompy.addToStudy(Vertex_f3_ext,'Vertex_f3_ext')
					geompy.addToStudy(Vertex_f4_ext,'Vertex_f4_ext')
					
					Vertex_c1 = geompy.MakeVertex(X_csv[0],Y_csv[0]+1/2*pipe_r,Z_csv[0]-1/2*pipe_r)
					Vertex_c2 = geompy.MakeVertex(X_csv[0],Y_csv[0]+1/2*pipe_r,Z_csv[0]+1/2*pipe_r)
					Vertex_c3 = geompy.MakeVertex(X_csv[0],Y_csv[0]-1/2*pipe_r,Z_csv[0]+1/2*pipe_r)
					Vertex_c4 = geompy.MakeVertex(X_csv[0],Y_csv[0]-1/2*pipe_r,Z_csv[0]-1/2*pipe_r)
					
					Vertex_0bis = Vertex_0
					Vertex_1bis = Vertex_1
					Vertex_2bis = Vertex_2
					Vertex_3bis = Vertex_3
					Vertex_4bis = Vertex_4
			
					Vertex_V1bis = Vertex_V1
					Vertex_f1_extbis = Vertex_f1_ext
					Vertex_f2_extbis = Vertex_f2_ext
					Vertex_f3_extbis = Vertex_f3_ext
					Vertex_f4_extbis = Vertex_f4_ext
					
					Vertex_c1bis = Vertex_c1
					Vertex_c2bis = Vertex_c2
					Vertex_c3bis = Vertex_c3
					Vertex_c4bis = Vertex_c4
					
					Vertex_c1bisp1 = geompy.MakeTranslationTwoPoints(Vertex_c1bis,Vertex_0,Vertex_0p1)
					Vertex_c2bisp1 = geompy.MakeTranslationTwoPoints(Vertex_c2bis,Vertex_0,Vertex_0p1)
					Vertex_c3bisp1 = geompy.MakeTranslationTwoPoints(Vertex_c3bis,Vertex_0,Vertex_0p1)
					Vertex_c4bisp1 = geompy.MakeTranslationTwoPoints(Vertex_c4bis,Vertex_0,Vertex_0p1)
							

				elif comptY0 == compt0 :
					if Y[1] > Y[0] : 
						begin_coordonate = geompy.MakeMarker(X_csv[0],Y_csv[0],Z_csv[0], 1, 0, 0, 0, 1, 0)
					elif Y[1] < Y[0] :
						begin_coordonate = geompy.MakeMarker(X_csv[0],Y_csv[0],Z_csv[0], 1, 0, 0, 0, -1, 0)
					sk = geompy.Sketcher2D()
					sk.addPoint(0,0)
					sk.addSegmentRelative(abs(X_csv[1]-X_csv[0]),abs(Y_csv[1]-Y_csv[0])-RC)
					
					signe = (Y_csv[1]-Y_csv[0])/(abs(Y_csv[1]-Y_csv[0]))
					Vertex_0 = geompy.MakeVertex(X_csv[0],Y_csv[0],Z_csv[0])
					Vertex_0p1 = geompy.MakeVertex(X_csv[1],Y_csv[1]-signe*RC,Z_csv[1])
					Vertex_0bisp1 = Vertex_0p1
					Vertex_1 = geompy.MakeVertex(X_csv[0],Y_csv[0],Z_csv[0]+pipe_r)
					Vertex_2 = geompy.MakeVertex(X_csv[0]+pipe_r,Y_csv[0],Z_csv[0])
					Vertex_3 = geompy.MakeVertex(X_csv[0],Y_csv[0],Z_csv[0]-pipe_r)
					Vertex_4 = geompy.MakeVertex(X_csv[0]-pipe_r,Y_csv[0],Z_csv[0])
					
					DX_inletbox = 0.0
					DY_inletbox = - signe*pipe_r
					DZ_inletbox = 0.0
					
					DX_outletbox = 0.0
					DY_outletbox = signe*pipe_r
					DZ_outletbox = 0.0
									
					Vertex_V0 = Vertex_0
					Vertex_V1 = geompy.MakeVertex(X_csv[1],Y_csv[1],Z_csv[1])
					
					Vector_rotate = geompy.MakeVector(Vertex_V0, Vertex_V1)
				
					geompy.addToStudy(Vector_rotate,'Vector_rotate')
					
					if Y[comptY0+1] > Y[comptY0] : 
						angle_rotate = -45
					elif Y[comptY0+1] < Y[comptY0] :
						angle_rotate = +45
					Vertex_1 = geompy.MakeRotation(Vertex_1, Vector_rotate, angle_rotate*math.pi/180.0)
					Vertex_2 = geompy.MakeRotation(Vertex_2, Vector_rotate, angle_rotate*math.pi/180.0)
					Vertex_3 = geompy.MakeRotation(Vertex_3, Vector_rotate, angle_rotate*math.pi/180.0)
					Vertex_4 = geompy.MakeRotation(Vertex_4, Vector_rotate, angle_rotate*math.pi/180.0)
					
					geompy.addToStudy(Vertex_0,'Vertex_0')
					geompy.addToStudy(Vertex_1,'Vertex_1')
					geompy.addToStudy(Vertex_2,'Vertex_2')
					geompy.addToStudy(Vertex_3,'Vertex_3')
					geompy.addToStudy(Vertex_4,'Vertex_4')
					
					Vertex_f3_ext = geompy.MakeVertex(X_csv[0]+3/2*pipe_r,Y_csv[0],Z_csv[0]-3/2*pipe_r)
					Vertex_f2_ext = geompy.MakeVertex(X_csv[0]+3/2*pipe_r,Y_csv[0],Z_csv[0]+3/2*pipe_r)
					Vertex_f1_ext = geompy.MakeVertex(X_csv[0]-3/2*pipe_r,Y_csv[0],Z_csv[0]+3/2*pipe_r)
					Vertex_f4_ext = geompy.MakeVertex(X_csv[0]-3/2*pipe_r,Y_csv[0],Z_csv[0]-3/2*pipe_r)
					
					geompy.addToStudy(Vertex_f1_ext,'Vertex_f1_ext')
					geompy.addToStudy(Vertex_f2_ext,'Vertex_f2_ext')
					geompy.addToStudy(Vertex_f3_ext,'Vertex_f3_ext')
					geompy.addToStudy(Vertex_f4_ext,'Vertex_f4_ext')
					
					Vertex_c3 = geompy.MakeVertex(X_csv[0]+1/2*pipe_r,Y_csv[0],Z_csv[0]-1/2*pipe_r)
					Vertex_c2 = geompy.MakeVertex(X_csv[0]+1/2*pipe_r,Y_csv[0],Z_csv[0]+1/2*pipe_r)
					Vertex_c1 = geompy.MakeVertex(X_csv[0]-1/2*pipe_r,Y_csv[0],Z_csv[0]+1/2*pipe_r)
					Vertex_c4 = geompy.MakeVertex(X_csv[0]-1/2*pipe_r,Y_csv[0],Z_csv[0]-1/2*pipe_r)
					
					Vertex_0bis = Vertex_0
					Vertex_1bis = Vertex_1
					Vertex_2bis = Vertex_2
					Vertex_3bis = Vertex_3
					Vertex_4bis = Vertex_4
			
					Vertex_V1bis = Vertex_V1
					Vertex_f1_extbis = Vertex_f1_ext
					Vertex_f2_extbis = Vertex_f2_ext
					Vertex_f3_extbis = Vertex_f3_ext
					Vertex_f4_extbis = Vertex_f4_ext
					
					Vertex_c1bis = Vertex_c1
					Vertex_c2bis = Vertex_c2
					Vertex_c3bis = Vertex_c3
					Vertex_c4bis = Vertex_c4
					
					Vertex_c1bisp1 = geompy.MakeTranslationTwoPoints(Vertex_c1bis,Vertex_0,Vertex_0p1)
					Vertex_c2bisp1 = geompy.MakeTranslationTwoPoints(Vertex_c2bis,Vertex_0,Vertex_0p1)
					Vertex_c3bisp1 = geompy.MakeTranslationTwoPoints(Vertex_c3bis,Vertex_0,Vertex_0p1)
					Vertex_c4bisp1 = geompy.MakeTranslationTwoPoints(Vertex_c4bis,Vertex_0,Vertex_0p1)
					
					
					
				elif comptZ0 == compt0 :
					if Z[1] > Z[0] : 
						begin_coordonate = geompy.MakeMarker(X_csv[compt_point],Y_csv[compt_point],Z_csv[compt_point], 0, 0, 1, 1, 0, 0)
					elif Z[1] < Z[0] :
						begin_coordonate = geompy.MakeMarker(X_csv[compt_point],Y_csv[compt_point],Z_csv[compt_point], 0, 0, -1, 1, 0, 0)
					sk = geompy.Sketcher2D()
					sk.addPoint(0,0)
					sk.addSegmentRelative(abs(Z_csv[1]-Z_csv[0])-RC,abs(X_csv[1]-X_csv[0]))
					
					signe = (Z_csv[1]-Z_csv[0])/(abs(Z_csv[1]-Z_csv[0]))
					Vertex_0 = geompy.MakeVertex(X_csv[0],Y_csv[0],Z_csv[0])
					Vertex_0p1 = geompy.MakeVertex(X_csv[1],Y_csv[1],Z_csv[1]-signe*RC)
					Vertex_0bisp1 = Vertex_0p1
					Vertex_1 = geompy.MakeVertex(X_csv[0]+pipe_r,Y_csv[0],Z_csv[0])
					Vertex_2 = geompy.MakeVertex(X_csv[0],Y_csv[0]+pipe_r,Z_csv[0])
					Vertex_3 = geompy.MakeVertex(X_csv[0]-pipe_r,Y_csv[0],Z_csv[0])
					Vertex_4 = geompy.MakeVertex(X_csv[0],Y_csv[0]-pipe_r,Z_csv[0])
					
					DX_inletbox = 0.0
					DY_inletbox = 0.0
					DZ_inletbox = - signe*pipe_r
					
					DX_outletbox = 0.0
					DY_outletbox = 0.0
					DZ_outletbox = signe*pipe_r
									
					Vertex_V0 = Vertex_0
					Vertex_V1 = geompy.MakeVertex(X_csv[1],Y_csv[1],Z_csv[1])
					
					Vector_rotate = geompy.MakeVector(Vertex_V0, Vertex_V1)
				
					geompy.addToStudy(Vector_rotate,'Vector_rotate')
					
					if Z[comptZ0+1] > Z[comptZ0] : 
						angle_rotate = -45
					elif Z[comptZ0+1] < Z[comptZ0] :
						angle_rotate = +45
					Vertex_1 = geompy.MakeRotation(Vertex_1, Vector_rotate, angle_rotate*math.pi/180.0)
					Vertex_2 = geompy.MakeRotation(Vertex_2, Vector_rotate, angle_rotate*math.pi/180.0)
					Vertex_3 = geompy.MakeRotation(Vertex_3, Vector_rotate, angle_rotate*math.pi/180.0)
					Vertex_4 = geompy.MakeRotation(Vertex_4, Vector_rotate, angle_rotate*math.pi/180.0)
					
					geompy.addToStudy(Vertex_0,'Vertex_0')
					geompy.addToStudy(Vertex_1,'Vertex_1')
					geompy.addToStudy(Vertex_2,'Vertex_2')
					geompy.addToStudy(Vertex_3,'Vertex_3')
					geompy.addToStudy(Vertex_4,'Vertex_4')
					
					Vertex_f1_ext = geompy.MakeVertex(X_csv[0]+3/2*pipe_r,Y_csv[0]-3/2*pipe_r,Z_csv[0])
					Vertex_f2_ext = geompy.MakeVertex(X_csv[0]+3/2*pipe_r,Y_csv[0]+3/2*pipe_r,Z_csv[0])
					Vertex_f3_ext = geompy.MakeVertex(X_csv[0]-3/2*pipe_r,Y_csv[0]+3/2*pipe_r,Z_csv[0])
					Vertex_f4_ext = geompy.MakeVertex(X_csv[0]-3/2*pipe_r,Y_csv[0]-3/2*pipe_r,Z_csv[0])
					
					Vertex_c1 = geompy.MakeVertex(X_csv[0]+1/2*pipe_r,Y_csv[0]-1/2*pipe_r,Z_csv[0])
					Vertex_c2 = geompy.MakeVertex(X_csv[0]+1/2*pipe_r,Y_csv[0]+1/2*pipe_r,Z_csv[0])
					Vertex_c3 = geompy.MakeVertex(X_csv[0]-1/2*pipe_r,Y_csv[0]+1/2*pipe_r,Z_csv[0])
					Vertex_c4 = geompy.MakeVertex(X_csv[0]-1/2*pipe_r,Y_csv[0]-1/2*pipe_r,Z_csv[0])
					
					Vertex_0bis = Vertex_0
					Vertex_1bis = Vertex_1
					Vertex_2bis = Vertex_2
					Vertex_3bis = Vertex_3
					Vertex_4bis = Vertex_4
			
					Vertex_V1bis = Vertex_V1
					Vertex_f1_extbis = Vertex_f1_ext
					Vertex_f2_extbis = Vertex_f2_ext
					Vertex_f3_extbis = Vertex_f3_ext
					Vertex_f4_extbis = Vertex_f4_ext
					
					Vertex_c1bis = Vertex_c1
					Vertex_c2bis = Vertex_c2
					Vertex_c3bis = Vertex_c3
					Vertex_c4bis = Vertex_c4
					
					Vertex_c1bisp1 = geompy.MakeTranslationTwoPoints(Vertex_c1bis,Vertex_0,Vertex_0p1)
					Vertex_c2bisp1 = geompy.MakeTranslationTwoPoints(Vertex_c2bis,Vertex_0,Vertex_0p1)
					Vertex_c3bisp1 = geompy.MakeTranslationTwoPoints(Vertex_c3bis,Vertex_0,Vertex_0p1)
					Vertex_c4bisp1 = geompy.MakeTranslationTwoPoints(Vertex_c4bis,Vertex_0,Vertex_0p1)
				
				Skectch = sk.wire(begin_coordonate)
				geompy.addToStudy(Skectch,'skecth'+ str(0))
				sketch_list.append(Skectch)	
				
			### Here, case with number of points > 2 ( Pipe with coude)	
			else :
				while compt_point < n_points -2 :
					points_sketch = []
					X=[]
					Y=[]
					Z=[]
					
					X = [i for i in X_csv[compt_point:]]
					Y = [i for i in Y_csv[compt_point:]]
					Z = [i for i in Z_csv[compt_point:]]
						
					comptX1 = 0
					comptX0 = 0
					for i in X :
						if (comptX1+2) < len(X) :
							if X[comptX1+1] != X[comptX1+2] :
								break
							comptX1 = comptX1 +1
							
					for i in X :
						if (comptX0+1) < len(X) :
							if X[comptX0] != X[comptX0+1] :
								break
							comptX0 = comptX0 +1
							
					comptY1 = 0	
					comptY0 = 0 	
					for i in Y :
						if (comptY1+2) < len(Y) :
							if Y[comptY1+1] != Y[comptY1+2] :
								break
							comptY1 = comptY1 +1
							
					for i in Y :
						if (comptY0+1) < len(Y) :
							if Y[comptY0] != Y[comptY0+1] :
								break
							comptY0 = comptY0 +1
						
					comptZ1 = 0	
					comptZ0 = 0		
					for i in Z :
						if(comptZ1+2) < len(Z) :
							if Z[comptZ1+1] != Z[comptZ1+2] :
								break
							comptZ1 = comptZ1 +1
							
					for i in Z :
						if(comptZ0+1) < len(Z) :
							if Z[comptZ0] != Z[comptZ0+1] :
								break
							comptZ0 = comptZ0 +1
							
					compt0 = min(comptX0,comptY0,comptZ0) ### Pipe axes
					compt1 = min(comptX1,comptY1,comptZ1) ### pipe after coude axes
					print('point number ' + str(compt_point))
					if comptX0 == compt0 :
						print('comptX0 == compt0')
						if comptY1 == compt1 :
							print('comptY1 == compt1')
							if compt_point == 0 :
								print('compt_point == 0')
								if Y[comptY1+2] > Y[comptY1+1] :
									print('Y[comptY1+2] > Y[comptY1+1]')
									if X[comptX0+1] > X[comptX0] :
										print('X[comptX0+1] > X[comptX0]')
										begin_coordonate = geompy.MakeMarker(X_csv[compt_point],Y_csv[compt_point],Z_csv[compt_point], 1, 0, 0, 0, 1, 0)
										Box_tetra = geompy.MakeBoxDXDYDZ((RC + 3*pipe_r/2 +0.2) ,(RC + 3*pipe_r/2+0.2) ,3*pipe_r)
										geompy.TranslateDXDYDZ(Box_tetra,-(RC + 3*pipe_r/2) /2,-(RC + 3*pipe_r/2) /2,-3*pipe_r/2)
										geompy.TranslateDXDYDZ(Box_tetra,X_csv[compt_point+1]-((RC/2) - (0.75*pipe_r)),Y_csv[compt_point+1]+((RC/2) - (0.75*pipe_r) - 0.2) ,Z_csv[compt_point+1])
										geompy.addToStudy(Box_tetra,'Box_tetra'+str(compt_point) + str(comptX0) + str(comptY0) +str(comptZ0) + str(comptX1) + str(comptY1) + str(comptZ1))
										Box_tetra_list.append(Box_tetra)

									elif X[comptX0+1] < X[comptX0] :
										print('X[comptX0+1] < X[comptX0]')
										begin_coordonate = geompy.MakeMarker(X_csv[compt_point],Y_csv[compt_point],Z_csv[compt_point], -1, 0, 0, 0, 1, 0)
										Box_tetra = geompy.MakeBoxDXDYDZ((RC + 3*pipe_r/2 +0.2) ,(RC + 3*pipe_r/2+0.2) ,3*pipe_r)
										geompy.TranslateDXDYDZ(Box_tetra,-(RC + 3*pipe_r/2) /2,-(RC + 3*pipe_r/2) /2,-3*pipe_r/2)
										geompy.TranslateDXDYDZ(Box_tetra,X_csv[compt_point+1]+((RC/2) - (0.75*pipe_r) - 0.2) ,Y_csv[compt_point+1]+((RC/2) - (0.75*pipe_r) - 0.2) ,Z_csv[compt_point+1])
										geompy.addToStudy(Box_tetra,'Box_tetra'+str(compt_point) + str(comptX0) + str(comptY0) +str(comptZ0) + str(comptX1) + str(comptY1) + str(comptZ1))
										Box_tetra_list.append(Box_tetra)
								
								elif Y[comptY1+2] < Y[comptY1+1] :
									print('Y[comptY1+2] < Y[comptY1+1]')
									if X[comptX0+1] > X[comptX0] : 
										print('X[comptX0+1] > X[comptX0]')
										begin_coordonate = geompy.MakeMarker(X_csv[compt_point],Y_csv[compt_point],Z_csv[compt_point], 1, 0, 0, 0, -1, 0)
										Box_tetra = geompy.MakeBoxDXDYDZ((RC + 3*pipe_r/2 +0.2) ,(RC + 3*pipe_r/2+0.2) ,3*pipe_r)
										geompy.TranslateDXDYDZ(Box_tetra,-(RC + 3*pipe_r/2) /2,-(RC + 3*pipe_r/2) /2,-3*pipe_r/2)
										geompy.TranslateDXDYDZ(Box_tetra,X_csv[compt_point+1]-((RC/2) - (0.75*pipe_r)),Y_csv[compt_point+1]-((RC/2) - (0.75*pipe_r)),Z_csv[compt_point+1])
										geompy.addToStudy(Box_tetra,'Box_tetra'+str(compt_point) + str(comptX0) + str(comptY0) +str(comptZ0) + str(comptX1) + str(comptY1) + str(comptZ1))
										Box_tetra_list.append(Box_tetra)
									elif X[comptX0+1] < X[comptX0] : 
										print('X[comptX0+1] < X[comptX0]')
										begin_coordonate = geompy.MakeMarker(X_csv[compt_point],Y_csv[compt_point],Z_csv[compt_point], -1, 0, 0, 0, -1, 0)
										Box_tetra = geompy.MakeBoxDXDYDZ((RC + 3*pipe_r/2 +0.2) ,(RC + 3*pipe_r/2+0.2) ,3*pipe_r)
										geompy.TranslateDXDYDZ(Box_tetra,-(RC + 3*pipe_r/2) /2,-(RC + 3*pipe_r/2) /2,-3*pipe_r/2)
										geompy.TranslateDXDYDZ(Box_tetra,X_csv[compt_point+1]+((RC/2) - (0.75*pipe_r) - 0.2) ,Y_csv[compt_point+1]-((RC/2) - (0.75*pipe_r)),Z_csv[compt_point+1])
										geompy.addToStudy(Box_tetra,'Box_tetra'+str(compt_point) + str(comptX0) + str(comptY0) +str(comptZ0) + str(comptX1) + str(comptY1) + str(comptZ1))
										Box_tetra_list.append(Box_tetra)

								sk = geompy.Sketcher2D()
								sk.addPoint(0,0)
								sk.addSegmentRelative(abs(X_csv[compt_point+1]-X_csv[compt_point])-RC,abs(Y_csv[compt_point+1]-Y_csv[compt_point]))

							else :
								if Y[comptY1+2] > Y[comptY1+1] :
									print('Y[comptY1+2] > Y[comptY1+1]')
									if X[comptX0+1] > X[comptX0] : 
										print('X[comptX0+1] > X[comptX0]')
										begin_coordonate = geompy.MakeMarker(X_csv[compt_point+1],Y_csv[compt_point+1],Z_csv[compt_point+1], 1, 0, 0, 0, 1, 0)
										Box_tetra = geompy.MakeBoxDXDYDZ((RC + 3*pipe_r/2 +0.2) ,(RC + 3*pipe_r/2+0.2) ,3*pipe_r)
										geompy.TranslateDXDYDZ(Box_tetra,-(RC + 3*pipe_r/2) /2,-(RC + 3*pipe_r/2) /2,-3*pipe_r/2)
										geompy.TranslateDXDYDZ(Box_tetra,X_csv[compt_point+1]-((RC/2) - (0.75*pipe_r)),Y_csv[compt_point+1]+((RC/2) - (0.75*pipe_r) - 0.2) ,Z_csv[compt_point+1])
										geompy.addToStudy(Box_tetra,'Box_tetra'+str(compt_point) + str(comptX0) + str(comptY0) +str(comptZ0) + str(comptX1) + str(comptY1) + str(comptZ1))
										Box_tetra_list.append(Box_tetra)
									elif X[comptX0+1] < X[comptX0] : 
										print('X[comptX0+1] < X[comptX0]')
										begin_coordonate = geompy.MakeMarker(X_csv[compt_point+1],Y_csv[compt_point+1],Z_csv[compt_point+1], -1, 0, 0, 0, 1, 0)
										Box_tetra = geompy.MakeBoxDXDYDZ((RC + 3*pipe_r/2 +0.2) ,(RC + 3*pipe_r/2+0.2) ,3*pipe_r)
										geompy.TranslateDXDYDZ(Box_tetra,-(RC + 3*pipe_r/2) /2,-(RC + 3*pipe_r/2) /2,-3*pipe_r/2)
										geompy.TranslateDXDYDZ(Box_tetra,X_csv[compt_point+1]+((RC/2) - (0.75*pipe_r) - 0.2) ,Y_csv[compt_point+1]+((RC/2) - (0.75*pipe_r) - 0.2) ,Z_csv[compt_point+1])
										geompy.addToStudy(Box_tetra,'Box_tetra'+str(compt_point) + str(comptX0) + str(comptY0) +str(comptZ0) + str(comptX1) + str(comptY1) + str(comptZ1))
										Box_tetra_list.append(Box_tetra)
								elif Y[comptY1+2] < Y[comptY1+1] :
									print('Y[comptY1+2] < Y[comptY1+1]')
									if X[comptX0+1] > X[comptX0] : 
										print('X[comptX0+1] > X[comptX0]')
										begin_coordonate = geompy.MakeMarker(X_csv[compt_point+1],Y_csv[compt_point+1],Z_csv[compt_point+1], 1, 0, 0, 0, -1, 0)
										Box_tetra = geompy.MakeBoxDXDYDZ((RC + 3*pipe_r/2 +0.2) ,(RC + 3*pipe_r/2+0.2) ,3*pipe_r)
										geompy.TranslateDXDYDZ(Box_tetra,-(RC + 3*pipe_r/2) /2,-(RC + 3*pipe_r/2) /2,-3*pipe_r/2)
										geompy.TranslateDXDYDZ(Box_tetra,X_csv[compt_point+1]-((RC/2) - (0.75*pipe_r)),Y_csv[compt_point+1]-((RC/2) - (0.75*pipe_r)),Z_csv[compt_point+1])
										geompy.addToStudy(Box_tetra,'Box_tetra'+str(compt_point) + str(comptX0) + str(comptY0) +str(comptZ0) + str(comptX1) + str(comptY1) + str(comptZ1))
										Box_tetra_list.append(Box_tetra)
									elif X[comptX0+1] < X[comptX0] : 
										print('X[comptX0+1] < X[comptX0]')
										begin_coordonate = geompy.MakeMarker(X_csv[compt_point+1],Y_csv[compt_point+1],Z_csv[compt_point+1], -1, 0, 0, 0, -1, 0)
										Box_tetra = geompy.MakeBoxDXDYDZ((RC + 3*pipe_r/2 +0.2) ,(RC + 3*pipe_r/2+0.2) ,3*pipe_r)
										geompy.TranslateDXDYDZ(Box_tetra,-(RC + 3*pipe_r/2) /2,-(RC + 3*pipe_r/2) /2,-3*pipe_r/2)
										geompy.TranslateDXDYDZ(Box_tetra,X_csv[compt_point+1]+((RC/2) - (0.75*pipe_r) - 0.2) ,Y_csv[compt_point+1]-((RC/2) - (0.75*pipe_r)),Z_csv[compt_point+1])
										geompy.addToStudy(Box_tetra,'Box_tetra'+str(compt_point) + str(comptX0) + str(comptY0) +str(comptZ0) + str(comptX1) + str(comptY1) + str(comptZ1))
										Box_tetra_list.append(Box_tetra)

								sk = geompy.Sketcher2D()
								sk.addPoint(-RC,0)
								
							sk.addArcRadiusLength(RC, 90.000000)
							sk.addSegmentRelative(abs(X_csv[compt_point+2]-X_csv[compt_point+1]),abs(Y_csv[compt_point+2]-Y_csv[compt_point+1])-2*RC)
							Skectch = sk.wire(begin_coordonate)
						
						elif comptZ1 == compt1 :
							print('comptZ1 == compt1')
							if compt_point == 0 :
								print('compt_point == 0')
								if Z[comptZ1+2] > Z[comptZ1+1] :
									print('Z[comptZ1+2] > Z[comptZ1+1]')
									if X[comptX0+1] > X[comptX0] : 
										print('X[comptX0+1] > X[comptX0]')
										begin_coordonate = geompy.MakeMarker(X_csv[compt_point],Y_csv[compt_point],Z_csv[compt_point], 1, 0, 0, 0, 0, 1)
										Box_tetra = geompy.MakeBoxDXDYDZ((RC + 3*pipe_r/2 + 0.2) ,3*pipe_r,(RC + 3*pipe_r/2 + 0.2) )
										geompy.TranslateDXDYDZ(Box_tetra,-(RC + 3*pipe_r/2) /2,-3*pipe_r/2,-(RC + 3*pipe_r/2) /2)
										geompy.TranslateDXDYDZ(Box_tetra,X_csv[compt_point+1]-((RC/2) - (0.75*pipe_r)),Y_csv[compt_point+1],Z_csv[compt_point+1]+((RC/2) - (0.75*pipe_r) - 0.2) )
										geompy.addToStudy(Box_tetra,'Box_tetra'+str(compt_point) + str(comptX0) + str(comptY0) +str(comptZ0) + str(comptX1) + str(comptY1) + str(comptZ1))
										Box_tetra_list.append(Box_tetra)
										
									elif X[comptX0+1] < X[comptX0] : 
										print('X[comptX0+1] < X[comptX0]')
										begin_coordonate = geompy.MakeMarker(X_csv[compt_point],Y_csv[compt_point],Z_csv[compt_point], -1, 0, 0, 0, 0, 1)
										Box_tetra = geompy.MakeBoxDXDYDZ((RC + 3*pipe_r/2 + 0.2) ,3*pipe_r,(RC + 3*pipe_r/2 + 0.2) )
										geompy.TranslateDXDYDZ(Box_tetra,-(RC + 3*pipe_r/2) /2,-3*pipe_r/2,-(RC + 3*pipe_r/2) /2)
										geompy.TranslateDXDYDZ(Box_tetra,X_csv[compt_point+1]+((RC/2) - (0.75*pipe_r) - 0.2) ,Y_csv[compt_point+1],Z_csv[compt_point+1]+((RC/2) - (0.75*pipe_r) - 0.2) )
										geompy.addToStudy(Box_tetra,'Box_tetra'+str(compt_point) + str(comptX0) + str(comptY0) +str(comptZ0) + str(comptX1) + str(comptY1) + str(comptZ1))
										Box_tetra_list.append(Box_tetra)
								elif Z[comptZ1+2] < Z[comptZ1+1] :
									print('Z[comptZ1+2] < Z[comptZ1+1]')
									if X[comptX0+1] > X[comptX0] : 
										print('X[comptX0+1] > X[comptX0]')
										begin_coordonate = geompy.MakeMarker(X_csv[compt_point],Y_csv[compt_point],Z_csv[compt_point], 1, 0, 0, 0, 0, -1)
										Box_tetra = geompy.MakeBoxDXDYDZ((RC + 3*pipe_r/2 + 0.2) ,3*pipe_r,(RC + 3*pipe_r/2 + 0.2) )
										geompy.TranslateDXDYDZ(Box_tetra,-(RC + 3*pipe_r/2) /2,-3*pipe_r/2,-(RC + 3*pipe_r/2) /2)
										geompy.TranslateDXDYDZ(Box_tetra,X_csv[compt_point+1]-((RC/2) - (0.75*pipe_r)),Y_csv[compt_point+1],Z_csv[compt_point+1]-((RC/2) - (0.75*pipe_r)))
										geompy.addToStudy(Box_tetra,'Box_tetra'+str(compt_point) + str(comptX0) + str(comptY0) +str(comptZ0) + str(comptX1) + str(comptY1) + str(comptZ1))
										Box_tetra_list.append(Box_tetra)
										
									elif X[comptX0+1] < X[comptX0] :
										print('X[comptX0+1] < X[comptX0]')
										begin_coordonate = geompy.MakeMarker(X_csv[compt_point],Y_csv[compt_point],Z_csv[compt_point], -1, 0, 0, 0, 0, -1)
										Box_tetra = geompy.MakeBoxDXDYDZ((RC + 3*pipe_r/2 + 0.2) ,3*pipe_r,(RC + 3*pipe_r/2 + 0.2) )
										geompy.TranslateDXDYDZ(Box_tetra,-(RC + 3*pipe_r/2) /2,-3*pipe_r/2,-(RC + 3*pipe_r/2) /2)
										geompy.TranslateDXDYDZ(Box_tetra,X_csv[compt_point+1]+((RC/2) - (0.75*pipe_r) - 0.2) ,Y_csv[compt_point+1],Z_csv[compt_point+1]-((RC/2) - (0.75*pipe_r)))
										geompy.addToStudy(Box_tetra,'Box_tetra'+str(compt_point) + str(comptX0) + str(comptY0) +str(comptZ0) + str(comptX1) + str(comptY1) + str(comptZ1))
										Box_tetra_list.append(Box_tetra)
										
								sk = geompy.Sketcher2D()
								sk.addPoint(0,0)
								sk.addSegmentRelative(abs(X_csv[compt_point+1]-X_csv[compt_point])-RC,abs(Z_csv[compt_point+1]-Z_csv[compt_point]))
								
							else : 
								if Z[comptZ1+2] > Z[comptZ1+1] :
									print('Z[comptZ1+2] > Z[comptZ1+1]')
									if X[comptX0+1] > X[comptX0] : 
										print('X[comptX0+1] > X[comptX0]')
										begin_coordonate = geompy.MakeMarker(X_csv[compt_point+1],Y_csv[compt_point+1],Z_csv[compt_point+1], 1, 0, 0, 0, 0, 1)
										Box_tetra = geompy.MakeBoxDXDYDZ((RC + 3*pipe_r/2 + 0.2) ,3*pipe_r,(RC + 3*pipe_r/2 + 0.2) )
										geompy.TranslateDXDYDZ(Box_tetra,-(RC + 3*pipe_r/2) /2,-3*pipe_r/2,-(RC + 3*pipe_r/2) /2)
										geompy.TranslateDXDYDZ(Box_tetra,X_csv[compt_point+1]-((RC/2) - (0.75*pipe_r)),Y_csv[compt_point+1],Z_csv[compt_point+1]+((RC/2) - (0.75*pipe_r) - 0.2) )
										geompy.addToStudy(Box_tetra,'Box_tetra'+str(compt_point) + str(comptX0) + str(comptY0) +str(comptZ0) + str(comptX1) + str(comptY1) + str(comptZ1))
										Box_tetra_list.append(Box_tetra)
									elif X[comptX0+1] < X[comptX0] :
										print('[comptX0+1] < X[comptX0]')
										begin_coordonate = geompy.MakeMarker(X_csv[compt_point+1],Y_csv[compt_point+1],Z_csv[compt_point+1], -1, 0, 0, 0, 0, 1)
										Box_tetra = geompy.MakeBoxDXDYDZ((RC + 3*pipe_r/2 + 0.2) ,3*pipe_r,(RC + 3*pipe_r/2 + 0.2) )
										geompy.TranslateDXDYDZ(Box_tetra,-(RC + 3*pipe_r/2) /2,-3*pipe_r/2,-(RC + 3*pipe_r/2) /2)
										geompy.TranslateDXDYDZ(Box_tetra,X_csv[compt_point+1]+((RC/2) - (0.75*pipe_r) - 0.2) ,Y_csv[compt_point+1],Z_csv[compt_point+1]+((RC/2) - (0.75*pipe_r) - 0.2) )
										geompy.addToStudy(Box_tetra,'Box_tetra'+str(compt_point) + str(comptX0) + str(comptY0) +str(comptZ0) + str(comptX1) + str(comptY1) + str(comptZ1))
										Box_tetra_list.append(Box_tetra)
								elif Z[comptZ1+2] < Z[comptZ1+1] :
									print('Z[comptZ1+2] < Z[comptZ1+1]')
									if X[comptX0+1] > X[comptX0] : 
										print('X[comptX0+1] > X[comptX0]')
										begin_coordonate = geompy.MakeMarker(X_csv[compt_point+1],Y_csv[compt_point+1],Z_csv[compt_point+1], 1, 0, 0, 0, 0, -1)
										Box_tetra = geompy.MakeBoxDXDYDZ((RC + 3*pipe_r/2 + 0.2) ,3*pipe_r,(RC + 3*pipe_r/2 + 0.2) )
										geompy.TranslateDXDYDZ(Box_tetra,-(RC + 3*pipe_r/2) /2,-3*pipe_r/2,-(RC + 3*pipe_r/2) /2)
										geompy.TranslateDXDYDZ(Box_tetra,X_csv[compt_point+1]-((RC/2) - (0.75*pipe_r)),Y_csv[compt_point+1],Z_csv[compt_point+1]-((RC/2) - (0.75*pipe_r)))
										geompy.addToStudy(Box_tetra,'Box_tetra'+str(compt_point) + str(comptX0) + str(comptY0) +str(comptZ0) + str(comptX1) + str(comptY1) + str(comptZ1))
										Box_tetra_list.append(Box_tetra)
									elif X[comptX0+1] < X[comptX0] :
										print('X[comptX0+1] < X[comptX0]')
										begin_coordonate = geompy.MakeMarker(X_csv[compt_point+1],Y_csv[compt_point+1],Z_csv[compt_point+1], -1, 0, 0, 0, 0, -1)
										Box_tetra = geompy.MakeBoxDXDYDZ((RC + 3*pipe_r/2 + 0.2) ,3*pipe_r,(RC + 3*pipe_r/2 + 0.2) )
										geompy.TranslateDXDYDZ(Box_tetra,-(RC + 3*pipe_r/2) /2,-3*pipe_r/2,-(RC + 3*pipe_r/2) /2)
										geompy.TranslateDXDYDZ(Box_tetra,X_csv[compt_point+1]+((RC/2) - (0.75*pipe_r) - 0.2) ,Y_csv[compt_point+1],Z_csv[compt_point+1]-((RC/2) - (0.75*pipe_r)))
										geompy.addToStudy(Box_tetra,'Box_tetra'+str(compt_point) + str(comptX0) + str(comptY0) +str(comptZ0) + str(comptX1) + str(comptY1) + str(comptZ1))
										Box_tetra_list.append(Box_tetra)
								sk = geompy.Sketcher2D()
								sk.addPoint(-RC,0)
									
							sk.addArcRadiusLength(RC, 90.000000)
							sk.addSegmentRelative(abs(X_csv[compt_point+2]-X_csv[compt_point+1]),abs(Z_csv[compt_point+2]-Z_csv[compt_point+1])-2*RC)
							Skectch = sk.wire(begin_coordonate)
						
					elif comptY0 == compt0 :
						print('comptY0 == compt0')
						if comptX1 == compt1 :
							print('comptX1 == compt1')
							if compt_point == 0 :
								print('compt_point == 0')
								if X[comptX1+2] > X[comptX1+1] : 
									print('X[comptX1+2] > X[comptX1+1]')
									if Y[comptY0+1] > Y[comptY0] : 
										print('Y[comptY0+1] > Y[comptY0]')
										begin_coordonate = geompy.MakeMarker(X_csv[compt_point],Y_csv[compt_point],Z_csv[compt_point], 0, 1, 0, 1, 0, 0)
										Box_tetra = geompy.MakeBoxDXDYDZ((RC + 3*pipe_r/2 +0.2) ,(RC + 3*pipe_r/2+0.2) ,3*pipe_r)
										geompy.TranslateDXDYDZ(Box_tetra,-(RC + 3*pipe_r/2) /2,-(RC + 3*pipe_r/2) /2,-3*pipe_r/2)
										geompy.TranslateDXDYDZ(Box_tetra,X_csv[compt_point+1]+((RC/2) - (0.75*pipe_r) - 0.2) ,Y_csv[compt_point+1]-((RC/2) - (0.75*pipe_r)),Z_csv[compt_point+1])
										geompy.addToStudy(Box_tetra,'Box_tetra'+str(compt_point) + str(comptX0) + str(comptY0) +str(comptZ0) + str(comptX1) + str(comptY1) + str(comptZ1))
										Box_tetra_list.append(Box_tetra)
										
									elif Y[comptY0+1] < Y[comptY0] :
										print('Y[comptY0+1] < Y[comptY0]')
										begin_coordonate = geompy.MakeMarker(X_csv[compt_point],Y_csv[compt_point],Z_csv[compt_point], 0, -1, 0, 1, 0, 0)
										Box_tetra = geompy.MakeBoxDXDYDZ((RC + 3*pipe_r/2 +0.2) ,(RC + 3*pipe_r/2+0.2) ,3*pipe_r)
										geompy.TranslateDXDYDZ(Box_tetra,-(RC + 3*pipe_r/2) /2,-(RC + 3*pipe_r/2) /2,-3*pipe_r/2)
										geompy.TranslateDXDYDZ(Box_tetra,X_csv[compt_point+1]+((RC/2) - (0.75*pipe_r) - 0.2) ,Y_csv[compt_point+1]+((RC/2) - (0.75*pipe_r) - 0.2) ,Z_csv[compt_point+1])
										geompy.addToStudy(Box_tetra,'Box_tetra'+str(compt_point) + str(comptX0) + str(comptY0) +str(comptZ0) + str(comptX1) + str(comptY1) + str(comptZ1))
										Box_tetra_list.append(Box_tetra)
										
								elif X[comptX1+2] < X[comptX1+1] :
									print('X[comptX1+2] < X[comptX1+1]')
									if Y[comptY0+1] > Y[comptY0] : 
										print('Y[comptY0+1] > Y[comptY0]')
										begin_coordonate = geompy.MakeMarker(X_csv[compt_point],Y_csv[compt_point],Z_csv[compt_point], 0, 1, 0, -1, 0, 0)
										Box_tetra = geompy.MakeBoxDXDYDZ((RC + 3*pipe_r/2 +0.2) ,(RC + 3*pipe_r/2+0.2) ,3*pipe_r)
										geompy.TranslateDXDYDZ(Box_tetra,-(RC + 3*pipe_r/2) /2,-(RC + 3*pipe_r/2) /2,-3*pipe_r/2)
										geompy.TranslateDXDYDZ(Box_tetra,X_csv[compt_point+1]-((RC/2) - (0.75*pipe_r)),Y_csv[compt_point+1]-((RC/2) - (0.75*pipe_r)),Z_csv[compt_point+1])
										geompy.addToStudy(Box_tetra,'Box_tetra'+str(compt_point) + str(comptX0) + str(comptY0) +str(comptZ0) + str(comptX1) + str(comptY1) + str(comptZ1))
										Box_tetra_list.append(Box_tetra)
									elif Y[comptY0+1] < Y[comptY0] :
										print('Y[comptY0+1] < Y[comptY0]')
										begin_coordonate = geompy.MakeMarker(X_csv[compt_point],Y_csv[compt_point],Z_csv[compt_point], 0, -1, 0, -1, 0, 0)
										Box_tetra = geompy.MakeBoxDXDYDZ((RC + 3*pipe_r/2 +0.2) ,(RC + 3*pipe_r/2+0.2) ,3*pipe_r)
										geompy.TranslateDXDYDZ(Box_tetra,-(RC + 3*pipe_r/2) /2,-(RC + 3*pipe_r/2) /2,-3*pipe_r/2)
										geompy.TranslateDXDYDZ(Box_tetra,X_csv[compt_point+1]-((RC/2) - (0.75*pipe_r)),Y_csv[compt_point+1]+((RC/2) - (0.75*pipe_r) - 0.2) ,Z_csv[compt_point+1])
										geompy.addToStudy(Box_tetra,'Box_tetra'+str(compt_point) + str(comptX0) + str(comptY0) +str(comptZ0) + str(comptX1) + str(comptY1) + str(comptZ1))
										Box_tetra_list.append(Box_tetra)
								sk = geompy.Sketcher2D()
								sk.addPoint(0,0)
								sk.addSegmentRelative(abs(Y_csv[compt_point+1]-Y_csv[compt_point])-RC,abs(X_csv[compt_point+1]-X_csv[compt_point]))
								
							else :
								if X[comptX1+2] > X[comptX1+1] : 
									print('X[comptX1+2] > X[comptX1+1]')
									if Y[comptY0+1] > Y[comptY0] : 
										print('Y[comptY0+1] > Y[comptY0]')
										begin_coordonate = geompy.MakeMarker(X_csv[compt_point+1],Y_csv[compt_point+1],Z_csv[compt_point+1], 0, 1, 0, 1, 0, 0)
										Box_tetra = geompy.MakeBoxDXDYDZ((RC + 3*pipe_r/2 +0.2) ,(RC + 3*pipe_r/2+0.2) ,3*pipe_r)
										geompy.TranslateDXDYDZ(Box_tetra,-(RC + 3*pipe_r/2) /2,-(RC + 3*pipe_r/2) /2,-3*pipe_r/2)
										geompy.TranslateDXDYDZ(Box_tetra,X_csv[compt_point+1]+((RC/2) - (0.75*pipe_r) - 0.2) ,Y_csv[compt_point+1]-((RC/2) - (0.75*pipe_r)),Z_csv[compt_point+1])
										geompy.addToStudy(Box_tetra,'Box_tetra'+str(compt_point) + str(comptX0) + str(comptY0) +str(comptZ0) + str(comptX1) + str(comptY1) + str(comptZ1))
										Box_tetra_list.append(Box_tetra)
									elif Y[comptY0+1] < Y[comptY0] :
										print('Y[comptY0+1] < Y[comptY0]')
										begin_coordonate = geompy.MakeMarker(X_csv[compt_point+1],Y_csv[compt_point+1],Z_csv[compt_point+1], 0, -1, 0, 1, 0, 0)
										Box_tetra = geompy.MakeBoxDXDYDZ((RC + 3*pipe_r/2 +0.2) ,(RC + 3*pipe_r/2+0.2) ,3*pipe_r)
										geompy.TranslateDXDYDZ(Box_tetra,-(RC + 3*pipe_r/2) /2,-(RC + 3*pipe_r/2) /2,-3*pipe_r/2)
										geompy.TranslateDXDYDZ(Box_tetra,X_csv[compt_point+1]+((RC/2) - (0.75*pipe_r) - 0.2) ,Y_csv[compt_point+1]+((RC/2) - (0.75*pipe_r) - 0.2) ,Z_csv[compt_point+1])
										geompy.addToStudy(Box_tetra,'Box_tetra'+str(compt_point) + str(comptX0) + str(comptY0) +str(comptZ0) + str(comptX1) + str(comptY1) + str(comptZ1))
										Box_tetra_list.append(Box_tetra)
								elif X[comptX1+2] < X[comptX1+1] :
									print('X[comptX1+2] < X[comptX1+1]')
									if Y[comptY0+1] > Y[comptY0] : 
										print('Y[comptY0+1] > Y[comptY0]')
										begin_coordonate = geompy.MakeMarker(X_csv[compt_point+1],Y_csv[compt_point+1],Z_csv[compt_point+1], 0, 1, 0, -1, 0, 0)
										Box_tetra = geompy.MakeBoxDXDYDZ((RC + 3*pipe_r/2 +0.2) ,(RC + 3*pipe_r/2+0.2) ,3*pipe_r)
										geompy.TranslateDXDYDZ(Box_tetra,-(RC + 3*pipe_r/2) /2,-(RC + 3*pipe_r/2) /2,-3*pipe_r/2)
										geompy.TranslateDXDYDZ(Box_tetra,X_csv[compt_point+1]-((RC/2) - (0.75*pipe_r)),Y_csv[compt_point+1]-((RC/2) - (0.75*pipe_r)),Z_csv[compt_point+1])
										geompy.addToStudy(Box_tetra,'Box_tetra'+str(compt_point) + str(comptX0) + str(comptY0) +str(comptZ0) + str(comptX1) + str(comptY1) + str(comptZ1))
										Box_tetra_list.append(Box_tetra)
									elif Y[comptY0+1] < Y[comptY0] :
										print('Y[comptY0+1] < Y[comptY0]')
										begin_coordonate = geompy.MakeMarker(X_csv[compt_point+1],Y_csv[compt_point+1],Z_csv[compt_point+1], 0, -1, 0, -1, 0, 0)
										Box_tetra = geompy.MakeBoxDXDYDZ((RC + 3*pipe_r/2 +0.2) ,(RC + 3*pipe_r/2+0.2) ,3*pipe_r)
										geompy.TranslateDXDYDZ(Box_tetra,-(RC + 3*pipe_r/2) /2,-(RC + 3*pipe_r/2) /2,-3*pipe_r/2)
										geompy.TranslateDXDYDZ(Box_tetra,X_csv[compt_point+1]-((RC/2) - (0.75*pipe_r)),Y_csv[compt_point+1]+((RC/2) - (0.75*pipe_r) - 0.2) ,Z_csv[compt_point+1])
										geompy.addToStudy(Box_tetra,'Box_tetra'+str(compt_point) + str(comptX0) + str(comptY0) +str(comptZ0) + str(comptX1) + str(comptY1) + str(comptZ1))
										Box_tetra_list.append(Box_tetra)
								sk = geompy.Sketcher2D()
								sk.addPoint(-RC,0)
								
							sk.addArcRadiusLength(RC, 90.000000)
							sk.addSegmentRelative(abs(Y_csv[compt_point+2]-Y_csv[compt_point+1]),abs(X_csv[compt_point+2]-X_csv[compt_point+1])-2*RC)
							Skectch = sk.wire(begin_coordonate)
							
						elif comptZ1 == compt1 :
							print('comptZ1 == compt1')
							if compt_point == 0 :
								print('compt_point == 0')
								if Z[comptZ1+2] > Z[comptZ1+1] : 
									print('Z[comptZ1+2] > Z[comptZ1+1]')
									if Y[comptY0+1] > Y[comptY0] : 
										print('Y[comptY0+1] > Y[comptY0]')
										begin_coordonate = geompy.MakeMarker(X_csv[compt_point],Y_csv[compt_point],Z_csv[compt_point], 0, 1, 0, 0, 0, 1)
										Box_tetra = geompy.MakeBoxDXDYDZ(3*pipe_r,(RC + 3*pipe_r/2) + 0.2 ,(RC + 3*pipe_r/2 + 0.2) )
										geompy.TranslateDXDYDZ(Box_tetra,-3*pipe_r/2,-(RC + 3*pipe_r/2) /2,-(RC + 3*pipe_r/2) /2)
										geompy.TranslateDXDYDZ(Box_tetra,X_csv[compt_point+1],Y_csv[compt_point+1]-((RC/2) - (0.75*pipe_r)),Z_csv[compt_point+1]+((RC/2) - (0.75*pipe_r) - 0.2) )
										geompy.addToStudy(Box_tetra,'Box_tetra'+str(compt_point) + str(comptX0) + str(comptY0) +str(comptZ0) + str(comptX1) + str(comptY1) + str(comptZ1))
										Box_tetra_list.append(Box_tetra)
										
									elif Y[comptY0+1] < Y[comptY0] :
										print('Y[comptY0+1] < Y[comptY0]')
										begin_coordonate = geompy.MakeMarker(X_csv[compt_point],Y_csv[compt_point],Z_csv[compt_point], 0, -1, 0, 0, 0, 1)
										Box_tetra = geompy.MakeBoxDXDYDZ(3*pipe_r,(RC + 3*pipe_r/2) + 0.2 ,(RC + 3*pipe_r/2 + 0.2) )
										geompy.TranslateDXDYDZ(Box_tetra,-3*pipe_r/2,-(RC + 3*pipe_r/2) /2,-(RC + 3*pipe_r/2) /2)
										geompy.TranslateDXDYDZ(Box_tetra,X_csv[compt_point+1],Y_csv[compt_point+1]+((RC/2) - (0.75*pipe_r) - 0.2) ,Z_csv[compt_point+1]+((RC/2) - (0.75*pipe_r) - 0.2) )
										geompy.addToStudy(Box_tetra,'Box_tetra'+str(compt_point) + str(comptX0) + str(comptY0) +str(comptZ0) + str(comptX1) + str(comptY1) + str(comptZ1))
										Box_tetra_list.append(Box_tetra)
										
								elif Z[comptZ1+2] < Z[comptZ1+1] : 
									print('Z[comptZ1+2] < Z[comptZ1+1]')
									if Y[comptY0+1] > Y[comptY0] :
										print('Y[comptY0+1] > Y[comptY0]')
										begin_coordonate = geompy.MakeMarker(X_csv[compt_point],Y_csv[compt_point],Z_csv[compt_point], 0, 1, 0, 0, 0, -1)
										Box_tetra = geompy.MakeBoxDXDYDZ(3*pipe_r,(RC + 3*pipe_r/2) + 0.2 ,(RC + 3*pipe_r/2 + 0.2) )
										geompy.TranslateDXDYDZ(Box_tetra,-3*pipe_r/2,-(RC + 3*pipe_r/2) /2,-(RC + 3*pipe_r/2) /2)
										geompy.TranslateDXDYDZ(Box_tetra,X_csv[compt_point+1],Y_csv[compt_point+1]-((RC/2) - (0.75*pipe_r)),Z_csv[compt_point+1]-((RC/2) - (0.75*pipe_r)))
										geompy.addToStudy(Box_tetra,'Box_tetra'+str(compt_point) + str(comptX0) + str(comptY0) +str(comptZ0) + str(comptX1) + str(comptY1) + str(comptZ1))
										Box_tetra_list.append(Box_tetra)
									elif Y[comptY0+1] < Y[comptY0] :
										print('Y[comptY0+1] < Y[comptY0]')
										begin_coordonate = geompy.MakeMarker(X_csv[compt_point],Y_csv[compt_point],Z_csv[compt_point], 0, -1, 0, 0, 0, -1)
										Box_tetra = geompy.MakeBoxDXDYDZ(3*pipe_r,(RC + 3*pipe_r/2) + 0.2 ,(RC + 3*pipe_r/2 + 0.2) )
										geompy.TranslateDXDYDZ(Box_tetra,-3*pipe_r/2,-(RC + 3*pipe_r/2) /2,-(RC + 3*pipe_r/2) /2)
										geompy.TranslateDXDYDZ(Box_tetra,X_csv[compt_point+1],Y_csv[compt_point+1]+((RC/2) - (0.75*pipe_r) - 0.2) ,Z_csv[compt_point+1]-((RC/2) - (0.75*pipe_r)))
										geompy.addToStudy(Box_tetra,'Box_tetra'+str(compt_point) + str(comptX0) + str(comptY0) +str(comptZ0) + str(comptX1) + str(comptY1) + str(comptZ1))
										Box_tetra_list.append(Box_tetra)
								sk = geompy.Sketcher2D()
								sk.addPoint(0,0)
								sk.addSegmentRelative(abs(Y_csv[compt_point+1]-Y_csv[compt_point])-RC,abs(Z_csv[compt_point+1]-Z_csv[compt_point]))
								
							else :
								if Z[comptZ1+2] > Z[comptZ1+1] : 
									print('Z[comptZ1+2] > Z[comptZ1+1]')
									if Y[comptY0+1] > Y[comptY0] : 
										print('Y[comptY0+1] > Y[comptY0]')
										begin_coordonate = geompy.MakeMarker(X_csv[compt_point+1],Y_csv[compt_point+1],Z_csv[compt_point+1], 0, 1, 0, 0, 0, 1)
										Box_tetra = geompy.MakeBoxDXDYDZ(3*pipe_r,(RC + 3*pipe_r/2) + 0.2 ,(RC + 3*pipe_r/2 + 0.2) )
										geompy.TranslateDXDYDZ(Box_tetra,-3*pipe_r/2,-(RC + 3*pipe_r/2) /2,-(RC + 3*pipe_r/2) /2)
										geompy.TranslateDXDYDZ(Box_tetra,X_csv[compt_point+1],Y_csv[compt_point+1]-((RC/2) - (0.75*pipe_r)),Z_csv[compt_point+1]+((RC/2) - (0.75*pipe_r) - 0.2) )
										geompy.addToStudy(Box_tetra,'Box_tetra'+str(compt_point) + str(comptX0) + str(comptY0) +str(comptZ0) + str(comptX1) + str(comptY1) + str(comptZ1))
										Box_tetra_list.append(Box_tetra)
									elif Y[comptY0+1] < Y[comptY0] :
										print('Y[comptY0+1] < Y[comptY0]')
										begin_coordonate = geompy.MakeMarker(X_csv[compt_point+1],Y_csv[compt_point+1],Z_csv[compt_point+1], 0, -1, 0, 0, 0, 1)
										Box_tetra = geompy.MakeBoxDXDYDZ(3*pipe_r,(RC + 3*pipe_r/2) + 0.2 ,(RC + 3*pipe_r/2 + 0.2) )
										geompy.TranslateDXDYDZ(Box_tetra,-3*pipe_r/2,-(RC + 3*pipe_r/2) /2,-(RC + 3*pipe_r/2) /2)
										geompy.TranslateDXDYDZ(Box_tetra,X_csv[compt_point+1],Y_csv[compt_point+1]+((RC/2) - (0.75*pipe_r) - 0.2) ,Z_csv[compt_point+1]+((RC/2) - (0.75*pipe_r) - 0.2) )
										geompy.addToStudy(Box_tetra,'Box_tetra'+str(compt_point) + str(comptX0) + str(comptY0) +str(comptZ0) + str(comptX1) + str(comptY1) + str(comptZ1))
										Box_tetra_list.append(Box_tetra)
								elif Z[comptZ1+2] < Z[comptZ1+1] : 
									print('Z[comptZ1+2] < Z[comptZ1+1]')
									if Y[comptY0+1] > Y[comptY0] :
										print('Y[comptY0+1] > Y[comptY0]')
										begin_coordonate = geompy.MakeMarker(X_csv[compt_point+1],Y_csv[compt_point+1],Z_csv[compt_point+1], 0, 1, 0, 0, 0, -1)
										Box_tetra = geompy.MakeBoxDXDYDZ(3*pipe_r,(RC + 3*pipe_r/2) + 0.2 ,(RC + 3*pipe_r/2 + 0.2) )
										geompy.TranslateDXDYDZ(Box_tetra,-3*pipe_r/2,-(RC + 3*pipe_r/2) /2,-(RC + 3*pipe_r/2) /2)
										geompy.TranslateDXDYDZ(Box_tetra,X_csv[compt_point+1],Y_csv[compt_point+1]-((RC/2) - (0.75*pipe_r)),Z_csv[compt_point+1]-((RC/2) - (0.75*pipe_r)))
										geompy.addToStudy(Box_tetra,'Box_tetra'+str(compt_point) + str(comptX0) + str(comptY0) +str(comptZ0) + str(comptX1) + str(comptY1) + str(comptZ1))
										Box_tetra_list.append(Box_tetra)
									elif Y[comptY0+1] < Y[comptY0] :
										print('Y[comptY0+1] < Y[comptY0]')
										begin_coordonate = geompy.MakeMarker(X_csv[compt_point+1],Y_csv[compt_point+1],Z_csv[compt_point+1], 0, -1, 0, 0, 0, -1)
										Box_tetra = geompy.MakeBoxDXDYDZ(3*pipe_r,(RC + 3*pipe_r/2) + 0.2 ,(RC + 3*pipe_r/2 + 0.2) )
										geompy.TranslateDXDYDZ(Box_tetra,-3*pipe_r/2,-(RC + 3*pipe_r/2) /2,-(RC + 3*pipe_r/2) /2)
										geompy.TranslateDXDYDZ(Box_tetra,X_csv[compt_point+1],Y_csv[compt_point+1]+((RC/2) - (0.75*pipe_r) - 0.2) ,Z_csv[compt_point+1]-((RC/2) - (0.75*pipe_r)))
										geompy.addToStudy(Box_tetra,'Box_tetra'+str(compt_point) + str(comptX0) + str(comptY0) +str(comptZ0) + str(comptX1) + str(comptY1) + str(comptZ1))
										Box_tetra_list.append(Box_tetra)
								sk = geompy.Sketcher2D()
								sk.addPoint(-RC,0)
								
							sk.addArcRadiusLength(RC, 90.000000)
							sk.addSegmentRelative(abs(Y_csv[compt_point+2]-Y_csv[compt_point+1]),abs(Z_csv[compt_point+2]-Z_csv[compt_point+1])-2*RC)
							Skectch = sk.wire(begin_coordonate)

					elif comptZ0 == compt0 :
						print('comptZ0 == compt0')
						if comptX1 == compt1 :
							print('comptX1 == compt1')
							if compt_point == 0 :
								print('compt_point == 0 ')
								if X[comptX1+2] > X[comptX1+1] :
									print('X[comptX1+2] > X[comptX1+1]')
									if Z[comptZ0+1] > Z[comptZ0] :
										print('Z[comptZ0+1] > Z[comptZ0]')
										begin_coordonate = geompy.MakeMarker(X_csv[compt_point],Y_csv[compt_point],Z_csv[compt_point], 0, 0, 1, 1, 0, 0)
										Box_tetra = geompy.MakeBoxDXDYDZ((RC + 3*pipe_r/2 + 0.2) ,3*pipe_r,(RC + 3*pipe_r/2 + 0.2) )
										geompy.TranslateDXDYDZ(Box_tetra,-(RC + 3*pipe_r/2) /2,-3*pipe_r/2,-(RC + 3*pipe_r/2) /2)
										geompy.TranslateDXDYDZ(Box_tetra,X_csv[compt_point+1]+((RC/2) - (0.75*pipe_r) - 0.2) ,Y_csv[compt_point+1],Z_csv[compt_point+1]-((RC/2) - (0.75*pipe_r)))
										geompy.addToStudy(Box_tetra,'Box_tetra'+str(compt_point) + str(comptX0) + str(comptY0) +str(comptZ0) + str(comptX1) + str(comptY1) + str(comptZ1))
										Box_tetra_list.append(Box_tetra)
										
									if Z[comptZ0+1] < Z[comptZ0] :	
										print('Z[comptZ0+1] < Z[comptZ0]')
										begin_coordonate = geompy.MakeMarker(X_csv[compt_point],Y_csv[compt_point],Z_csv[compt_point], 0, 0, -1, 1, 0, 0)
										Box_tetra = geompy.MakeBoxDXDYDZ((RC + 3*pipe_r/2 + 0.2) ,3*pipe_r,(RC + 3*pipe_r/2 + 0.2) )
										geompy.TranslateDXDYDZ(Box_tetra,-(RC + 3*pipe_r/2) /2,-3*pipe_r/2,-(RC + 3*pipe_r/2) /2)
										geompy.TranslateDXDYDZ(Box_tetra,X_csv[compt_point+1]+((RC/2) - (0.75*pipe_r) - 0.2) ,Y_csv[compt_point+1],Z_csv[compt_point+1]+((RC/2) - (0.75*pipe_r) - 0.2) )
										geompy.addToStudy(Box_tetra,'Box_tetra'+str(compt_point) + str(comptX0) + str(comptY0) +str(comptZ0) + str(comptX1) + str(comptY1) + str(comptZ1))
										Box_tetra_list.append(Box_tetra)

								elif X[comptX1+2] < X[comptX1+1] :
									print('X[comptX1+2] < X[comptX1+1]')
									if Z[comptZ0+1] > Z[comptZ0] :
										print('Z[comptZ0+1] > Z[comptZ0]')
										begin_coordonate = geompy.MakeMarker(X_csv[compt_point],Y_csv[compt_point],Z_csv[compt_point], 0, 0, 1, -1, 0, 0)
										Box_tetra = geompy.MakeBoxDXDYDZ((RC + 3*pipe_r/2 + 0.2) ,3*pipe_r,(RC + 3*pipe_r/2 + 0.2) )
										geompy.TranslateDXDYDZ(Box_tetra,-(RC + 3*pipe_r/2) /2,-3*pipe_r/2,-(RC + 3*pipe_r/2) /2)
										geompy.TranslateDXDYDZ(Box_tetra,X_csv[compt_point+1]-((RC/2) - (0.75*pipe_r)),Y_csv[compt_point+1],Z_csv[compt_point+1]-((RC/2) - (0.75*pipe_r)))
										geompy.addToStudy(Box_tetra,'Box_tetra'+str(compt_point) + str(comptX0) + str(comptY0) +str(comptZ0) + str(comptX1) + str(comptY1) + str(comptZ1))
										Box_tetra_list.append(Box_tetra)
									if Z[comptZ0+1] < Z[comptZ0] :
										print('Z[comptZ0+1] < Z[comptZ0]')
										begin_coordonate = geompy.MakeMarker(X_csv[compt_point],Y_csv[compt_point],Z_csv[compt_point], 0, 0, -1, -1, 0, 0)
										Box_tetra = geompy.MakeBoxDXDYDZ((RC + 3*pipe_r/2 + 0.2) ,3*pipe_r,(RC + 3*pipe_r/2 + 0.2) )
										geompy.TranslateDXDYDZ(Box_tetra,-(RC + 3*pipe_r/2) /2,-3*pipe_r/2,-(RC + 3*pipe_r/2) /2)
										geompy.TranslateDXDYDZ(Box_tetra,X_csv[compt_point+1]-((RC/2) - (0.75*pipe_r)),Y_csv[compt_point+1],Z_csv[compt_point+1]+((RC/2) - (0.75*pipe_r) - 0.2) )
										geompy.addToStudy(Box_tetra,'Box_tetra'+str(compt_point) + str(comptX0) + str(comptY0) +str(comptZ0) + str(comptX1) + str(comptY1) + str(comptZ1))
										Box_tetra_list.append(Box_tetra)
								sk = geompy.Sketcher2D()
								sk.addPoint(0,0)
								sk.addSegmentRelative(abs(Z_csv[compt_point+1]-Z_csv[compt_point])-RC,abs(X_csv[compt_point+1]-X_csv[compt_point]))
							
							else :
								if X[comptX1+2] > X[comptX1+1] :
									print('X[comptX1+2] > X[comptX1+1]')
									if Z[comptZ0+1] > Z[comptZ0] :
										print('Z[comptZ0+1] > Z[comptZ0]')
										begin_coordonate = geompy.MakeMarker(X_csv[compt_point+1],Y_csv[compt_point+1],Z_csv[compt_point+1], 0, 0, 1, 1, 0, 0)
										Box_tetra = geompy.MakeBoxDXDYDZ((RC + 3*pipe_r/2 + 0.2) ,3*pipe_r,(RC + 3*pipe_r/2 + 0.2) )
										geompy.TranslateDXDYDZ(Box_tetra,-(RC + 3*pipe_r/2) /2,-3*pipe_r/2,-(RC + 3*pipe_r/2) /2)
										geompy.TranslateDXDYDZ(Box_tetra,X_csv[compt_point+1]+((RC/2) - (0.75*pipe_r) - 0.2) ,Y_csv[compt_point+1],Z_csv[compt_point+1]-((RC/2) - (0.75*pipe_r)))
										geompy.addToStudy(Box_tetra,'Box_tetra'+str(compt_point) + str(comptX0) + str(comptY0) +str(comptZ0) + str(comptX1) + str(comptY1) + str(comptZ1))
										Box_tetra_list.append(Box_tetra)
										
									if Z[comptZ0+1] < Z[comptZ0] :	
										print('Z[comptZ0+1] < Z[comptZ0]')
										begin_coordonate = geompy.MakeMarker(X_csv[compt_point+1],Y_csv[compt_point+1],Z_csv[compt_point+1], 0, 0, -1, 1, 0, 0)
										Box_tetra = geompy.MakeBoxDXDYDZ((RC + 3*pipe_r/2 + 0.2) ,3*pipe_r,(RC + 3*pipe_r/2 + 0.2) )
										geompy.TranslateDXDYDZ(Box_tetra,-(RC + 3*pipe_r/2) /2,-3*pipe_r/2,-(RC + 3*pipe_r/2) /2)
										geompy.TranslateDXDYDZ(Box_tetra,X_csv[compt_point+1]+((RC/2) - (0.75*pipe_r) - 0.2) ,Y_csv[compt_point+1],Z_csv[compt_point+1]+((RC/2) - (0.75*pipe_r) - 0.2) )
										geompy.addToStudy(Box_tetra,'Box_tetra'+str(compt_point) + str(comptX0) + str(comptY0) +str(comptZ0) + str(comptX1) + str(comptY1) + str(comptZ1))
										Box_tetra_list.append(Box_tetra)
								elif X[comptX1+2] < X[comptX1+1] :
									print('X[comptX1+2] < X[comptX1+1]')
									if Z[comptZ0+1] > Z[comptZ0] :
										print('Z[comptZ0+1] > Z[comptZ0]')
										begin_coordonate = geompy.MakeMarker(X_csv[compt_point+1],Y_csv[compt_point+1],Z_csv[compt_point+1], 0, 0, 1, -1, 0, 0)
										Box_tetra = geompy.MakeBoxDXDYDZ((RC + 3*pipe_r/2 + 0.2) ,3*pipe_r,(RC + 3*pipe_r/2 + 0.2) )
										geompy.TranslateDXDYDZ(Box_tetra,-(RC + 3*pipe_r/2) /2,-3*pipe_r/2,-(RC + 3*pipe_r/2) /2)
										geompy.TranslateDXDYDZ(Box_tetra,X_csv[compt_point+1]-((RC/2) - (0.75*pipe_r)),Y_csv[compt_point+1],Z_csv[compt_point+1]-((RC/2) - (0.75*pipe_r)))
										geompy.addToStudy(Box_tetra,'Box_tetra'+str(compt_point) + str(comptX0) + str(comptY0) +str(comptZ0) + str(comptX1) + str(comptY1) + str(comptZ1))
										Box_tetra_list.append(Box_tetra)
										
									if Z[comptZ0+1] < Z[comptZ0] :
										print('Z[comptZ0+1] < Z[comptZ0]')
										begin_coordonate = geompy.MakeMarker(X_csv[compt_point+1],Y_csv[compt_point+1],Z_csv[compt_point+1], 0, 0, -1, -1, 0, 0)
										Box_tetra = geompy.MakeBoxDXDYDZ((RC + 3*pipe_r/2 + 0.2) ,3*pipe_r,(RC + 3*pipe_r/2 + 0.2) )
										geompy.TranslateDXDYDZ(Box_tetra,-(RC + 3*pipe_r/2) /2,-3*pipe_r/2,-(RC + 3*pipe_r/2) /2)
										geompy.TranslateDXDYDZ(Box_tetra,X_csv[compt_point+1]-((RC/2) - (0.75*pipe_r)),Y_csv[compt_point+1],Z_csv[compt_point+1]+((RC/2) - (0.75*pipe_r) - 0.2) )
										geompy.addToStudy(Box_tetra,'Box_tetra'+str(compt_point) + str(comptX0) + str(comptY0) +str(comptZ0) + str(comptX1) + str(comptY1) + str(comptZ1))
										Box_tetra_list.append(Box_tetra)
								sk = geompy.Sketcher2D()
								sk.addPoint(-RC,0)

							sk.addArcRadiusLength(RC, 90.000000)
							sk.addSegmentRelative(abs(Z_csv[compt_point+2]-Z_csv[compt_point+1]),abs(X_csv[compt_point+2]-X_csv[compt_point+1])-2*RC)
							Skectch = sk.wire(begin_coordonate)
							
						elif comptY1 == compt1 :
							print('comptY1 == compt1')
							if compt_point == 0 : 
								print('compt_point == 0')
								if Y[comptY1+2] > Y[comptY1+1] :
									print('Y[comptY1+2] > Y[comptY1+1]')
									if Z[comptZ0+1] > Z[comptZ0] :
										print('Z[comptZ0+1] > Z[comptZ0]')
										begin_coordonate = geompy.MakeMarker(X_csv[compt_point],Y_csv[compt_point],Z_csv[compt_point], 0, 0, 1, 0, 1, 0)
										Box_tetra = geompy.MakeBoxDXDYDZ(3*pipe_r,(RC + 3*pipe_r/2) + 0.2 ,(RC + 3*pipe_r/2 + 0.2) )
										geompy.TranslateDXDYDZ(Box_tetra,-3*pipe_r/2,-(RC + 3*pipe_r/2) /2,-(RC + 3*pipe_r/2) /2)
										geompy.TranslateDXDYDZ(Box_tetra,X_csv[compt_point+1],Y_csv[compt_point+1]+((RC/2) - (0.75*pipe_r) - 0.2) ,Z_csv[compt_point+1]-((RC/2) - (0.75*pipe_r)))
										geompy.addToStudy(Box_tetra,'Box_tetra'+str(compt_point) + str(comptX0) + str(comptY0) +str(comptZ0) + str(comptX1) + str(comptY1) + str(comptZ1))
										Box_tetra_list.append(Box_tetra)
										
									elif Z[comptZ0+1] < Z[comptZ0] :
										print('Z[comptZ0+1] < Z[comptZ0]')
										begin_coordonate = geompy.MakeMarker(X_csv[compt_point],Y_csv[compt_point],Z_csv[compt_point], 0, 0, -1, 0, 1, 0)
										Box_tetra = geompy.MakeBoxDXDYDZ(3*pipe_r,(RC + 3*pipe_r/2) + 0.2 ,(RC + 3*pipe_r/2 + 0.2) )
										geompy.TranslateDXDYDZ(Box_tetra,-3*pipe_r/2,-(RC + 3*pipe_r/2) /2,-(RC + 3*pipe_r/2) /2)
										geompy.TranslateDXDYDZ(Box_tetra,X_csv[compt_point+1],Y_csv[compt_point+1]+((RC/2) - (0.75*pipe_r) - 0.2) ,Z_csv[compt_point+1]+((RC/2) - (0.75*pipe_r) - 0.2) )
										geompy.addToStudy(Box_tetra,'Box_tetra'+str(compt_point) + str(comptX0) + str(comptY0) +str(comptZ0) + str(comptX1) + str(comptY1) + str(comptZ1))
										Box_tetra_list.append(Box_tetra)
										
								elif Y[comptY1+2] < Y[comptY1+1] : 
									print('Y[comptY1+2] < Y[comptY1+1]')
									if Z[comptZ0+1] > Z[comptZ0] :
										print('Y[comptY1+2] < Y[comptY1+1]')
										begin_coordonate = geompy.MakeMarker(X_csv[compt_point],Y_csv[compt_point],Z_csv[compt_point], 0, 0, 1, 0, -1, 0)
										Box_tetra = geompy.MakeBoxDXDYDZ(3*pipe_r,(RC + 3*pipe_r/2) + 0.2 ,(RC + 3*pipe_r/2 + 0.2) )
										geompy.TranslateDXDYDZ(Box_tetra,-3*pipe_r/2,-(RC + 3*pipe_r/2) /2,-(RC + 3*pipe_r/2) /2)
										geompy.TranslateDXDYDZ(Box_tetra,X_csv[compt_point+1],Y_csv[compt_point+1]-((RC/2) - (0.75*pipe_r)),Z_csv[compt_point+1]-((RC/2) - (0.75*pipe_r)))
										geompy.addToStudy(Box_tetra,'Box_tetra'+str(compt_point) + str(comptX0) + str(comptY0) +str(comptZ0) + str(comptX1) + str(comptY1) + str(comptZ1))
										Box_tetra_list.append(Box_tetra)
									elif Z[comptZ0+1] < Z[comptZ0] :
										print('Z[comptZ0+1] < Z[comptZ0]')
										begin_coordonate = geompy.MakeMarker(X_csv[compt_point],Y_csv[compt_point],Z_csv[compt_point], 0, 0, -1, 0, -1, 0)
										Box_tetra = geompy.MakeBoxDXDYDZ(3*pipe_r,(RC + 3*pipe_r/2) + 0.2 ,(RC + 3*pipe_r/2 + 0.2) )
										geompy.TranslateDXDYDZ(Box_tetra,-3*pipe_r/2,-(RC + 3*pipe_r/2) /2,-(RC + 3*pipe_r/2) /2)
										geompy.TranslateDXDYDZ(Box_tetra,X_csv[compt_point+1],Y_csv[compt_point+1]-((RC/2) - (0.75*pipe_r)),Z_csv[compt_point+1]+((RC/2) - (0.75*pipe_r) - 0.2) )
										geompy.addToStudy(Box_tetra,'Box_tetra'+str(compt_point) + str(comptX0) + str(comptY0) +str(comptZ0) + str(comptX1) + str(comptY1) + str(comptZ1))
										Box_tetra_list.append(Box_tetra)
								sk = geompy.Sketcher2D()
								sk.addPoint(0,0)
								sk.addSegmentRelative(abs(Z_csv[compt_point+1]-Z_csv[compt_point])-RC,abs(Y_csv[compt_point+1]-Y_csv[compt_point]))
								
							else :
								if Y[comptY1+2] > Y[comptY1+1] :
									print('Y[comptY1+2] > Y[comptY1+1]')
									if Z[comptZ0+1] > Z[comptZ0] :
										print('Z[comptZ0+1] > Z[comptZ0]')
										begin_coordonate = geompy.MakeMarker(X_csv[compt_point+1],Y_csv[compt_point+1],Z_csv[compt_point+1], 0, 0, 1, 0, 1, 0)
										Box_tetra = geompy.MakeBoxDXDYDZ(3*pipe_r,(RC + 3*pipe_r/2) + 0.2 ,(RC + 3*pipe_r/2 + 0.2) )
										geompy.TranslateDXDYDZ(Box_tetra,-3*pipe_r/2,-(RC + 3*pipe_r/2) /2,-(RC + 3*pipe_r/2) /2)
										geompy.TranslateDXDYDZ(Box_tetra,X_csv[compt_point+1],Y_csv[compt_point+1]+((RC/2) - (0.75*pipe_r) - 0.2) ,Z_csv[compt_point+1]-((RC/2) - (0.75*pipe_r)))
										geompy.addToStudy(Box_tetra,'Box_tetra'+str(compt_point) + str(comptX0) + str(comptY0) +str(comptZ0) + str(comptX1) + str(comptY1) + str(comptZ1))
										Box_tetra_list.append(Box_tetra)
									elif Z[comptZ0+1] < Z[comptZ0] :
										print('Z[comptZ0+1] < Z[comptZ0]')
										begin_coordonate = geompy.MakeMarker(X_csv[compt_point+1],Y_csv[compt_point+1],Z_csv[compt_point+1], 0, 0, -1, 0, 1, 0)
										Box_tetra = geompy.MakeBoxDXDYDZ(3*pipe_r,(RC + 3*pipe_r/2) + 0.2 ,(RC + 3*pipe_r/2 + 0.2) )
										geompy.TranslateDXDYDZ(Box_tetra,-3*pipe_r/2,-(RC + 3*pipe_r/2) /2,-(RC + 3*pipe_r/2) /2)
										geompy.TranslateDXDYDZ(Box_tetra,X_csv[compt_point+1],Y_csv[compt_point+1]+((RC/2) - (0.75*pipe_r) - 0.2) ,Z_csv[compt_point+1]+((RC/2) - (0.75*pipe_r) - 0.2) )
										geompy.addToStudy(Box_tetra,'Box_tetra'+str(compt_point) + str(comptX0) + str(comptY0) +str(comptZ0) + str(comptX1) + str(comptY1) + str(comptZ1))
										Box_tetra_list.append(Box_tetra)
								elif Y[comptY1+2] < Y[comptY1+1] : 
									print('Y[comptY1+2] < Y[comptY1+1]')
									if Z[comptZ0+1] > Z[comptZ0] :
										print('Z[comptZ0+1] > Z[comptZ0]')
										begin_coordonate = geompy.MakeMarker(X_csv[compt_point+1],Y_csv[compt_point+1],Z_csv[compt_point+1], 0, 0, 1, 0, -1, 0)
										Box_tetra = geompy.MakeBoxDXDYDZ(3*pipe_r,(RC + 3*pipe_r/2) + 0.2 ,(RC + 3*pipe_r/2 + 0.2) )
										geompy.TranslateDXDYDZ(Box_tetra,-3*pipe_r/2,-(RC + 3*pipe_r/2) /2,-(RC + 3*pipe_r/2) /2)
										geompy.TranslateDXDYDZ(Box_tetra,X_csv[compt_point+1],Y_csv[compt_point+1]-((RC/2) - (0.75*pipe_r)),Z_csv[compt_point+1]-((RC/2) - (0.75*pipe_r)))
										geompy.addToStudy(Box_tetra,'Box_tetra'+str(compt_point) + str(comptX0) + str(comptY0) +str(comptZ0) + str(comptX1) + str(comptY1) + str(comptZ1))
										Box_tetra_list.append(Box_tetra)
									elif Z[comptZ0+1] < Z[comptZ0] :
										print('Z[comptZ0+1] < Z[comptZ0]')
										begin_coordonate = geompy.MakeMarker(X_csv[compt_point+1],Y_csv[compt_point+1],Z_csv[compt_point+1], 0, 0, -1, 0, -1, 0)
										Box_tetra = geompy.MakeBoxDXDYDZ(3*pipe_r,(RC + 3*pipe_r/2) + 0.2 ,(RC + 3*pipe_r/2 + 0.2) )
										geompy.TranslateDXDYDZ(Box_tetra,-3*pipe_r/2,-(RC + 3*pipe_r/2) /2,-(RC + 3*pipe_r/2) /2)
										geompy.TranslateDXDYDZ(Box_tetra,X_csv[compt_point+1],Y_csv[compt_point+1]-((RC/2) - (0.75*pipe_r)),Z_csv[compt_point+1]+((RC/2) - (0.75*pipe_r) - 0.2) )
										geompy.addToStudy(Box_tetra,'Box_tetra'+str(compt_point) + str(comptX0) + str(comptY0) +str(comptZ0) + str(comptX1) + str(comptY1) + str(comptZ1))
										Box_tetra_list.append(Box_tetra)
								sk = geompy.Sketcher2D()
								sk.addPoint(-RC,0)		
							sk.addArcRadiusLength(RC, 90.000000)
							sk.addSegmentRelative(abs(Z_csv[compt_point+2]-Z_csv[compt_point+1]),abs(Y_csv[compt_point+2]-Y_csv[compt_point+1])-2*RC)
							Skectch = sk.wire(begin_coordonate)
							
					geompy.addToStudy(Skectch,'skecth'+ str(compt_point))
					sketch_list.append(Skectch)
					
					
					if compt_point == 0 :
						if compt0 == comptX0 :
							signe = (X_csv[compt_point+1]-X_csv[compt_point])/(abs(X_csv[compt_point+1]-X_csv[compt_point]))
							Vertex_0 = geompy.MakeVertex(X_csv[compt_point],Y_csv[compt_point],Z_csv[compt_point])
							Vertex_0p1 = geompy.MakeVertex(X_csv[compt_point+1]-signe*RC,Y_csv[compt_point+1],Z_csv[compt_point+1])
							Vertex_1 = geompy.MakeVertex(X_csv[compt_point],Y_csv[compt_point]+pipe_r,Z_csv[compt_point])
							Vertex_2 = geompy.MakeVertex(X_csv[compt_point],Y_csv[compt_point],Z_csv[compt_point]+pipe_r)
							Vertex_3 = geompy.MakeVertex(X_csv[compt_point],Y_csv[compt_point]-pipe_r,Z_csv[compt_point])
							Vertex_4 = geompy.MakeVertex(X_csv[compt_point],Y_csv[compt_point],Z_csv[compt_point]-pipe_r)
							
							DX_inletbox = - signe*pipe_r
							DY_inletbox = 0.0
							DZ_inletbox = 0.0
											
							Vertex_V0 = Vertex_0
							Vertex_V1 = geompy.MakeVertex(X_csv[compt_point+1],Y_csv[compt_point+1],Z_csv[compt_point+1])
							
							Vector_rotate = geompy.MakeVector(Vertex_V0, Vertex_V1)
						
							geompy.addToStudy(Vector_rotate,'Vector_rotate')
							
							if X[comptX0+1] > X[comptX0] : 
								angle_rotate = -45
							elif X[comptX0+1] < X[comptX0] :
								angle_rotate = +45
							Vertex_1 = geompy.MakeRotation(Vertex_1, Vector_rotate, angle_rotate*math.pi/180.0)
							Vertex_2 = geompy.MakeRotation(Vertex_2, Vector_rotate, angle_rotate*math.pi/180.0)
							Vertex_3 = geompy.MakeRotation(Vertex_3, Vector_rotate, angle_rotate*math.pi/180.0)
							Vertex_4 = geompy.MakeRotation(Vertex_4, Vector_rotate, angle_rotate*math.pi/180.0)
							geompy.addToStudy(Vertex_0,'Vertex_0')
							geompy.addToStudy(Vertex_1,'Vertex_1')
							geompy.addToStudy(Vertex_2,'Vertex_2')
							geompy.addToStudy(Vertex_3,'Vertex_3')
							geompy.addToStudy(Vertex_4,'Vertex_4')
							
							Vertex_f1_ext = geompy.MakeVertex(X_csv[compt_point],Y_csv[compt_point]+3/2*pipe_r,Z_csv[compt_point]-3/2*pipe_r)
							Vertex_f2_ext = geompy.MakeVertex(X_csv[compt_point],Y_csv[compt_point]+3/2*pipe_r,Z_csv[compt_point]+3/2*pipe_r)
							Vertex_f3_ext = geompy.MakeVertex(X_csv[compt_point],Y_csv[compt_point]-3/2*pipe_r,Z_csv[compt_point]+3/2*pipe_r)
							Vertex_f4_ext = geompy.MakeVertex(X_csv[compt_point],Y_csv[compt_point]-3/2*pipe_r,Z_csv[compt_point]-3/2*pipe_r)
							geompy.addToStudy(Vertex_f1_ext,'Vertex_f1_ext')
							geompy.addToStudy(Vertex_f2_ext,'Vertex_f2_ext')
							geompy.addToStudy(Vertex_f3_ext,'Vertex_f3_ext')
							geompy.addToStudy(Vertex_f4_ext,'Vertex_f4_ext')
							
							Vertex_c1 = geompy.MakeVertex(X_csv[compt_point],Y_csv[compt_point]+1/2*pipe_r,Z_csv[compt_point]-1/2*pipe_r)
							Vertex_c2 = geompy.MakeVertex(X_csv[compt_point],Y_csv[compt_point]+1/2*pipe_r,Z_csv[compt_point]+1/2*pipe_r)
							Vertex_c3 = geompy.MakeVertex(X_csv[compt_point],Y_csv[compt_point]-1/2*pipe_r,Z_csv[compt_point]+1/2*pipe_r)
							Vertex_c4 = geompy.MakeVertex(X_csv[compt_point],Y_csv[compt_point]-1/2*pipe_r,Z_csv[compt_point]-1/2*pipe_r)
							
						
						elif compt0 == comptY0 :
							signe = (Y_csv[compt_point+1]-Y_csv[compt_point])/(abs(Y_csv[compt_point+1]-Y_csv[compt_point]))
							Vertex_0 = geompy.MakeVertex(X_csv[compt_point],Y_csv[compt_point],Z_csv[compt_point])
							Vertex_0p1 = geompy.MakeVertex(X_csv[compt_point+1],Y_csv[compt_point+1]-signe*RC,Z_csv[compt_point+1])
							Vertex_1 = geompy.MakeVertex(X_csv[compt_point],Y_csv[compt_point],Z_csv[compt_point]+pipe_r)
							Vertex_4 = geompy.MakeVertex(X_csv[compt_point]+pipe_r,Y_csv[compt_point],Z_csv[compt_point])
							Vertex_3 = geompy.MakeVertex(X_csv[compt_point],Y_csv[compt_point],Z_csv[compt_point]-pipe_r)
							Vertex_2 = geompy.MakeVertex(X_csv[compt_point]-pipe_r,Y_csv[compt_point],Z_csv[compt_point])
															
							DX_inletbox = 0.0
							DY_inletbox = -signe*pipe_r
							DZ_inletbox = 0.0
															
							Vertex_V0 = Vertex_0
							Vertex_V1 = geompy.MakeVertex(X_csv[compt_point+1],Y_csv[compt_point+1],Z_csv[compt_point+1])	
							Vector_rotate = geompy.MakeVector(Vertex_V0, Vertex_V1)
							geompy.addToStudy(Vector_rotate,'Vector_rotate')
							
							if Y[comptY0+1] > Y[comptY0] : 
								angle_rotate = -45
							elif Y[comptY0+1] < Y[comptY0] :
								angle_rotate = +45

							Vertex_1 = geompy.MakeRotation(Vertex_1, Vector_rotate, angle_rotate*math.pi/180.0)
							Vertex_2 = geompy.MakeRotation(Vertex_2, Vector_rotate, angle_rotate*math.pi/180.0)
							Vertex_3 = geompy.MakeRotation(Vertex_3, Vector_rotate, angle_rotate*math.pi/180.0)
							Vertex_4 = geompy.MakeRotation(Vertex_4, Vector_rotate, angle_rotate*math.pi/180.0)
							geompy.addToStudy(Vertex_0,'Vertex_0')
							geompy.addToStudy(Vertex_1,'Vertex_1')
							geompy.addToStudy(Vertex_2,'Vertex_2')
							geompy.addToStudy(Vertex_3,'Vertex_3')
							geompy.addToStudy(Vertex_4,'Vertex_4')
							
							Vertex_f3_ext = geompy.MakeVertex(X_csv[compt_point]+3/2*pipe_r,Y_csv[compt_point],Z_csv[compt_point]-3/2*pipe_r)
							Vertex_f4_ext = geompy.MakeVertex(X_csv[compt_point]+3/2*pipe_r,Y_csv[compt_point],Z_csv[compt_point]+3/2*pipe_r)
							Vertex_f1_ext = geompy.MakeVertex(X_csv[compt_point]-3/2*pipe_r,Y_csv[compt_point],Z_csv[compt_point]+3/2*pipe_r)
							Vertex_f2_ext = geompy.MakeVertex(X_csv[compt_point]-3/2*pipe_r,Y_csv[compt_point],Z_csv[compt_point]-3/2*pipe_r)
							geompy.addToStudy(Vertex_f1_ext,'Vertex_f1_ext')
							geompy.addToStudy(Vertex_f2_ext,'Vertex_f2_ext')
							geompy.addToStudy(Vertex_f3_ext,'Vertex_f3_ext')
							geompy.addToStudy(Vertex_f4_ext,'Vertex_f4_ext')
							
							Vertex_c3 = geompy.MakeVertex(X_csv[compt_point]+1/2*pipe_r,Y_csv[compt_point],Z_csv[compt_point]-1/2*pipe_r)
							Vertex_c4 = geompy.MakeVertex(X_csv[compt_point]+1/2*pipe_r,Y_csv[compt_point],Z_csv[compt_point]+1/2*pipe_r)
							Vertex_c1 = geompy.MakeVertex(X_csv[compt_point]-1/2*pipe_r,Y_csv[compt_point],Z_csv[compt_point]+1/2*pipe_r)
							Vertex_c2 = geompy.MakeVertex(X_csv[compt_point]-1/2*pipe_r,Y_csv[compt_point],Z_csv[compt_point]-1/2*pipe_r)

						elif compt0 == comptZ0 :	
							signe = (Z_csv[compt_point+1]-Z_csv[compt_point])/(abs(Z_csv[compt_point+1]-Z_csv[compt_point]))
							Vertex_0 = geompy.MakeVertex(X_csv[compt_point],Y_csv[compt_point],Z_csv[compt_point])
							Vertex_0p1 = geompy.MakeVertex(X_csv[compt_point+1],Y_csv[compt_point+1],Z_csv[compt_point+1]-signe*RC)
							Vertex_1 = geompy.MakeVertex(X_csv[compt_point]+pipe_r,Y_csv[compt_point],Z_csv[compt_point])
							Vertex_2 = geompy.MakeVertex(X_csv[compt_point],Y_csv[compt_point]+pipe_r,Z_csv[compt_point])
							Vertex_3 = geompy.MakeVertex(X_csv[compt_point]-pipe_r,Y_csv[compt_point],Z_csv[compt_point])
							Vertex_4 = geompy.MakeVertex(X_csv[compt_point],Y_csv[compt_point]-pipe_r,Z_csv[compt_point])
											
							Vertex_V0 = Vertex_0
							Vertex_V1 = geompy.MakeVertex(X_csv[compt_point+1],Y_csv[compt_point+1],Z_csv[compt_point+1])

							Vector_rotate = geompy.MakeVector(Vertex_V0, Vertex_V1)
							geompy.addToStudy(Vector_rotate,'Vector_rotate')
							
							DX_inletbox = 0.0
							DY_inletbox = 0.0
							DZ_inletbox = -signe*pipe_r
							
							if Z[comptZ0+1] > Z[comptZ0] : 
								angle_rotate = -45
							elif Z[comptZ0+1] < Z[comptZ0] :
								angle_rotate = +45
							
							Vertex_1 = geompy.MakeRotation(Vertex_1, Vector_rotate, angle_rotate*math.pi/180.0)
							Vertex_2 = geompy.MakeRotation(Vertex_2, Vector_rotate, angle_rotate*math.pi/180.0)
							Vertex_3 = geompy.MakeRotation(Vertex_3, Vector_rotate, angle_rotate*math.pi/180.0)
							Vertex_4 = geompy.MakeRotation(Vertex_4, Vector_rotate, angle_rotate*math.pi/180.0)
							geompy.addToStudy(Vertex_0,'Vertex_0')
							geompy.addToStudy(Vertex_1,'Vertex_1')
							geompy.addToStudy(Vertex_2,'Vertex_2')
							geompy.addToStudy(Vertex_3,'Vertex_3')
							geompy.addToStudy(Vertex_4,'Vertex_4')
						
							Vertex_f1_ext = geompy.MakeVertex(X_csv[compt_point]+3/2*pipe_r,Y_csv[compt_point]-3/2*pipe_r,Z_csv[compt_point])
							Vertex_f2_ext = geompy.MakeVertex(X_csv[compt_point]+3/2*pipe_r,Y_csv[compt_point]+3/2*pipe_r,Z_csv[compt_point])
							Vertex_f3_ext = geompy.MakeVertex(X_csv[compt_point]-3/2*pipe_r,Y_csv[compt_point]+3/2*pipe_r,Z_csv[compt_point])
							Vertex_f4_ext = geompy.MakeVertex(X_csv[compt_point]-3/2*pipe_r,Y_csv[compt_point]-3/2*pipe_r,Z_csv[compt_point])
							
							Vertex_c1 = geompy.MakeVertex(X_csv[compt_point]+1/2*pipe_r,Y_csv[compt_point]-1/2*pipe_r,Z_csv[compt_point])
							Vertex_c2 = geompy.MakeVertex(X_csv[compt_point]+1/2*pipe_r,Y_csv[compt_point]+1/2*pipe_r,Z_csv[compt_point])
							Vertex_c3 = geompy.MakeVertex(X_csv[compt_point]-1/2*pipe_r,Y_csv[compt_point]+1/2*pipe_r,Z_csv[compt_point])
							Vertex_c4 = geompy.MakeVertex(X_csv[compt_point]-1/2*pipe_r,Y_csv[compt_point]-1/2*pipe_r,Z_csv[compt_point])
							
					else :
						if compt0 == comptX0 :
							signe = (X_csv[compt_point+1]-X_csv[compt_point])/(abs(X_csv[compt_point+1]-X_csv[compt_point]))
							Vertex_0bis = geompy.MakeVertex(X_csv[compt_point]+signe*RC,Y_csv[compt_point],Z_csv[compt_point])
							Vertex_0bisp1 = geompy.MakeVertex(X_csv[compt_point+1]-signe*RC,Y_csv[compt_point+1],Z_csv[compt_point+1])
							Vertex_1bis = geompy.MakeVertex(X_csv[compt_point]+signe*RC,Y_csv[compt_point]+pipe_r,Z_csv[compt_point])
							Vertex_2bis = geompy.MakeVertex(X_csv[compt_point]+signe*RC,Y_csv[compt_point],Z_csv[compt_point]+pipe_r)
							Vertex_3bis = geompy.MakeVertex(X_csv[compt_point]+signe*RC,Y_csv[compt_point]-pipe_r,Z_csv[compt_point])
							Vertex_4bis = geompy.MakeVertex(X_csv[compt_point]+signe*RC,Y_csv[compt_point],Z_csv[compt_point]-pipe_r)
						
							Vertex_V1bis = geompy.MakeVertex(X_csv[compt_point+1],Y_csv[compt_point+1],Z_csv[compt_point+1])
							geompy.addToStudy(Vertex_V1bis,'Vertex_V1bis'+str(compt_point))
							Vector_rotatebis = geompy.MakeVector(Vertex_0bis, Vertex_V1bis)
						
							geompy.addToStudy(Vector_rotatebis,'Vector_rotate'+str(compt_point))
							
							if X[comptX0+1] > X[comptX0] : 
								angle_rotate = -45
							elif X[comptX0+1] < X[comptX0] :
								angle_rotate = +45
							Vertex_1bis = geompy.MakeRotation(Vertex_1bis, Vector_rotatebis, angle_rotate*math.pi/180.0)
							Vertex_2bis = geompy.MakeRotation(Vertex_2bis, Vector_rotatebis, angle_rotate*math.pi/180.0)
							Vertex_3bis = geompy.MakeRotation(Vertex_3bis, Vector_rotatebis, angle_rotate*math.pi/180.0)
							Vertex_4bis = geompy.MakeRotation(Vertex_4bis, Vector_rotatebis, angle_rotate*math.pi/180.0)
							geompy.addToStudy(Vertex_0bis,'Vertex_0'+str(compt_point))
							geompy.addToStudy(Vertex_1bis,'Vertex_1'+str(compt_point))
							geompy.addToStudy(Vertex_2bis,'Vertex_2'+str(compt_point))
							geompy.addToStudy(Vertex_3bis,'Vertex_3'+str(compt_point))
							geompy.addToStudy(Vertex_4bis,'Vertex_4'+str(compt_point))
							
							
							Vertex_f1_extbis = geompy.MakeVertex(X_csv[compt_point]+signe*RC,Y_csv[compt_point]+3/2*pipe_r,Z_csv[compt_point]-3/2*pipe_r)
							Vertex_f2_extbis = geompy.MakeVertex(X_csv[compt_point]+signe*RC,Y_csv[compt_point]+3/2*pipe_r,Z_csv[compt_point]+3/2*pipe_r)
							Vertex_f3_extbis = geompy.MakeVertex(X_csv[compt_point]+signe*RC,Y_csv[compt_point]-3/2*pipe_r,Z_csv[compt_point]+3/2*pipe_r)
							Vertex_f4_extbis = geompy.MakeVertex(X_csv[compt_point]+signe*RC,Y_csv[compt_point]-3/2*pipe_r,Z_csv[compt_point]-3/2*pipe_r)
							geompy.addToStudy(Vertex_f1_extbis,'Vertex_f1_ext'+str(compt_point))
							geompy.addToStudy(Vertex_f2_extbis,'Vertex_f2_ext'+str(compt_point))
							geompy.addToStudy(Vertex_f3_extbis,'Vertex_f3_ext'+str(compt_point))
							geompy.addToStudy(Vertex_f4_extbis,'Vertex_f4_ext'+str(compt_point))
							

						
						elif compt0 == comptY0 :
							signe = (Y_csv[compt_point+1]-Y_csv[compt_point])/(abs(Y_csv[compt_point+1]-Y_csv[compt_point]))
							Vertex_0bis = geompy.MakeVertex(X_csv[compt_point],Y_csv[compt_point]+signe*RC,Z_csv[compt_point])
							Vertex_0bisp1 = geompy.MakeVertex(X_csv[compt_point+1],Y_csv[compt_point+1]-signe*RC,Z_csv[compt_point+1])
							Vertex_1bis = geompy.MakeVertex(X_csv[compt_point],Y_csv[compt_point]+signe*RC,Z_csv[compt_point]+pipe_r)
							Vertex_4bis = geompy.MakeVertex(X_csv[compt_point]+pipe_r,Y_csv[compt_point]+signe*RC,Z_csv[compt_point])
							Vertex_3bis = geompy.MakeVertex(X_csv[compt_point],Y_csv[compt_point]+signe*RC,Z_csv[compt_point]-pipe_r)
							Vertex_2bis = geompy.MakeVertex(X_csv[compt_point]-pipe_r,Y_csv[compt_point]+signe*RC,Z_csv[compt_point])				
							
							Vertex_V1bis = geompy.MakeVertex(X_csv[compt_point+1],Y_csv[compt_point+1],Z_csv[compt_point+1])
							geompy.addToStudy(Vertex_V1bis,'Vertex_V1bis'+str(compt_point))
							Vector_rotatebis = geompy.MakeVector(Vertex_0bis, Vertex_V1bis)
						
							geompy.addToStudy(Vector_rotatebis,'Vector_rotate'+str(compt_point))
							
							if Y[comptY0+1] > Y[comptY0] : 
								angle_rotate = -45
							elif Y[comptY0+1] < Y[comptY0] :
								angle_rotate = +45
							
							Vertex_1bis = geompy.MakeRotation(Vertex_1bis, Vector_rotatebis, angle_rotate*math.pi/180.0)
							Vertex_2bis = geompy.MakeRotation(Vertex_2bis, Vector_rotatebis, angle_rotate*math.pi/180.0)
							Vertex_3bis = geompy.MakeRotation(Vertex_3bis, Vector_rotatebis, angle_rotate*math.pi/180.0)
							Vertex_4bis = geompy.MakeRotation(Vertex_4bis, Vector_rotatebis, angle_rotate*math.pi/180.0)
							geompy.addToStudy(Vertex_0bis,'Vertex_0'+str(compt_point))
							geompy.addToStudy(Vertex_1bis,'Vertex_1'+str(compt_point))
							geompy.addToStudy(Vertex_2bis,'Vertex_2'+str(compt_point))
							geompy.addToStudy(Vertex_3bis,'Vertex_3'+str(compt_point))
							geompy.addToStudy(Vertex_4bis,'Vertex_4'+str(compt_point))
							
							Vertex_f3_extbis = geompy.MakeVertex(X_csv[compt_point]+3/2*pipe_r,Y_csv[compt_point]+signe*RC,Z_csv[compt_point]-3/2*pipe_r)
							Vertex_f4_extbis = geompy.MakeVertex(X_csv[compt_point]+3/2*pipe_r,Y_csv[compt_point]+signe*RC,Z_csv[compt_point]+3/2*pipe_r)
							Vertex_f1_extbis = geompy.MakeVertex(X_csv[compt_point]-3/2*pipe_r,Y_csv[compt_point]+signe*RC,Z_csv[compt_point]+3/2*pipe_r)
							Vertex_f2_extbis = geompy.MakeVertex(X_csv[compt_point]-3/2*pipe_r,Y_csv[compt_point]+signe*RC,Z_csv[compt_point]-3/2*pipe_r)
							geompy.addToStudy(Vertex_f1_extbis,'Vertex_f1_ext'+str(compt_point))
							geompy.addToStudy(Vertex_f2_extbis,'Vertex_f2_ext'+str(compt_point))
							geompy.addToStudy(Vertex_f3_extbis,'Vertex_f3_ext'+str(compt_point))
							geompy.addToStudy(Vertex_f4_extbis,'Vertex_f4_ext'+str(compt_point))
							

						elif compt0 == comptZ0 :	
							signe = (Z_csv[compt_point+1]-Z_csv[compt_point])/(abs(Z_csv[compt_point+1]-Z_csv[compt_point]))
							Vertex_0bis = geompy.MakeVertex(X_csv[compt_point],Y_csv[compt_point],Z_csv[compt_point]+signe*RC)
							Vertex_0bisp1 = geompy.MakeVertex(X_csv[compt_point+1],Y_csv[compt_point+1],Z_csv[compt_point+1]-signe*RC)
							Vertex_1bis = geompy.MakeVertex(X_csv[compt_point]+pipe_r,Y_csv[compt_point],Z_csv[compt_point]+signe*RC)
							Vertex_2bis = geompy.MakeVertex(X_csv[compt_point],Y_csv[compt_point]+pipe_r,Z_csv[compt_point]+signe*RC)
							Vertex_3bis = geompy.MakeVertex(X_csv[compt_point]-pipe_r,Y_csv[compt_point],Z_csv[compt_point]+signe*RC)
							Vertex_4bis = geompy.MakeVertex(X_csv[compt_point],Y_csv[compt_point]-pipe_r,Z_csv[compt_point]+signe*RC)
											
							Vertex_V1bis = geompy.MakeVertex(X_csv[compt_point+1],Y_csv[compt_point+1],Z_csv[compt_point+1])
							geompy.addToStudy(Vertex_V1bis,'Vertex_V1bis'+str(compt_point))

							Vector_rotatebis = geompy.MakeVector(Vertex_0bis, Vertex_V1bis)
							geompy.addToStudy(Vector_rotatebis,'Vector_rotate'+str(compt_point))
							
							if Z[comptZ0+1] > Z[comptZ0] : 
								angle_rotate = -45
							elif Z[comptZ0+1] < Z[comptZ0] :
								angle_rotate = +45
							
							Vertex_1bis = geompy.MakeRotation(Vertex_1bis, Vector_rotatebis, angle_rotate*math.pi/180.0)
							Vertex_2bis = geompy.MakeRotation(Vertex_2bis, Vector_rotatebis, angle_rotate*math.pi/180.0)
							Vertex_3bis = geompy.MakeRotation(Vertex_3bis, Vector_rotatebis, angle_rotate*math.pi/180.0)
							Vertex_4bis = geompy.MakeRotation(Vertex_4bis, Vector_rotatebis, angle_rotate*math.pi/180.0)
							geompy.addToStudy(Vertex_0bis,'Vertex_0'+str(compt_point))
							geompy.addToStudy(Vertex_1bis,'Vertex_1'+str(compt_point))
							geompy.addToStudy(Vertex_2bis,'Vertex_2'+str(compt_point))
							geompy.addToStudy(Vertex_3bis,'Vertex_3'+str(compt_point))
							geompy.addToStudy(Vertex_4bis,'Vertex_4'+str(compt_point))
							
							Vertex_f1_extbis = geompy.MakeVertex(X_csv[compt_point]+3/2*pipe_r,Y_csv[compt_point]-3/2*pipe_r,Z_csv[compt_point]+signe*RC)
							Vertex_f2_extbis = geompy.MakeVertex(X_csv[compt_point]+3/2*pipe_r,Y_csv[compt_point]+3/2*pipe_r,Z_csv[compt_point]+signe*RC)
							Vertex_f3_extbis = geompy.MakeVertex(X_csv[compt_point]-3/2*pipe_r,Y_csv[compt_point]+3/2*pipe_r,Z_csv[compt_point]+signe*RC)
							Vertex_f4_extbis = geompy.MakeVertex(X_csv[compt_point]-3/2*pipe_r,Y_csv[compt_point]-3/2*pipe_r,Z_csv[compt_point]+signe*RC)
							geompy.addToStudy(Vertex_f1_extbis,'Vertex_f1_ext'+str(compt_point))
							geompy.addToStudy(Vertex_f2_extbis,'Vertex_f2_ext'+str(compt_point))
							geompy.addToStudy(Vertex_f3_extbis,'Vertex_f3_ext'+str(compt_point))
							geompy.addToStudy(Vertex_f4_extbis,'Vertex_f4_ext'+str(compt_point))
					
							
						Line5bis = geompy.MakeLineTwoPnt(Vertex_1bis, Vertex_f1_extbis)		
						Line6bis = geompy.MakeLineTwoPnt(Vertex_2bis, Vertex_f2_extbis)	
						Line7bis = geompy.MakeLineTwoPnt(Vertex_3bis, Vertex_f3_extbis)	
						Line8bis = geompy.MakeLineTwoPnt(Vertex_4bis, Vertex_f4_extbis)
						geompy.addToStudy(Line5bis, 'Line5'+str(compt_point))	
						geompy.addToStudy(Line6bis, 'Line6'+str(compt_point))	
						geompy.addToStudy(Line7bis, 'Line7'+str(compt_point))	
						geompy.addToStudy(Line8bis, 'Line8'+str(compt_point))
						
						Line5bisp1 = geompy.MakeTranslationTwoPoints(Line5bis,Vertex_0bis,Vertex_0bisp1)
						Line6bisp1 = geompy.MakeTranslationTwoPoints(Line6bis,Vertex_0bis,Vertex_0bisp1)
						Line7bisp1 = geompy.MakeTranslationTwoPoints(Line7bis,Vertex_0bis,Vertex_0bisp1)
						Line8bisp1 = geompy.MakeTranslationTwoPoints(Line8bis,Vertex_0bis,Vertex_0bisp1)
						geompy.addToStudy(Line5bisp1, 'Line5_1'+str(compt_point))	
						geompy.addToStudy(Line6bisp1, 'Line6_1'+str(compt_point))	
						geompy.addToStudy(Line7bisp1, 'Line7_1'+str(compt_point))	
						geompy.addToStudy(Line8bisp1, 'Line8_1'+str(compt_point))
						
						Arc_1bis = geompy.MakeArcCenter(Vertex_0bis, Vertex_1bis, Vertex_2bis,False)
						Arc_2bis = geompy.MakeArcCenter(Vertex_0bis, Vertex_2bis, Vertex_3bis,False)
						Arc_3bis = geompy.MakeArcCenter(Vertex_0bis, Vertex_3bis, Vertex_4bis,False)
						Arc_4bis = geompy.MakeArcCenter(Vertex_0bis, Vertex_4bis, Vertex_1bis,False)
						geompy.addToStudy(Arc_1bis, 'Arc_1'+str(compt_point))	
						geompy.addToStudy(Arc_2bis, 'Arc_2'+str(compt_point))	
						geompy.addToStudy(Arc_3bis, 'Arc_3'+str(compt_point))	
						geompy.addToStudy(Arc_4bis, 'Arc_4'+str(compt_point))
						
						Arc_1bisp1 = geompy.MakeTranslationTwoPoints(Arc_1bis,Vertex_0bis,Vertex_0bisp1)
						Arc_2bisp1 = geompy.MakeTranslationTwoPoints(Arc_2bis,Vertex_0bis,Vertex_0bisp1)
						Arc_3bisp1 = geompy.MakeTranslationTwoPoints(Arc_3bis,Vertex_0bis,Vertex_0bisp1)
						Arc_4bisp1 = geompy.MakeTranslationTwoPoints(Arc_4bis,Vertex_0bis,Vertex_0bisp1)
						geompy.addToStudy(Arc_1bisp1, 'Arc_1_1'+str(compt_point))	
						geompy.addToStudy(Arc_2bisp1, 'Arc_2_1'+str(compt_point))	
						geompy.addToStudy(Arc_3bisp1, 'Arc_3_1'+str(compt_point))	
						geompy.addToStudy(Arc_4bisp1, 'Arc_4_1'+str(compt_point))
						
						Line1bis = geompy.MakeLineTwoPnt(Vertex_f1_extbis, Vertex_f2_extbis)
						Line2bis = geompy.MakeLineTwoPnt(Vertex_f2_extbis, Vertex_f3_extbis)
						Line3bis = geompy.MakeLineTwoPnt(Vertex_f3_extbis, Vertex_f4_extbis)	
						Line4bis = geompy.MakeLineTwoPnt(Vertex_f4_extbis, Vertex_f1_extbis)
						geompy.addToStudy(Line1bis, 'Line1'+str(compt_point))	
						geompy.addToStudy(Line2bis, 'Line2'+str(compt_point))	
						geompy.addToStudy(Line3bis, 'Line3'+str(compt_point))	
						geompy.addToStudy(Line4bis, 'Line4'+str(compt_point))
						
						Line1bisp1 = geompy.MakeTranslationTwoPoints(Line1bis,Vertex_0bis,Vertex_0bisp1)
						Line2bisp1 = geompy.MakeTranslationTwoPoints(Line2bis,Vertex_0bis,Vertex_0bisp1)
						Line3bisp1 = geompy.MakeTranslationTwoPoints(Line3bis,Vertex_0bis,Vertex_0bisp1)
						Line4bisp1 = geompy.MakeTranslationTwoPoints(Line4bis,Vertex_0bis,Vertex_0bisp1)
						geompy.addToStudy(Line1bisp1, 'Line1_1'+str(compt_point))	
						geompy.addToStudy(Line2bisp1, 'Line2_1'+str(compt_point))	
						geompy.addToStudy(Line3bisp1, 'Line3_1'+str(compt_point))	
						geompy.addToStudy(Line4bisp1, 'Line4_1'+str(compt_point))
						
						
						Line_1D_list.extend([Line5bis,Line6bis,Line7bis,Line8bis,Line5bisp1,Line6bisp1,Line7bisp1,Line8bisp1])
						Line_1D_list2.extend([Arc_1bis,Arc_2bis,Arc_3bis,Arc_4bis,Arc_1bisp1,Arc_2bisp1,Arc_3bisp1,Arc_4bisp1,Line1bis,Line2bis,Line3bis,Line4bis,Line1bisp1,Line2bisp1,Line3bisp1,Line4bisp1])
					
					if compt_point == n_points -3 :
						if compt1 == comptX1 :
							signe = (X_csv[compt_point+2]-X_csv[compt_point+1])/(abs(X_csv[compt_point+2]-X_csv[compt_point+1]))
							Vertex_0bis = geompy.MakeVertex(X_csv[compt_point+1]+signe*RC,Y_csv[compt_point+1],Z_csv[compt_point+1])
							Vertex_0bisp1 = geompy.MakeVertex(X_csv[compt_point+2]-signe*RC,Y_csv[compt_point+2],Z_csv[compt_point+2])
							Vertex_1bis = geompy.MakeVertex(X_csv[compt_point+1]+signe*RC,Y_csv[compt_point+1]+pipe_r,Z_csv[compt_point+1])
							Vertex_2bis = geompy.MakeVertex(X_csv[compt_point+1]+signe*RC,Y_csv[compt_point+1],Z_csv[compt_point+1]+pipe_r)
							Vertex_3bis = geompy.MakeVertex(X_csv[compt_point+1]+signe*RC,Y_csv[compt_point+1]-pipe_r,Z_csv[compt_point+1])
							Vertex_4bis = geompy.MakeVertex(X_csv[compt_point+1]+signe*RC,Y_csv[compt_point+1],Z_csv[compt_point+1]-pipe_r)
						
							DX_outletbox = signe*pipe_r
							DY_outletbox = 0.0
							DZ_outletbox = 0.0
						
							Vertex_V1bis = geompy.MakeVertex(X_csv[compt_point+2],Y_csv[compt_point+2],Z_csv[compt_point+2])
							geompy.addToStudy(Vertex_V1bis,'Vertex_V1bis'+str(compt_point+2))
							Vector_rotatebis = geompy.MakeVector(Vertex_0bis, Vertex_V1bis)
						
							geompy.addToStudy(Vector_rotatebis,'Vector_rotate'+str(compt_point+2))
							
							if X[comptX0+1] > X[comptX0] : 
								angle_rotate = -45
							elif X[comptX0+1] < X[comptX0] :
								angle_rotate = +45
							Vertex_1bis = geompy.MakeRotation(Vertex_1bis, Vector_rotatebis, angle_rotate*math.pi/180.0)
							Vertex_2bis = geompy.MakeRotation(Vertex_2bis, Vector_rotatebis, angle_rotate*math.pi/180.0)
							Vertex_3bis = geompy.MakeRotation(Vertex_3bis, Vector_rotatebis, angle_rotate*math.pi/180.0)
							Vertex_4bis = geompy.MakeRotation(Vertex_4bis, Vector_rotatebis, angle_rotate*math.pi/180.0)
							geompy.addToStudy(Vertex_0bis,'Vertex_0'+str(compt_point+1))
							geompy.addToStudy(Vertex_1bis,'Vertex_1'+str(compt_point+1))
							geompy.addToStudy(Vertex_2bis,'Vertex_2'+str(compt_point+1))
							geompy.addToStudy(Vertex_3bis,'Vertex_3'+str(compt_point+1))
							geompy.addToStudy(Vertex_4bis,'Vertex_4'+str(compt_point+1))
							
							Vertex_f1_extbis = geompy.MakeVertex(X_csv[compt_point+1]+signe*RC,Y_csv[compt_point+1]+3/2*pipe_r,Z_csv[compt_point+1]-3/2*pipe_r)
							Vertex_f2_extbis = geompy.MakeVertex(X_csv[compt_point+1]+signe*RC,Y_csv[compt_point+1]+3/2*pipe_r,Z_csv[compt_point+1]+3/2*pipe_r)
							Vertex_f3_extbis = geompy.MakeVertex(X_csv[compt_point+1]+signe*RC,Y_csv[compt_point+1]-3/2*pipe_r,Z_csv[compt_point+1]+3/2*pipe_r)
							Vertex_f4_extbis = geompy.MakeVertex(X_csv[compt_point+1]+signe*RC,Y_csv[compt_point+1]-3/2*pipe_r,Z_csv[compt_point+1]-3/2*pipe_r)
							geompy.addToStudy(Vertex_f1_extbis,'Vertex_f1_ext'+str(compt_point+1))
							geompy.addToStudy(Vertex_f2_extbis,'Vertex_f2_ext'+str(compt_point+1))
							geompy.addToStudy(Vertex_f3_extbis,'Vertex_f3_ext'+str(compt_point+1))
							geompy.addToStudy(Vertex_f4_extbis,'Vertex_f4_ext'+str(compt_point+1))
							
							Vertex_c1bisp1 = geompy.MakeVertex(X_csv[compt_point+2]-signe*RC,Y_csv[compt_point+2]+1/2*pipe_r,Z_csv[compt_point+2]-1/2*pipe_r)
							Vertex_c2bisp1 = geompy.MakeVertex(X_csv[compt_point+2]-signe*RC,Y_csv[compt_point+2]+1/2*pipe_r,Z_csv[compt_point+2]+1/2*pipe_r)
							Vertex_c3bisp1 = geompy.MakeVertex(X_csv[compt_point+2]-signe*RC,Y_csv[compt_point+2]-1/2*pipe_r,Z_csv[compt_point+2]+1/2*pipe_r)
							Vertex_c4bisp1 = geompy.MakeVertex(X_csv[compt_point+2]-signe*RC,Y_csv[compt_point+2]-1/2*pipe_r,Z_csv[compt_point+2]-1/2*pipe_r)
						
						elif compt1 == comptY1 :
							signe = (Y_csv[compt_point+2]-Y_csv[compt_point+1])/(abs(Y_csv[compt_point+2]-Y_csv[compt_point+1]))
							Vertex_0bis = geompy.MakeVertex(X_csv[compt_point+1],Y_csv[compt_point+1]+signe*RC,Z_csv[compt_point+1])
							Vertex_0bisp1 = geompy.MakeVertex(X_csv[compt_point+2],Y_csv[compt_point+2]-signe*RC,Z_csv[compt_point+2])
							Vertex_1bis = geompy.MakeVertex(X_csv[compt_point+1],Y_csv[compt_point+1]+signe*RC,Z_csv[compt_point+1]+pipe_r)
							Vertex_4bis = geompy.MakeVertex(X_csv[compt_point+1]+pipe_r,Y_csv[compt_point+1]+signe*RC,Z_csv[compt_point+1])
							Vertex_3bis = geompy.MakeVertex(X_csv[compt_point+1],Y_csv[compt_point+1]+signe*RC,Z_csv[compt_point+1]-pipe_r)
							Vertex_2bis = geompy.MakeVertex(X_csv[compt_point+1]-pipe_r,Y_csv[compt_point+1]+signe*RC,Z_csv[compt_point+1])
							
							DX_outletbox = 0.0
							DY_outletbox = signe*pipe_r
							DZ_outletbox = 0.0
							
							Vertex_V1bis = geompy.MakeVertex(X_csv[compt_point+2],Y_csv[compt_point+2],Z_csv[compt_point+2])
							geompy.addToStudy(Vertex_V1bis,'Vertex_V1bis'+str(compt_point+2))
							Vector_rotatebis = geompy.MakeVector(Vertex_0bis, Vertex_V1bis)
						
							geompy.addToStudy(Vector_rotatebis,'Vector_rotate'+str(compt_point+2))
							
							if Y[comptY0+1] > Y[comptY0] : 
								angle_rotate = -45
							elif Y[comptY0+1] < Y[comptY0] :
								angle_rotate = +45
							
							Vertex_1bis = geompy.MakeRotation(Vertex_1bis, Vector_rotatebis, angle_rotate*math.pi/180.0)
							Vertex_2bis = geompy.MakeRotation(Vertex_2bis, Vector_rotatebis, angle_rotate*math.pi/180.0)
							Vertex_3bis = geompy.MakeRotation(Vertex_3bis, Vector_rotatebis, angle_rotate*math.pi/180.0)
							Vertex_4bis = geompy.MakeRotation(Vertex_4bis, Vector_rotatebis, angle_rotate*math.pi/180.0)
							geompy.addToStudy(Vertex_0bis,'Vertex_0'+str(compt_point+1))
							geompy.addToStudy(Vertex_1bis,'Vertex_1'+str(compt_point+1))
							geompy.addToStudy(Vertex_2bis,'Vertex_2'+str(compt_point+1))
							geompy.addToStudy(Vertex_3bis,'Vertex_3'+str(compt_point+1))
							geompy.addToStudy(Vertex_4bis,'Vertex_4'+str(compt_point+1))
							
							Vertex_f3_extbis = geompy.MakeVertex(X_csv[compt_point+1]+3/2*pipe_r,Y_csv[compt_point+1]+signe*RC,Z_csv[compt_point+1]-3/2*pipe_r)
							Vertex_f4_extbis = geompy.MakeVertex(X_csv[compt_point+1]+3/2*pipe_r,Y_csv[compt_point+1]+signe*RC,Z_csv[compt_point+1]+3/2*pipe_r)
							Vertex_f1_extbis = geompy.MakeVertex(X_csv[compt_point+1]-3/2*pipe_r,Y_csv[compt_point+1]+signe*RC,Z_csv[compt_point+1]+3/2*pipe_r)
							Vertex_f2_extbis = geompy.MakeVertex(X_csv[compt_point+1]-3/2*pipe_r,Y_csv[compt_point+1]+signe*RC,Z_csv[compt_point+1]-3/2*pipe_r)
							geompy.addToStudy(Vertex_f1_extbis,'Vertex_f1_ext'+str(compt_point+1))
							geompy.addToStudy(Vertex_f2_extbis,'Vertex_f2_ext'+str(compt_point+1))
							geompy.addToStudy(Vertex_f3_extbis,'Vertex_f3_ext'+str(compt_point+1))
							geompy.addToStudy(Vertex_f4_extbis,'Vertex_f4_ext'+str(compt_point+1))
							
							Vertex_c3bisp1 = geompy.MakeVertex(X_csv[compt_point+2]+1/2*pipe_r,Y_csv[compt_point+2]-signe*RC,Z_csv[compt_point+2]-1/2*pipe_r)
							Vertex_c4bisp1 = geompy.MakeVertex(X_csv[compt_point+2]+1/2*pipe_r,Y_csv[compt_point+2]-signe*RC,Z_csv[compt_point+2]+1/2*pipe_r)
							Vertex_c1bisp1 = geompy.MakeVertex(X_csv[compt_point+2]-1/2*pipe_r,Y_csv[compt_point+2]-signe*RC,Z_csv[compt_point+2]+1/2*pipe_r)
							Vertex_c2bisp1 = geompy.MakeVertex(X_csv[compt_point+2]-1/2*pipe_r,Y_csv[compt_point+2]-signe*RC,Z_csv[compt_point+2]-1/2*pipe_r)
							
						elif compt1 == comptZ1 :	
							signe = (Z_csv[compt_point+2]-Z_csv[compt_point+1])/(abs(Z_csv[compt_point+2]-Z_csv[compt_point+1]))
							Vertex_0bis = geompy.MakeVertex(X_csv[compt_point+1],Y_csv[compt_point+1],Z_csv[compt_point+1]+signe*RC)
							Vertex_0bisp1 = geompy.MakeVertex(X_csv[compt_point+2],Y_csv[compt_point+2],Z_csv[compt_point+2]-signe*RC)
							Vertex_1bis = geompy.MakeVertex(X_csv[compt_point+1]+pipe_r,Y_csv[compt_point+1],Z_csv[compt_point+1]+signe*RC)
							Vertex_2bis = geompy.MakeVertex(X_csv[compt_point+1],Y_csv[compt_point+1]+pipe_r,Z_csv[compt_point+1]+signe*RC)
							Vertex_3bis = geompy.MakeVertex(X_csv[compt_point+1]-pipe_r,Y_csv[compt_point+1],Z_csv[compt_point+1]+signe*RC)
							Vertex_4bis = geompy.MakeVertex(X_csv[compt_point+1],Y_csv[compt_point+1]-pipe_r,Z_csv[compt_point+1]+signe*RC)
							
							DX_outletbox = 0.0
							DY_outletbox = 0.0
							DZ_outletbox = signe*pipe_r
							
							Vertex_V1bis = geompy.MakeVertex(X_csv[compt_point+2],Y_csv[compt_point+2],Z_csv[compt_point+2])
							geompy.addToStudy(Vertex_V1bis,'Vertex_V1bis'+str(compt_point+2))

							Vector_rotatebis = geompy.MakeVector(Vertex_0bis, Vertex_V1bis)
							geompy.addToStudy(Vector_rotatebis,'Vector_rotate'+str(compt_point+2))
							
							if Z[comptZ0+1] > Z[comptZ0] : 
								angle_rotate = -45
							elif Z[comptZ0+1] < Z[comptZ0] :
								angle_rotate = +45
							
							Vertex_1bis = geompy.MakeRotation(Vertex_1bis, Vector_rotatebis, angle_rotate*math.pi/180.0)
							Vertex_2bis = geompy.MakeRotation(Vertex_2bis, Vector_rotatebis, angle_rotate*math.pi/180.0)
							Vertex_3bis = geompy.MakeRotation(Vertex_3bis, Vector_rotatebis, angle_rotate*math.pi/180.0)
							Vertex_4bis = geompy.MakeRotation(Vertex_4bis, Vector_rotatebis, angle_rotate*math.pi/180.0)
							geompy.addToStudy(Vertex_0bis,'Vertex_0'+str(compt_point+1))
							geompy.addToStudy(Vertex_1bis,'Vertex_1'+str(compt_point+1))
							geompy.addToStudy(Vertex_2bis,'Vertex_2'+str(compt_point+1))
							geompy.addToStudy(Vertex_3bis,'Vertex_3'+str(compt_point+1))
							geompy.addToStudy(Vertex_4bis,'Vertex_4'+str(compt_point+1))
							
							
							Vertex_f1_extbis = geompy.MakeVertex(X_csv[compt_point+1]+3/2*pipe_r,Y_csv[compt_point+1]-3/2*pipe_r,Z_csv[compt_point+1]+signe*RC)
							Vertex_f2_extbis = geompy.MakeVertex(X_csv[compt_point+1]+3/2*pipe_r,Y_csv[compt_point+1]+3/2*pipe_r,Z_csv[compt_point+1]+signe*RC)
							Vertex_f3_extbis = geompy.MakeVertex(X_csv[compt_point+1]-3/2*pipe_r,Y_csv[compt_point+1]+3/2*pipe_r,Z_csv[compt_point+1]+signe*RC)
							Vertex_f4_extbis = geompy.MakeVertex(X_csv[compt_point+1]-3/2*pipe_r,Y_csv[compt_point+1]-3/2*pipe_r,Z_csv[compt_point+1]+signe*RC)
							geompy.addToStudy(Vertex_f1_extbis,'Vertex_f1_ext'+str(compt_point+1))
							geompy.addToStudy(Vertex_f2_extbis,'Vertex_f2_ext'+str(compt_point+1))
							geompy.addToStudy(Vertex_f3_extbis,'Vertex_f3_ext'+str(compt_point+1))
							geompy.addToStudy(Vertex_f4_extbis,'Vertex_f4_ext'+str(compt_point+1))	
							
							Vertex_c1bisp1 = geompy.MakeVertex(X_csv[compt_point+2]+1/2*pipe_r,Y_csv[compt_point+2]-1/2*pipe_r,Z_csv[compt_point+2]-signe*RC)
							Vertex_c2bisp1 = geompy.MakeVertex(X_csv[compt_point+2]+1/2*pipe_r,Y_csv[compt_point+2]+1/2*pipe_r,Z_csv[compt_point+2]-signe*RC)
							Vertex_c3bisp1 = geompy.MakeVertex(X_csv[compt_point+2]-1/2*pipe_r,Y_csv[compt_point+2]+1/2*pipe_r,Z_csv[compt_point+2]-signe*RC)
							Vertex_c4bisp1 = geompy.MakeVertex(X_csv[compt_point+2]-1/2*pipe_r,Y_csv[compt_point+2]-1/2*pipe_r,Z_csv[compt_point+2]-signe*RC)
			
					compt_point = compt_point + 1
				
				
			Sketch_pipe = geompy.MakeWire(sketch_list, 1e-07)	
			geompy.addToStudy(Sketch_pipe,'Sketch_pipe')

			### Circle and disk creation : 
				
			Arc_1 = geompy.MakeArcCenter(Vertex_0, Vertex_1, Vertex_2,False)
			Arc_2 = geompy.MakeArcCenter(Vertex_0, Vertex_2, Vertex_3,False)
			Arc_3 = geompy.MakeArcCenter(Vertex_0, Vertex_3, Vertex_4,False)
			Arc_4 = geompy.MakeArcCenter(Vertex_0, Vertex_4, Vertex_1,False)
			geompy.addToStudy(Arc_1, 'Arc_1')	
			geompy.addToStudy(Arc_2, 'Arc_2')	
			geompy.addToStudy(Arc_3, 'Arc_3')	
			geompy.addToStudy(Arc_4, 'Arc_4')

			Arc_1p1 = geompy.MakeTranslationTwoPoints(Arc_1,Vertex_0,Vertex_0p1)
			Arc_2p1 = geompy.MakeTranslationTwoPoints(Arc_2,Vertex_0,Vertex_0p1)
			Arc_3p1 = geompy.MakeTranslationTwoPoints(Arc_3,Vertex_0,Vertex_0p1)
			Arc_4p1 = geompy.MakeTranslationTwoPoints(Arc_4,Vertex_0,Vertex_0p1)
			geompy.addToStudy(Arc_1p1, 'Arc_1_1')	
			geompy.addToStudy(Arc_2p1, 'Arc_2_1')	
			geompy.addToStudy(Arc_3p1, 'Arc_3_1')	
			geompy.addToStudy(Arc_4p1, 'Arc_4_1')

			Arc_1m1 = geompy.MakeTranslation(Arc_1,DX_inletbox,DY_inletbox,DZ_inletbox)
			Arc_2m1 = geompy.MakeTranslation(Arc_2,DX_inletbox,DY_inletbox,DZ_inletbox)
			Arc_3m1 = geompy.MakeTranslation(Arc_3,DX_inletbox,DY_inletbox,DZ_inletbox)
			Arc_4m1 = geompy.MakeTranslation(Arc_4,DX_inletbox,DY_inletbox,DZ_inletbox)
			geompy.addToStudy(Arc_1m1, 'Arc_1m1')	
			geompy.addToStudy(Arc_2m1, 'Arc_2m1')	
			geompy.addToStudy(Arc_3m1, 'Arc_3m1')	
			geompy.addToStudy(Arc_4m1, 'Arc_4m1')

			Line_1D_list2.extend([Arc_1,Arc_2,Arc_3,Arc_4,Arc_1p1,Arc_2p1,Arc_3p1,Arc_4p1,Arc_1m1,Arc_2m1,Arc_3m1,Arc_4m1])

			Circle = geompy.MakeWire([Arc_1, Arc_2, Arc_3, Arc_4], 1e-07)

			Disque = geompy.MakeFaceWires([Circle], 1)

			geompy.addToStudy(Circle, 'Circle')
			geompy.addToStudy(Disque, 'Disque')	
			
				##Inlet creation
				### External line rectangle creation 
			Line1 = geompy.MakeLineTwoPnt(Vertex_f1_ext, Vertex_f2_ext)
			Line2 = geompy.MakeLineTwoPnt(Vertex_f2_ext, Vertex_f3_ext)
			Line3 = geompy.MakeLineTwoPnt(Vertex_f3_ext, Vertex_f4_ext)	
			Line4 = geompy.MakeLineTwoPnt(Vertex_f4_ext, Vertex_f1_ext)
			geompy.addToStudy(Line1, 'Line1')	
			geompy.addToStudy(Line2, 'Line2')	
			geompy.addToStudy(Line3, 'Line3')	
			geompy.addToStudy(Line4, 'Line4')

			Line1p1 = geompy.MakeTranslationTwoPoints(Line1,Vertex_0,Vertex_0p1)
			Line2p1 = geompy.MakeTranslationTwoPoints(Line2,Vertex_0,Vertex_0p1)
			Line3p1 = geompy.MakeTranslationTwoPoints(Line3,Vertex_0,Vertex_0p1)
			Line4p1 = geompy.MakeTranslationTwoPoints(Line4,Vertex_0,Vertex_0p1)
			geompy.addToStudy(Line1p1, 'Line5_1')	
			geompy.addToStudy(Line2p1, 'Line6_1')	
			geompy.addToStudy(Line3p1, 'Line7_1')	
			geompy.addToStudy(Line4p1, 'Line8_1')

			Line1m1 = geompy.MakeTranslation(Line1,DX_inletbox,DY_inletbox,DZ_inletbox)
			Line2m1 = geompy.MakeTranslation(Line2,DX_inletbox,DY_inletbox,DZ_inletbox)
			Line3m1 = geompy.MakeTranslation(Line3,DX_inletbox,DY_inletbox,DZ_inletbox)
			Line4m1 = geompy.MakeTranslation(Line4,DX_inletbox,DY_inletbox,DZ_inletbox)
			geompy.addToStudy(Line1m1, 'Line1_m1')	
			geompy.addToStudy(Line2m1, 'Line2_m1')	
			geompy.addToStudy(Line3m1, 'Line3_m1')	
			geompy.addToStudy(Line4m1, 'Line4_m1')

			Line_1D_list2.extend([Line1,Line2,Line3,Line4,Line1p1,Line2p1,Line3p1,Line4p1,Line1m1,Line2m1,Line3m1,Line4m1])

				### Line between circle and rectangle external at inlet

			Line5 = geompy.MakeLineTwoPnt(Vertex_1, Vertex_f1_ext)
			Line6 = geompy.MakeLineTwoPnt(Vertex_2, Vertex_f2_ext)	
			Line7 = geompy.MakeLineTwoPnt(Vertex_3, Vertex_f3_ext)	
			Line8 = geompy.MakeLineTwoPnt(Vertex_4, Vertex_f4_ext)
			geompy.addToStudy(Line5, 'Line5')	
			geompy.addToStudy(Line6, 'Line6')	
			geompy.addToStudy(Line7, 'Line7')	
			geompy.addToStudy(Line8, 'Line8')

			Line5p1 = geompy.MakeTranslationTwoPoints(Line5,Vertex_0,Vertex_0p1)
			Line6p1 = geompy.MakeTranslationTwoPoints(Line6,Vertex_0,Vertex_0p1)
			Line7p1 = geompy.MakeTranslationTwoPoints(Line7,Vertex_0,Vertex_0p1)
			Line8p1 = geompy.MakeTranslationTwoPoints(Line8,Vertex_0,Vertex_0p1)
			geompy.addToStudy(Line5p1, 'Line5_1')	
			geompy.addToStudy(Line6p1, 'Line6_1')	
			geompy.addToStudy(Line7p1, 'Line7_1')	
			geompy.addToStudy(Line8p1, 'Line8_1')

			Line5m1 = geompy.MakeTranslation(Line5,DX_inletbox,DY_inletbox,DZ_inletbox)
			Line6m1 = geompy.MakeTranslation(Line6,DX_inletbox,DY_inletbox,DZ_inletbox)
			Line7m1 = geompy.MakeTranslation(Line7,DX_inletbox,DY_inletbox,DZ_inletbox)
			Line8m1 = geompy.MakeTranslation(Line8,DX_inletbox,DY_inletbox,DZ_inletbox)
			geompy.addToStudy(Line5m1, 'Line5_m1')	
			geompy.addToStudy(Line6m1, 'Line6_m1')	
			geompy.addToStudy(Line7m1, 'Line7_m1')	
			geompy.addToStudy(Line8m1, 'Line8_m1')

			Line_1D_list.extend([Line5,Line6,Line7,Line8,Line5p1,Line6p1,Line7p1,Line8p1,Line5m1,Line6m1,Line7m1,Line8m1])

				### Line internal square for Inlet
			Line1_c = geompy.MakeLineTwoPnt(Vertex_c1, Vertex_c2)
			Line2_c = geompy.MakeLineTwoPnt(Vertex_c2, Vertex_c3)
			Line3_c = geompy.MakeLineTwoPnt(Vertex_c3, Vertex_c4)	
			Line4_c = geompy.MakeLineTwoPnt(Vertex_c4, Vertex_c1)
			geompy.addToStudy(Line1_c, 'Line1_c')	
			geompy.addToStudy(Line2_c, 'Line2_c')	
			geompy.addToStudy(Line3_c, 'Line3_c')	
			geompy.addToStudy(Line4_c, 'Line4_c')

				### Line between circle and internal square at inlet
			Line5_c = geompy.MakeLineTwoPnt(Vertex_1, Vertex_c1)
			Line6_c = geompy.MakeLineTwoPnt(Vertex_2, Vertex_c2)	
			Line7_c = geompy.MakeLineTwoPnt(Vertex_3, Vertex_c3)	
			Line8_c = geompy.MakeLineTwoPnt(Vertex_4, Vertex_c4)
			geompy.addToStudy(Line5_c, 'Line5_c')	
			geompy.addToStudy(Line6_c, 'Line6_c')	
			geompy.addToStudy(Line7_c, 'Line7_c')	
			geompy.addToStudy(Line8_c, 'Line8_c')

				###Creation of elementary faces at the beginning
			Face1 = geompy.MakeFaceWires([Line5,Arc_1,Line6,Line1], 1)
			Face2 = geompy.MakeFaceWires([Line6,Arc_2,Line7,Line2], 1)
			Face3 = geompy.MakeFaceWires([Line7,Arc_3,Line8,Line3], 1)
			Face4 = geompy.MakeFaceWires([Line8,Arc_4,Line5,Line4], 1)	
				
			geompy.addToStudy(Face1, 'Face1')	
			geompy.addToStudy(Face2, 'Face2')	
			geompy.addToStudy(Face3, 'Face3')	
			geompy.addToStudy(Face4, 'Face4')	

			Face1_c = geompy.MakeFaceWires([Line5_c,Arc_1,Line6_c,Line1_c], 1)
			Face2_c = geompy.MakeFaceWires([Line6_c,Arc_2,Line7_c,Line2_c], 1)
			Face3_c = geompy.MakeFaceWires([Line7_c,Arc_3,Line8_c,Line3_c], 1)
			Face4_c = geompy.MakeFaceWires([Line8_c,Arc_4,Line5_c,Line4_c], 1)	
			Facei_c = geompy.MakeFaceWires([Line1_c,Line2_c,Line3_c,Line4_c], 1)
				
			geompy.addToStudy(Face1_c, 'Face1_c')	
			geompy.addToStudy(Face2_c, 'Face2_c')	
			geompy.addToStudy(Face3_c, 'Face3_c')	
			geompy.addToStudy(Face4_c, 'Face4_c')	
			geompy.addToStudy(Facei_c, 'Facei_c')	

				### Outlet creation
				
			Vertex_1bisp1 = geompy.MakeTranslationTwoPoints(Vertex_1bis,Vertex_0bis,Vertex_0bisp1)
			Vertex_2bisp1 = geompy.MakeTranslationTwoPoints(Vertex_2bis,Vertex_0bis,Vertex_0bisp1)
			Vertex_3bisp1 = geompy.MakeTranslationTwoPoints(Vertex_3bis,Vertex_0bis,Vertex_0bisp1)
			Vertex_4bisp1 = geompy.MakeTranslationTwoPoints(Vertex_4bis,Vertex_0bis,Vertex_0bisp1)

			geompy.addToStudy(Vertex_1bisp1, 'Vertex_1bis_1')	
			geompy.addToStudy(Vertex_2bisp1, 'Vertex_2bis_1')	
			geompy.addToStudy(Vertex_3bisp1, 'Vertex_3bis_1')	
			geompy.addToStudy(Vertex_4bisp1, 'Vertex_4bis_1')

				
			Line5bis = geompy.MakeLineTwoPnt(Vertex_1bis, Vertex_f1_extbis)		
			Line6bis = geompy.MakeLineTwoPnt(Vertex_2bis, Vertex_f2_extbis)	
			Line7bis = geompy.MakeLineTwoPnt(Vertex_3bis, Vertex_f3_extbis)	
			Line8bis = geompy.MakeLineTwoPnt(Vertex_4bis, Vertex_f4_extbis)
			geompy.addToStudy(Line5bis, 'Line5bis')	
			geompy.addToStudy(Line6bis, 'Line6bis')	
			geompy.addToStudy(Line7bis, 'Line7bis')	
			geompy.addToStudy(Line8bis, 'Line8bis')

			Line5bisp1 = geompy.MakeTranslationTwoPoints(Line5bis,Vertex_0bis,Vertex_0bisp1)
			Line6bisp1 = geompy.MakeTranslationTwoPoints(Line6bis,Vertex_0bis,Vertex_0bisp1)
			Line7bisp1 = geompy.MakeTranslationTwoPoints(Line7bis,Vertex_0bis,Vertex_0bisp1)
			Line8bisp1 = geompy.MakeTranslationTwoPoints(Line8bis,Vertex_0bis,Vertex_0bisp1)
			geompy.addToStudy(Line5bisp1, 'Line5bis_1')	
			geompy.addToStudy(Line6bisp1, 'Line6bis_1')	
			geompy.addToStudy(Line7bisp1, 'Line7bis_1')	
			geompy.addToStudy(Line8bisp1, 'Line8bis_1')

			Line5bisp2 = geompy.MakeTranslation(Line5bisp1,DX_outletbox,DY_outletbox,DZ_outletbox)
			Line6bisp2 = geompy.MakeTranslation(Line6bisp1,DX_outletbox,DY_outletbox,DZ_outletbox)
			Line7bisp2 = geompy.MakeTranslation(Line7bisp1,DX_outletbox,DY_outletbox,DZ_outletbox)
			Line8bisp2 = geompy.MakeTranslation(Line8bisp1,DX_outletbox,DY_outletbox,DZ_outletbox)
			geompy.addToStudy(Line5bisp2, 'Line5bis_2')	
			geompy.addToStudy(Line6bisp2, 'Line6bis_2')	
			geompy.addToStudy(Line7bisp2, 'Line7bis_2')	
			geompy.addToStudy(Line8bisp2, 'Line8bis_2')

			Arc_1bis = geompy.MakeArcCenter(Vertex_0bis, Vertex_1bis, Vertex_2bis,False)
			Arc_2bis = geompy.MakeArcCenter(Vertex_0bis, Vertex_2bis, Vertex_3bis,False)
			Arc_3bis = geompy.MakeArcCenter(Vertex_0bis, Vertex_3bis, Vertex_4bis,False)
			Arc_4bis = geompy.MakeArcCenter(Vertex_0bis, Vertex_4bis, Vertex_1bis,False)
			geompy.addToStudy(Arc_1bis, 'Arcbis_1')
			geompy.addToStudy(Arc_2bis, 'Arcbis_2')	
			geompy.addToStudy(Arc_3bis, 'Arcbis_3')	
			geompy.addToStudy(Arc_4bis, 'Arcbis_4')

			Arc_1bisp1 = geompy.MakeTranslationTwoPoints(Arc_1bis,Vertex_0bis,Vertex_0bisp1)
			Arc_2bisp1 = geompy.MakeTranslationTwoPoints(Arc_2bis,Vertex_0bis,Vertex_0bisp1)
			Arc_3bisp1 = geompy.MakeTranslationTwoPoints(Arc_3bis,Vertex_0bis,Vertex_0bisp1)
			Arc_4bisp1 = geompy.MakeTranslationTwoPoints(Arc_4bis,Vertex_0bis,Vertex_0bisp1)
			geompy.addToStudy(Arc_1bisp1, 'Arc_1bis_1')	
			geompy.addToStudy(Arc_2bisp1, 'Arc_2bis_1')	
			geompy.addToStudy(Arc_3bisp1, 'Arc_3bis_1')	
			geompy.addToStudy(Arc_4bisp1, 'Arc_4bis_1')

			Arc_1bisp2 = geompy.MakeTranslation(Arc_1bisp1,DX_outletbox,DY_outletbox,DZ_outletbox)
			Arc_2bisp2 = geompy.MakeTranslation(Arc_2bisp1,DX_outletbox,DY_outletbox,DZ_outletbox)
			Arc_3bisp2 = geompy.MakeTranslation(Arc_3bisp1,DX_outletbox,DY_outletbox,DZ_outletbox)
			Arc_4bisp2 = geompy.MakeTranslation(Arc_4bisp1,DX_outletbox,DY_outletbox,DZ_outletbox)
			geompy.addToStudy(Arc_1bisp2, 'Arc_1bis_2')	
			geompy.addToStudy(Arc_2bisp2, 'Arc_2bis_2')	
			geompy.addToStudy(Arc_3bisp2, 'Arc_3bis_2')	
			geompy.addToStudy(Arc_4bisp2, 'Arc_4bis_2')

			Line1bis = geompy.MakeLineTwoPnt(Vertex_f1_extbis, Vertex_f2_extbis)
			Line2bis = geompy.MakeLineTwoPnt(Vertex_f2_extbis, Vertex_f3_extbis)
			Line3bis = geompy.MakeLineTwoPnt(Vertex_f3_extbis, Vertex_f4_extbis)	
			Line4bis = geompy.MakeLineTwoPnt(Vertex_f4_extbis, Vertex_f1_extbis)
			geompy.addToStudy(Line1bis, 'Line1bis')	
			geompy.addToStudy(Line2bis, 'Line2bis')	
			geompy.addToStudy(Line3bis, 'Line3bis')	
			geompy.addToStudy(Line4bis, 'Line4bis')

			Line1bisp1 = geompy.MakeTranslationTwoPoints(Line1bis,Vertex_0bis,Vertex_0bisp1)
			Line2bisp1 = geompy.MakeTranslationTwoPoints(Line2bis,Vertex_0bis,Vertex_0bisp1)
			Line3bisp1 = geompy.MakeTranslationTwoPoints(Line3bis,Vertex_0bis,Vertex_0bisp1)
			Line4bisp1 = geompy.MakeTranslationTwoPoints(Line4bis,Vertex_0bis,Vertex_0bisp1)
			geompy.addToStudy(Line1bisp1, 'Line1bis_1')	
			geompy.addToStudy(Line2bisp1, 'Line2bis_1')	
			geompy.addToStudy(Line3bisp1, 'Line3bis_1')	
			geompy.addToStudy(Line4bisp1, 'Line4bis_1')

			Line1bisp2 = geompy.MakeTranslation(Line1bisp1,DX_outletbox,DY_outletbox,DZ_outletbox)
			Line2bisp2 = geompy.MakeTranslation(Line2bisp1,DX_outletbox,DY_outletbox,DZ_outletbox)
			Line3bisp2 = geompy.MakeTranslation(Line3bisp1,DX_outletbox,DY_outletbox,DZ_outletbox)
			Line4bisp2 = geompy.MakeTranslation(Line4bisp1,DX_outletbox,DY_outletbox,DZ_outletbox)
			geompy.addToStudy(Line1bisp2, 'Line1bis_2')	
			geompy.addToStudy(Line2bisp2, 'Line2bis_2')	
			geompy.addToStudy(Line3bisp2, 'Line3bis_2')	
			geompy.addToStudy(Line4bisp2, 'Line4bis_2')

				### Line internal square for Outlet
			Line1bis_cp1 = geompy.MakeLineTwoPnt(Vertex_c1bisp1, Vertex_c2bisp1)
			Line2bis_cp1 = geompy.MakeLineTwoPnt(Vertex_c2bisp1, Vertex_c3bisp1)
			Line3bis_cp1 = geompy.MakeLineTwoPnt(Vertex_c3bisp1, Vertex_c4bisp1)
			Line4bis_cp1 = geompy.MakeLineTwoPnt(Vertex_c4bisp1, Vertex_c1bisp1)
			geompy.addToStudy(Line1bis_cp1, 'Line1bis_c_1')	
			geompy.addToStudy(Line2bis_cp1, 'Line2bis_c_1')	
			geompy.addToStudy(Line3bis_cp1, 'Line3bis_c_1')	
			geompy.addToStudy(Line4bis_cp1, 'Line4bis_c_1')

				### Line between circle and internal square at outlet
			Line5bis_cp1 = geompy.MakeLineTwoPnt(Vertex_1bisp1, Vertex_c1bisp1)
			Line6bis_cp1 = geompy.MakeLineTwoPnt(Vertex_2bisp1, Vertex_c2bisp1)	
			Line7bis_cp1 = geompy.MakeLineTwoPnt(Vertex_3bisp1, Vertex_c3bisp1)	
			Line8bis_cp1 = geompy.MakeLineTwoPnt(Vertex_4bisp1, Vertex_c4bisp1)
			geompy.addToStudy(Line5bis_cp1, 'Line5bis_c_1')	
			geompy.addToStudy(Line5bis_cp1, 'Line6bis_c_1')	
			geompy.addToStudy(Line5bis_cp1, 'Line7bis_c_1')	
			geompy.addToStudy(Line5bis_cp1, 'Line8bis_c_1')

			Line_1D_list.extend([Line5bis,Line6bis,Line7bis,Line8bis,Line5bisp1,Line6bisp1,Line7bisp1,Line8bisp1,Line5bisp2,Line6bisp2,Line7bisp2,Line8bisp2])
			Line_1D_list2.extend([Arc_1bis,Arc_2bis,Arc_3bis,Arc_4bis,Arc_1bisp1,Arc_2bisp1,Arc_3bisp1,Arc_4bisp1,Line1bis,Line2bis,Line3bis,Line4bis,Line1bisp1,Line2bisp1,Line3bisp1,Line4bisp1])
			Line_1D_list2.extend([Arc_1bisp2,Arc_2bisp2,Arc_3bisp2,Arc_4bisp2,Line1bisp2,Line2bisp2,Line3bisp2,Line4bisp2])

				### Face outlet
				
			Face1bisp1 = geompy.MakeFaceWires([Line5bisp1,Arc_1bisp1,Line6bisp1,Line1bisp1], 1)
			Face2bisp1 = geompy.MakeFaceWires([Line6bisp1,Arc_2bisp1,Line7bisp1,Line2bisp1], 1)
			Face3bisp1 = geompy.MakeFaceWires([Line7bisp1,Arc_3bisp1,Line8bisp1,Line3bisp1], 1)
			Face4bisp1 = geompy.MakeFaceWires([Line8bisp1,Arc_4bisp1,Line5bisp1,Line4bisp1], 1)	
			geompy.addToStudy(Face1bisp1, 'Face1bis_1')	
			geompy.addToStudy(Face2bisp1, 'Face2bis_2')	
			geompy.addToStudy(Face3bisp1, 'Face3bis_2')	
			geompy.addToStudy(Face4bisp1, 'Face4bis_2')	

			Face1bis_cp1 = geompy.MakeFaceWires([Line5bis_cp1,Arc_1bisp1,Line6bis_cp1,Line1bis_cp1], 1)
			Face2bis_cp1 = geompy.MakeFaceWires([Line6bis_cp1,Arc_2bisp1,Line7bis_cp1,Line2bis_cp1], 1)
			Face3bis_cp1 = geompy.MakeFaceWires([Line7bis_cp1,Arc_3bisp1,Line8bis_cp1,Line3bis_cp1], 1)
			Face4bis_cp1 = geompy.MakeFaceWires([Line8bis_cp1,Arc_4bisp1,Line5bis_cp1,Line4bis_cp1], 1)	
			Faceibis_cp1 = geompy.MakeFaceWires([Line1bis_cp1,Line2bis_cp1,Line3bis_cp1,Line4bis_cp1], 1)
			geompy.addToStudy(Face1bis_cp1, 'Face1bis_c_1')	
			geompy.addToStudy(Face2bis_cp1, 'Face2bis_c_1')	
			geompy.addToStudy(Face3bis_cp1, 'Face3bis_c_1')	
			geompy.addToStudy(Face4bis_cp1, 'Face4bis_c_1')	
			geompy.addToStudy(Faceibis_cp1, 'Faceibis_c_1')	


			Circlebis = geompy.MakeWire([Arc_1bisp1, Arc_2bisp1, Arc_3bisp1, Arc_4bisp1], 1e-07)

			Disquebis = geompy.MakeFaceWires([Circlebis], 1)

			geompy.addToStudy(Circlebis, 'Circlebis')
			geompy.addToStudy(Disquebis, 'Disquebis')
			
			### Fuse Line for 1D mesh hypothesis
			
			Fuse_Line_1D = geompy.MakeFuseList(Line_1D_list, True, False)
			geompy.addToStudy(Fuse_Line_1D,'Fuse_Line_1D')

			Fuse_Line_1D2 = geompy.MakeFuseList(Line_1D_list2, True, False)
			geompy.addToStudy(Fuse_Line_1D2,'Fuse_Line_1D2')
			

				###Creation of inlet box
			Face_box_inlet = geompy.MakeFuseList([Face1,Face2,Face3,Face4,Face1_c,Face2_c,Face3_c,Face4_c,Facei_c], True, False)
			geompy.addToStudy(Face_box_inlet,'Face_box_inlet')

			Box_inlet = geompy.MakePrismDXDYDZ(Face_box_inlet, DX_inletbox, DY_inletbox, DZ_inletbox)
			geompy.addToStudy(Box_inlet,'Box_inlet')

			Temp = geompy.GetInPlace(Box_inlet,Disque,True)
			Subshape1 = geompy.SubShapeAll(Temp,geompy.ShapeType['FACE'])
			Inlet_face = geompy.CreateGroup(Box_inlet, geompy.ShapeType['FACE'])
			geompy.UnionList(Inlet_face,Subshape1)
			geompy.addToStudyInFather(Box_inlet,Inlet_face, 'Inlet_face')

			Temp = geompy.GetInPlace(Box_inlet,Fuse_Line_1D,True)
			Subshape1 = geompy.SubShapeAll(Temp,geompy.ShapeType['EDGE'])
			Group_Line_1D_Inlet_box = geompy.CreateGroup(Box_inlet, geompy.ShapeType['EDGE'])
			geompy.UnionList(Group_Line_1D_Inlet_box,Subshape1)
			geompy.addToStudyInFather(Box_inlet,Group_Line_1D_Inlet_box, 'Group_Line_1D_Inlet_box')

			Temp = geompy.GetInPlace(Box_inlet,Fuse_Line_1D2,True)
			Subshape1 = geompy.SubShapeAll(Temp,geompy.ShapeType['EDGE'])
			Group_Line_1D2_Inlet_box = geompy.CreateGroup(Box_inlet, geompy.ShapeType['EDGE'])
			geompy.UnionList(Group_Line_1D2_Inlet_box,Subshape1)
			geompy.addToStudyInFather(Box_inlet,Group_Line_1D2_Inlet_box, 'Group_Line_1D2_Inlet_box')

				###Creation of outlet box
			Face_box_outlet = geompy.MakeFuseList([Face1bisp1,Face2bisp1,Face3bisp1,Face4bisp1,Face1bis_cp1,Face2bis_cp1,Face3bis_cp1,Face4bis_cp1,Faceibis_cp1], True, False)
			geompy.addToStudy(Face_box_outlet,'Face_box_outlet')

			Box_outlet = geompy.MakePrismDXDYDZ(Face_box_outlet , DX_outletbox, DY_outletbox, DZ_outletbox)
			geompy.addToStudy(Box_outlet,'Box_outlet')

			Temp = geompy.GetInPlace(Box_outlet,Disquebis,True)
			Subshape1 = geompy.SubShapeAll(Temp,geompy.ShapeType['FACE'])
			Outlet_face = geompy.CreateGroup(Box_outlet, geompy.ShapeType['FACE'])
			geompy.UnionList(Outlet_face,Subshape1)
			geompy.addToStudyInFather(Box_outlet,Outlet_face, 'Outlet_face')

			Temp = geompy.GetInPlace(Box_outlet,Fuse_Line_1D,True)
			Subshape1 = geompy.SubShapeAll(Temp,geompy.ShapeType['EDGE'])
			Group_Line_1D_outlet_box = geompy.CreateGroup(Box_outlet, geompy.ShapeType['EDGE'])
			geompy.UnionList(Group_Line_1D_outlet_box,Subshape1)
			geompy.addToStudyInFather(Box_outlet,Group_Line_1D_outlet_box, 'Group_Line_1D_Outlet_box')

			Temp = geompy.GetInPlace(Box_outlet,Fuse_Line_1D2,True)
			Subshape1 = geompy.SubShapeAll(Temp,geompy.ShapeType['EDGE'])
			Group_Line_1D2_outlet_box = geompy.CreateGroup(Box_outlet, geompy.ShapeType['EDGE'])
			geompy.UnionList(Group_Line_1D2_outlet_box,Subshape1)
			geompy.addToStudyInFather(Box_outlet,Group_Line_1D2_outlet_box, 'Group_Line_1D2_Outlet_box')


			### Creation of external and internal pipe
			## Creation of base shapes for external pipe and the create an extrusion along the path
			Fuse_ext_pipe = geompy.MakeFuseList([Face1, Face2, Face3, Face4], True, False)
			geompy.addToStudy(Fuse_ext_pipe,'Fuse_ext_pipe')

			Pipe_internal = geompy.MakePipe(Disque, Sketch_pipe)
			geompy.addToStudy(Pipe_internal,'Pipe_internal')

			Pipe_internal_face = geompy.CreateGroup(Pipe_internal, geompy.ShapeType['FACE'])
			Subshape1 = geompy.SubShapeAll(Pipe_internal,geompy.ShapeType['FACE'])
			geompy.UnionList(Pipe_internal_face,Subshape1)
			geompy.addToStudyInFather(Pipe_internal,Pipe_internal_face, 'Pipe_internal_face')

			Pipe_external = geompy.MakePipe(Fuse_ext_pipe, Sketch_pipe)

			Fuse_Box_tetra = geompy.MakeFuseList(Box_tetra_list, True, False)
			geompy.addToStudy(Fuse_Box_tetra,'Fuse_Box_tetra')
			
			if n_points != 2 :
			
				### Creation of the coude and groups
			
				Coude = geompy.MakeCommonList([Fuse_Box_tetra, Pipe_external], True)
				geompy.addToStudy(Coude,'Coude')

				Coude_faces = geompy.CreateGroup(Coude, geompy.ShapeType['FACE'])
				Subshape1 = geompy.SubShapeAll(Coude,geompy.ShapeType['FACE'])
				geompy.UnionList(Coude_faces,Subshape1)
				geompy.addToStudyInFather(Coude,Coude_faces, 'Coude_faces')

				Temp = geompy.GetInPlace(Coude,Pipe_internal_face,True)
				Subshape1 = geompy.SubShapeAll(Temp,geompy.ShapeType['FACE'])
				Pipe_face_contact_coude = geompy.CreateGroup(Coude, geompy.ShapeType['FACE'])
				geompy.UnionList(Pipe_face_contact_coude,Subshape1)
				geompy.addToStudyInFather(Coude,Pipe_face_contact_coude, 'Pipe_face_contact')

				### Cut the external pipe by the coude
				Pipe_external = geompy.MakeCutList(Pipe_external,[Coude])
				geompy.addToStudy(Pipe_external,'Pipe_external')
				
				### Cut the tetra box from by the coude
				Box_tetra_cut = geompy.MakeCutList(Fuse_Box_tetra,[Coude,Pipe_internal])
				geompy.addToStudy(Box_tetra_cut,'Box_tetra_cut')
				Box_tetra_face = geompy.CreateGroup(Box_tetra_cut, geompy.ShapeType['FACE'])
				Subshape1 = geompy.SubShapeAll(Box_tetra_cut,geompy.ShapeType['FACE'])
				geompy.UnionList(Box_tetra_face,Subshape1)
				geompy.addToStudyInFather(Box_tetra_cut,Box_tetra_face, 'Box_tetra_face')
				
				
				### group Line_1D_coude
				Temp = geompy.GetInPlace(Coude,Fuse_Line_1D,True)
				Subshape1 = geompy.SubShapeAll(Temp,geompy.ShapeType['EDGE'])
				Group_Line_1D_coude = geompy.CreateGroup(Coude, geompy.ShapeType['EDGE'])
				geompy.UnionList(Group_Line_1D_coude,Subshape1)
				geompy.addToStudyInFather(Coude,Group_Line_1D_coude, 'Group_Line_1D_coude')
				
				### group Line_1D2_coude
				Temp = geompy.GetInPlace(Coude,Fuse_Line_1D2,True)
				Subshape1 = geompy.SubShapeAll(Temp,geompy.ShapeType['EDGE'])
				Group_Line_1D2_coude = geompy.CreateGroup(Coude, geompy.ShapeType['EDGE'])
				geompy.UnionList(Group_Line_1D2_coude,Subshape1)
				geompy.addToStudyInFather(Coude,Group_Line_1D2_coude, 'Group_Line_1D2_coude')

				### group face contact between coude and box
				Temp = geompy.GetInPlace(Box_tetra_cut,Coude_faces,True)
				Subshape1 = geompy.SubShapeAll(Temp,geompy.ShapeType['FACE'])
				Face_contact_pipe = geompy.CreateGroup(Box_tetra_cut, geompy.ShapeType['FACE'])
				geompy.UnionList(Face_contact_pipe,Subshape1)
				geompy.addToStudyInFather(Box_tetra_cut,Face_contact_pipe, 'Face_contact_pipe')

				Temp = geompy.GetInPlace(Coude,Box_tetra_face,True)
				Subshape1 = geompy.SubShapeAll(Temp,geompy.ShapeType['FACE'])
				Face_contact_Box_tetra = geompy.CreateGroup(Coude, geompy.ShapeType['FACE'])
				geompy.UnionList(Face_contact_Box_tetra,Subshape1)
				geompy.addToStudyInFather(Coude,Face_contact_Box_tetra, 'Face_contact_Box_tetra')
				
			### group Line_1D_pipe	
			Temp = geompy.GetInPlace(Pipe_external,Fuse_Line_1D,True)
			Subshape1 = geompy.SubShapeAll(Temp,geompy.ShapeType['EDGE'])
			Group_Line_1D_pipe = geompy.CreateGroup(Pipe_external, geompy.ShapeType['EDGE'])
			geompy.UnionList(Group_Line_1D_pipe,Subshape1)
			geompy.addToStudyInFather(Pipe_external,Group_Line_1D_pipe, 'Group_Line_1D_pipe')
			
			### group Line_1D2_pipe
			Temp = geompy.GetInPlace(Pipe_external,Fuse_Line_1D2,True)
			Subshape1 = geompy.SubShapeAll(Temp,geompy.ShapeType['EDGE'])
			Group_Line_1D2_pipe = geompy.CreateGroup(Pipe_external, geompy.ShapeType['EDGE'])
			geompy.UnionList(Group_Line_1D2_pipe,Subshape1)
			geompy.addToStudyInFather(Pipe_external,Group_Line_1D2_pipe, 'Group_Line_1D2_pipe')
			
			### group of face in contact between internal pipe and external pipe
			Temp = geompy.GetInPlace(Pipe_external,Pipe_internal_face,True)
			Subshape1 = geompy.SubShapeAll(Temp,geompy.ShapeType['FACE'])
			Pipe_face_contact = geompy.CreateGroup(Pipe_external, geompy.ShapeType['FACE'])
			geompy.UnionList(Pipe_face_contact,Subshape1)
			geompy.addToStudyInFather(Pipe_external,Pipe_face_contact, 'Pipe_face_contact')
			
			Box_cut = geompy.MakeFuseList([Pipe_internal,Pipe_external,Box_inlet,Box_outlet,Fuse_Box_tetra])
			geompy.addToStudy(Box_cut,'Box_cut')
			Box_cut_room.append(Box_cut)
			
			Plan_partition_pipe = geompy.ExtractShapes(Box_cut,geompy.ShapeType["FACE"],True)
			for face in Plan_partition_pipe :
				Pipe_plan.append(geompy.MakePlaneFace(face,100))
			
			###
			### SMESH component
			###

			import  SMESH, SALOMEDS
			from salome.smesh import smeshBuilder

			smesh = smeshBuilder.New()
			if n_points != 2 : 

				Mesh_1 = smesh.Mesh(Coude)
				Regular_1D = Mesh_1.Segment()
				Number_of_Segments_1 = Regular_1D.NumberOfSegments(math.ceil(3.14*RC/(2*0.1)))
				Quadrangle_2D = Mesh_1.Quadrangle(algo=smeshBuilder.QUADRANGLE)
				Hexa_3D = Mesh_1.Hexahedron(algo=smeshBuilder.Hexa)
				Regular_1D_1 = Mesh_1.Segment(geom=Group_Line_1D_coude)
				Number_of_Segments_2 = Regular_1D_1.NumberOfSegments(n_cells)
				Regular_1D_2 = Mesh_1.Segment(geom=Group_Line_1D2_coude)
				Number_of_Segments_3 = Regular_1D_2.NumberOfSegments(math.ceil(3*pipe_r/size_cells))
				isDone = Mesh_1.Compute()
				Sub_mesh_1 = Regular_1D_1.GetSubMesh()
				Sub_mesh_2 = Regular_1D_2.GetSubMesh()
				Face_contact_Box_tetra = Mesh_1.GroupOnGeom(Face_contact_Box_tetra,'Face_contact_Box_tetra'+str(compt_pipe),SMESH.FACE)
				Pipe_face_contact_coude = Mesh_1.GroupOnGeom(Pipe_face_contact_coude,'Pipe_face_contact'+str(compt_pipe),SMESH.FACE)
				smesh.SetName(Mesh_1.GetMesh(), 'Coude_pipe'+str(compt_pipe))
				smesh.SetName(Sub_mesh_2, 'Sub-mesh_2')
				smesh.SetName(Sub_mesh_1, 'Sub-mesh_1')
				
				Mesh_3 = smesh.Mesh(Box_tetra_cut)
				NETGEN_1D_2D_3D = Mesh_3.Tetrahedron(algo=smeshBuilder.NETGEN_1D2D3D)
				NETGEN_3D_Parameters_1 = NETGEN_1D_2D_3D.Parameters()
				NETGEN_3D_Parameters_1.SetMaxSize( 0.1 )
				NETGEN_3D_Parameters_1.SetMinSize( 0.05 )
				NETGEN_3D_Parameters_1.SetSecondOrder( 0 )
				NETGEN_3D_Parameters_1.SetOptimize( 1 )
				NETGEN_3D_Parameters_1.SetFineness( 2 )
				NETGEN_3D_Parameters_1.SetChordalError( -1 )
				NETGEN_3D_Parameters_1.SetChordalErrorEnabled( 0 )
				NETGEN_3D_Parameters_1.SetUseSurfaceCurvature( 1 )
				NETGEN_3D_Parameters_1.SetFuseEdges( 1 )
				NETGEN_3D_Parameters_1.SetQuadAllowed( 0 )
				NETGEN_3D_Parameters_1.SetCheckChartBoundary( 248 )
				Import_1D2D = Mesh_3.UseExisting2DElements(geom=Face_contact_pipe)
				Source_Faces_1 = Import_1D2D.SourceFaces([ Face_contact_Box_tetra ],0.0)
				isDone = Mesh_3.Compute()
				smesh.SetName(Mesh_3.GetMesh(), 'Box_tetra'+str(compt_pipe))

			Mesh_2 = smesh.Mesh(Pipe_external)
			Regular_1D_3 = Mesh_2.Segment()
			Local_Length_1 = Regular_1D_3.LocalLength(0.1,None,1e-07)
			Quadrangle_2D_1 = Mesh_2.Quadrangle(algo=smeshBuilder.QUADRANGLE)
			Hexa_3D_1 = Mesh_2.Hexahedron(algo=smeshBuilder.Hexa)
			Regular_1D_4 = Mesh_2.Segment(geom=Group_Line_1D_pipe)
			Number_of_Segments_4 = Regular_1D_4.NumberOfSegments(n_cells)
			Regular_1D_5 = Mesh_2.Segment(geom=Group_Line_1D2_pipe)
			Number_of_Segments_5 = Regular_1D_5.NumberOfSegments(math.ceil(3*pipe_r/size_cells))
			isDone = Mesh_2.Compute()
			smesh.SetName(Mesh_2.GetMesh(), 'Pipe_external'+str(compt_pipe))
			Sub_mesh_3 = Regular_1D_4.GetSubMesh()
			Sub_mesh_4 = Regular_1D_5.GetSubMesh()
			smesh.SetName(Sub_mesh_3, 'Sub-mesh_3')
			smesh.SetName(Sub_mesh_4, 'Sub-mesh_4')
			Pipe_face_contact = Mesh_2.GroupOnGeom(Pipe_face_contact,'Pipe_face_contact'+str(compt_pipe),SMESH.FACE)
			
			aCriteria = []
			aCriterion = smesh.GetCriterion(SMESH.FACE,SMESH.FT_BelongToGeom,SMESH.FT_Undefined,Face1,SMESH.FT_LogicalOR)
			aCriteria.append(aCriterion)
			aCriterion = smesh.GetCriterion(SMESH.FACE,SMESH.FT_BelongToGeom,SMESH.FT_Undefined,Face2,SMESH.FT_LogicalOR)
			aCriteria.append(aCriterion)
			aCriterion = smesh.GetCriterion(SMESH.FACE,SMESH.FT_BelongToGeom,SMESH.FT_Undefined,Face3,SMESH.FT_LogicalOR)
			aCriteria.append(aCriterion)
			aCriterion = smesh.GetCriterion(SMESH.FACE,SMESH.FT_BelongToGeom,SMESH.FT_Undefined,Face4)
			aCriteria.append(aCriterion)
			aFilter = smesh.GetFilterFromCriteria(aCriteria)
			aFilter.SetMesh(Mesh_2.GetMesh())
			Inlet_pipe_box_wall_contact = Mesh_2.GroupOnFilter( SMESH.FACE, 'Inlet_pipe_box_wall_contact'+str(compt_pipe), aFilter)
			Inlet_pipe_box_wall_contact2 = Mesh_2.GroupOnFilter( SMESH.FACE, 'Room_exterior_walls', aFilter)
			
			aCriteria = []
			aCriterion = smesh.GetCriterion(SMESH.FACE,SMESH.FT_BelongToGeom,SMESH.FT_Undefined,Face1bisp1,SMESH.FT_LogicalOR)
			aCriteria.append(aCriterion)
			aCriterion = smesh.GetCriterion(SMESH.FACE,SMESH.FT_BelongToGeom,SMESH.FT_Undefined,Face2bisp1,SMESH.FT_LogicalOR)
			aCriteria.append(aCriterion)
			aCriterion = smesh.GetCriterion(SMESH.FACE,SMESH.FT_BelongToGeom,SMESH.FT_Undefined,Face3bisp1,SMESH.FT_LogicalOR)
			aCriteria.append(aCriterion)
			aCriterion = smesh.GetCriterion(SMESH.FACE,SMESH.FT_BelongToGeom,SMESH.FT_Undefined,Face4bisp1)
			aCriteria.append(aCriterion)
			aFilter = smesh.GetFilterFromCriteria(aCriteria)
			aFilter.SetMesh(Mesh_2.GetMesh())
			Inlet_pipe_box_wall_contact = Mesh_2.GroupOnFilter( SMESH.FACE, 'Outlet_pipe_box_wall_contact'+str(compt_pipe), aFilter)
			Inlet_pipe_box_wall_contact2 = Mesh_2.GroupOnFilter( SMESH.FACE, 'Room_exterior_walls', aFilter)

			Mesh_4 = smesh.Mesh(Box_inlet)
			Regular_1D_6 = Mesh_4.Segment()
			Local_Length_2 = Regular_1D_6.LocalLength(0.1,None,1e-07)
			Quadrangle_2D_2 = Mesh_4.Quadrangle(algo=smeshBuilder.QUADRANGLE)
			Hexa_3D_2 = Mesh_4.Hexahedron(algo=smeshBuilder.Hexa)
			Regular_1D_7 = Mesh_4.Segment(geom=Group_Line_1D_Inlet_box)
			Number_of_Segments_6 = Regular_1D_7.NumberOfSegments(n_cells)
			Regular_1D_8 = Mesh_4.Segment(geom=Group_Line_1D2_Inlet_box)
			Number_of_Segments_7 = Regular_1D_8.NumberOfSegments(math.ceil(3*pipe_r/size_cells))
			isDone = Mesh_4.Compute()
			smesh.SetName(Mesh_4.GetMesh(), 'Box_inlet'+str(compt_pipe))

			aCriteria = []
			aCriterion = smesh.GetCriterion(SMESH.FACE,SMESH.FT_BelongToGeom,SMESH.FT_Undefined,Inlet_face)
			aCriteria.append(aCriterion)
			aFilter = smesh.GetFilterFromCriteria(aCriteria)
			aFilter.SetMesh(Mesh_4.GetMesh())
			Inlet_pipe = Mesh_4.GroupOnFilter( SMESH.FACE, 'Inlet_pipe_face'+str(compt_pipe), aFilter)

			Mesh_5 = smesh.Mesh(Box_outlet)
			Regular_1D_9 = Mesh_5.Segment()
			Local_Length_3 = Regular_1D_9.LocalLength(0.1,None,1e-07)
			Quadrangle_2D_3 = Mesh_5.Quadrangle(algo=smeshBuilder.QUADRANGLE)
			Hexa_3D_3 = Mesh_5.Hexahedron(algo=smeshBuilder.Hexa)
			Regular_1D_10 = Mesh_5.Segment(geom=Group_Line_1D_outlet_box)
			Number_of_Segments_8 = Regular_1D_10.NumberOfSegments(n_cells)
			Regular_1D_11 = Mesh_5.Segment(geom=Group_Line_1D2_outlet_box)
			Number_of_Segments_9 = Regular_1D_11.NumberOfSegments(math.ceil(3*pipe_r/size_cells))
			isDone = Mesh_5.Compute()
			smesh.SetName(Mesh_5.GetMesh(), 'Box_outlet'+str(compt_pipe))

			aCriteria = []
			aCriterion = smesh.GetCriterion(SMESH.FACE,SMESH.FT_BelongToGeom,SMESH.FT_Undefined,Outlet_face)
			aCriteria.append(aCriterion)
			aFilter = smesh.GetFilterFromCriteria(aCriteria)
			aFilter.SetMesh(Mesh_5.GetMesh())
			Outlet_pipe = Mesh_5.GroupOnFilter( SMESH.FACE, 'Outlet_pipe_face'+str(compt_pipe), aFilter)

			compt_pipe = compt_pipe +1
			
		Local_boxes = uCF.Boxes(geompy=geompy)
		
		for box in Box_cut_room : 
			Box1 = Local_boxes.box(name="Box_pipe")
			Box1.set_Geom(box)
			Box1.Generate_Partition_Plan()
			self.Cut_objects.append(Box1)
		
		Pipe_return[0] = Box_cut_room
		Pipe_return[1] = Pipe_plan
		
	#Function to get the list of all pipes object
	def get_pipe(self):
		return self.__Pipes
	
	#Function to get the list of all pipes names
	def get_names(self) :
		return self.__Names 
	
class Group():
	def __init__(self,group,name,type):
		self.group = group #Group object
		self.name = name #Name of the group
		self.type = type #Type of the shape
		self.mesh = None
		
class Pipe() :
	def __init__(self,geompy,smesh,name):
		self.__Name = name 
		self.Elem_pipe = []
		self.Cut_objects = []
		self.Auxiliary_object = []
		
class Elem_pipe() : 
	def __init__(self,geompy,smesh,name) :
		self.__Name = name
		self.type = ''
		self.geom_object = None
		
class External_air() :
	def __init__(self,name,geompy,smesh) :
		self.Name = name
		self.Parent_object = None
		self.smesh= smesh
		self.geompy = geompy
		self.Geom = None
		self.Extract_pipe = None
		self.mesh = None
		self.Group = []
		self.Line_1D1 = None
		self.Line_1D2 = None
		self.Line_1D3 = None
		self.diameter = None
		self.L = None
		self.W = None
		self.Inlet_normal = None
		self.Outlet_normal = None
		self.Inlet_position = None
		self.Outlet_position = None
		self.Vertex_RC = None
		self.Length = None
		self.Vertex_Center_In= None
		self.Vertex_Center_Out = None
		self.Vector_rotate = None
		self.angle_rotate = None
		self.pipe_ext_r = None
		self.Ext_air_size = None
		self.Sketch = None
		self.n_cells_thick = 2
		self.n_cells_larg = 5
		self.cells_size_long = 0.2
		self.dumpPath=None
		
	def Generate_straigth_pipe(self) :
		geompy=self.geompy
		
		if (self.Outlet_normal == [1,0,0] or self.Outlet_normal==[-1,0,0]):
            
			Vertex_f1_ext = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1]-(self.ins_r+self.Ext_air_size),self.Inlet_position[2]-(self.ins_r+self.Ext_air_size))
			
			Vertex_f2_ext = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1]-(self.ins_r+self.Ext_air_size),self.Inlet_position[2]+(self.ins_r+self.Ext_air_size))
			
			Vertex_f3_ext = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1]+(self.ins_r+self.Ext_air_size),self.Inlet_position[2]+(self.ins_r+self.Ext_air_size))
			
			Vertex_f4_ext = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1]+(self.ins_r+self.Ext_air_size),self.Inlet_position[2]-(self.ins_r+self.Ext_air_size))

			Vertex_1_ins = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1],self.Inlet_position[2]-self.ins_r)
			
			Vertex_2_ins = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1]-self.ins_r,self.Inlet_position[2])
			
			Vertex_3_ins = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1],self.Inlet_position[2]+self.ins_r)
			
			Vertex_4_ins = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1]+self.ins_r,self.Inlet_position[2])
			
			Vertex_Inlet_1 = Vertex_f1_ext 
			
			Vertex_Inlet_2 = Vertex_f2_ext
			
			Vertex_Inlet_3 = Vertex_f3_ext
			
			Vertex_Inlet_4 = Vertex_f4_ext
		
		elif (self.Outlet_normal == [0,1,0] or self.Outlet_normal==[0,1,0]):
			
			Vertex_f1_ext = geompy.MakeVertex(self.Inlet_position[0]+(self.ins_r+self.Ext_air_size),self.Inlet_position[1],self.Inlet_position[2]-(self.ins_r+self.Ext_air_size))
			
			Vertex_f2_ext = geompy.MakeVertex(self.Inlet_position[0]+(self.ins_r+self.Ext_air_size),self.Inlet_position[1],self.Inlet_position[2]+(self.ins_r+self.Ext_air_size))
			
			Vertex_f3_ext = geompy.MakeVertex(self.Inlet_position[0]-(self.ins_r+self.Ext_air_size),self.Inlet_position[1],self.Inlet_position[2]+(self.ins_r+self.Ext_air_size))
			
			Vertex_f4_ext = geompy.MakeVertex(self.Inlet_position[0]-(self.ins_r+self.Ext_air_size),self.Inlet_position[1],self.Inlet_position[2]-(self.ins_r+self.Ext_air_size))
			
			Vertex_1_ins = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1],self.Inlet_position[2]-self.ins_r)
			
			Vertex_2_ins = geompy.MakeVertex(self.Inlet_position[0]+self.ins_r,self.Inlet_position[1],self.Inlet_position[2])
			
			Vertex_3_ins = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1],self.Inlet_position[2]+self.ins_r)
			
			Vertex_4_ins = geompy.MakeVertex(self.Inlet_position[0]-self.ins_r,self.Inlet_position[1],self.Inlet_position[2])
			
			Vertex_Inlet_1 = Vertex_f1_ext 
			
			Vertex_Inlet_2 = Vertex_f2_ext
			
			Vertex_Inlet_3 = Vertex_f3_ext
			
			Vertex_Inlet_4 = Vertex_f4_ext
		
		elif (self.Outlet_normal == [0,0,1] or self.Outlet_normal==[0,0,-1]): 
			
			Vertex_f1_ext = geompy.MakeVertex(self.Inlet_position[0]-(self.ins_r+self.Ext_air_size),self.Inlet_position[1]-(self.ins_r+self.Ext_air_size),self.Inlet_position[2])
			
			Vertex_f2_ext = geompy.MakeVertex(self.Inlet_position[0]-(self.ins_r + self.Ext_air_size),self.Inlet_position[1]+(self.ins_r+self.Ext_air_size),self.Inlet_position[2])
			
			Vertex_f3_ext = geompy.MakeVertex(self.Inlet_position[0]+self.ins_r+self.Ext_air_size,self.Inlet_position[1]+(self.ins_r+self.Ext_air_size),self.Inlet_position[2])
			
			Vertex_f4_ext = geompy.MakeVertex(self.Inlet_position[0]+(self.ins_r+self.Ext_air_size),self.Inlet_position[1]-(self.ins_r+self.Ext_air_size),self.Inlet_position[2])
			
			Vertex_1_ins = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1]-self.ins_r,self.Inlet_position[2])
			
			Vertex_2_ins = geompy.MakeVertex(self.Inlet_position[0]-self.ins_r,self.Inlet_position[1],self.Inlet_position[2])
			
			Vertex_3_ins = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1]+self.ins_r,self.Inlet_position[2])
			
			Vertex_4_ins = geompy.MakeVertex(self.Inlet_position[0]+self.ins_r,self.Inlet_position[1],self.Inlet_position[2])
			
			Vertex_Inlet_1 = Vertex_f1_ext 
			
			Vertex_Inlet_2 = Vertex_f2_ext
			
			Vertex_Inlet_3 = Vertex_f3_ext
			
			Vertex_Inlet_4 = Vertex_f4_ext
			
		Vertex_1_ins = geompy.MakeRotation(Vertex_1_ins, self.Vector_rotate, self.angle_rotate*math.pi/180.0)
		Vertex_2_ins = geompy.MakeRotation(Vertex_2_ins, self.Vector_rotate, self.angle_rotate*math.pi/180.0)
		Vertex_3_ins = geompy.MakeRotation(Vertex_3_ins, self.Vector_rotate, self.angle_rotate*math.pi/180.0)
		Vertex_4_ins = geompy.MakeRotation(Vertex_4_ins, self.Vector_rotate, self.angle_rotate*math.pi/180.0)
		
		Vertex_f1_ext_bis = geompy.MakeTranslationTwoPoints(Vertex_f1_ext,self.Vertex_Center_In,self.Vertex_Center_Out)
		Vertex_f2_ext_bis = geompy.MakeTranslationTwoPoints(Vertex_f2_ext,self.Vertex_Center_In,self.Vertex_Center_Out)
		Vertex_f3_ext_bis = geompy.MakeTranslationTwoPoints(Vertex_f3_ext,self.Vertex_Center_In,self.Vertex_Center_Out)
		Vertex_f4_ext_bis = geompy.MakeTranslationTwoPoints(Vertex_f4_ext,self.Vertex_Center_In,self.Vertex_Center_Out)
		
		Vertex_1_ins_bis = geompy.MakeTranslationTwoPoints(Vertex_1_ins,self.Vertex_Center_In,self.Vertex_Center_Out)
		Vertex_2_ins_bis = geompy.MakeTranslationTwoPoints(Vertex_2_ins,self.Vertex_Center_In,self.Vertex_Center_Out)
		Vertex_3_ins_bis = geompy.MakeTranslationTwoPoints(Vertex_3_ins,self.Vertex_Center_In,self.Vertex_Center_Out)
		Vertex_4_ins_bis = geompy.MakeTranslationTwoPoints(Vertex_4_ins,self.Vertex_Center_In,self.Vertex_Center_Out)
		
		geompy.addToStudy(Vertex_f1_ext,'Vertex_f1_ext')
		geompy.addToStudy(Vertex_f2_ext,'Vertex_f2_ext')
		geompy.addToStudy(Vertex_f3_ext,'Vertex_f3_ext')
		geompy.addToStudy(Vertex_f4_ext,'Vertex_f4_ext')
		geompy.addToStudy(Vertex_f1_ext_bis,'Vertex_f1_ext_bis')
		geompy.addToStudy(Vertex_f2_ext_bis,'Vertex_f2_ext_bis')
		geompy.addToStudy(Vertex_f3_ext_bis,'Vertex_f3_ext_bis')
		geompy.addToStudy(Vertex_f4_ext_bis,'Vertex_f4_ext_bis')
		geompy.addToStudy(Vertex_1_ins,'Vertex_1_ins')
		geompy.addToStudy(Vertex_2_ins,'Vertex_2_ins')
		geompy.addToStudy(Vertex_3_ins,'Vertex_3_ins')
		geompy.addToStudy(Vertex_4_ins,'Vertex_4_ins')
		geompy.addToStudy(Vertex_1_ins_bis,'Vertex_1_ins_bis')
		geompy.addToStudy(Vertex_2_ins_bis,'Vertex_2_ins_bis')
		geompy.addToStudy(Vertex_3_ins_bis,'Vertex_3_ins_bis')
		geompy.addToStudy(Vertex_4_ins_bis,'Vertex_4_ins_bis')
		geompy.addToStudy(Vertex_Inlet_1,'Vertex_Inlet_1')
		geompy.addToStudy(Vertex_Inlet_2,'Vertex_Inlet_2')
		geompy.addToStudy(Vertex_Inlet_3,'Vertex_Inlet_3')
		geompy.addToStudy(Vertex_Inlet_4,'Vertex_Inlet_4')
		
		###Arc and lines creations
		Arc_1_ins = geompy.MakeArcCenter(self.Vertex_Center_In,Vertex_1_ins,Vertex_2_ins)
		Arc_2_ins = geompy.MakeArcCenter(self.Vertex_Center_In,Vertex_2_ins,Vertex_3_ins)
		Arc_3_ins = geompy.MakeArcCenter(self.Vertex_Center_In,Vertex_3_ins,Vertex_4_ins)
		Arc_4_ins = geompy.MakeArcCenter(self.Vertex_Center_In,Vertex_4_ins,Vertex_1_ins)
		
		Arc_1_ins_bis = geompy.MakeArcCenter(self.Vertex_Center_Out,Vertex_1_ins_bis,Vertex_2_ins_bis)
		Arc_2_ins_bis = geompy.MakeArcCenter(self.Vertex_Center_Out,Vertex_2_ins_bis,Vertex_3_ins_bis)
		Arc_3_ins_bis = geompy.MakeArcCenter(self.Vertex_Center_Out,Vertex_3_ins_bis,Vertex_4_ins_bis)
		Arc_4_ins_bis = geompy.MakeArcCenter(self.Vertex_Center_Out,Vertex_4_ins_bis,Vertex_1_ins_bis)
		
		Line_f1_ext = geompy.MakeLineTwoPnt(Vertex_f1_ext, Vertex_f2_ext)
		Line_f2_ext = geompy.MakeLineTwoPnt(Vertex_f2_ext, Vertex_f3_ext)
		Line_f3_ext = geompy.MakeLineTwoPnt(Vertex_f3_ext, Vertex_f4_ext)
		Line_f4_ext = geompy.MakeLineTwoPnt(Vertex_f4_ext, Vertex_f1_ext)
		
		Line_f1_ext_bis = geompy.MakeLineTwoPnt(Vertex_f1_ext_bis, Vertex_f2_ext_bis)
		Line_f2_ext_bis = geompy.MakeLineTwoPnt(Vertex_f2_ext_bis, Vertex_f3_ext_bis)
		Line_f3_ext_bis = geompy.MakeLineTwoPnt(Vertex_f3_ext_bis, Vertex_f4_ext_bis)
		Line_f4_ext_bis = geompy.MakeLineTwoPnt(Vertex_f4_ext_bis, Vertex_f1_ext_bis)
		
		Line_diag_ext1 = geompy.MakeLineTwoPnt(Vertex_f1_ext, Vertex_1_ins)
		Line_diag_ext2 = geompy.MakeLineTwoPnt(Vertex_f2_ext, Vertex_2_ins)
		Line_diag_ext3 = geompy.MakeLineTwoPnt(Vertex_f3_ext, Vertex_3_ins)
		Line_diag_ext4 = geompy.MakeLineTwoPnt(Vertex_f4_ext, Vertex_4_ins)
		
		Line_diag_ext1_bis = geompy.MakeLineTwoPnt(Vertex_f1_ext_bis, Vertex_1_ins_bis)
		Line_diag_ext2_bis = geompy.MakeLineTwoPnt(Vertex_f2_ext_bis, Vertex_2_ins_bis)
		Line_diag_ext3_bis = geompy.MakeLineTwoPnt(Vertex_f3_ext_bis, Vertex_3_ins_bis)
		Line_diag_ext4_bis = geompy.MakeLineTwoPnt(Vertex_f4_ext_bis, Vertex_4_ins_bis)
		
		Line_Inlet_1 = geompy.MakeLineTwoPnt(Vertex_Inlet_1,Vertex_Inlet_2)
		Line_Inlet_2 = geompy.MakeLineTwoPnt(Vertex_Inlet_2,Vertex_Inlet_3)
		Line_Inlet_3 = geompy.MakeLineTwoPnt(Vertex_Inlet_3,Vertex_Inlet_4)
		Line_Inlet_4 = geompy.MakeLineTwoPnt(Vertex_Inlet_4,Vertex_Inlet_1)
		
		Line_1D1_ext = geompy.MakeFuseList([Line_diag_ext1,Line_diag_ext2,Line_diag_ext3,Line_diag_ext4,Line_diag_ext1_bis,Line_diag_ext2_bis,Line_diag_ext3_bis,Line_diag_ext4_bis], True, False) 
		geompy.addToStudy(Line_1D1_ext,'Line_1D1_ext')
		
		Line_1D2_ext = geompy.MakeFuseList([Arc_1_ins,Arc_2_ins,Arc_3_ins,Arc_4_ins,Arc_1_ins_bis,Arc_2_ins_bis,Arc_3_ins_bis,Arc_4_ins_bis,Line_f1_ext,Line_f2_ext,Line_f3_ext,Line_f4_ext,Line_f1_ext_bis,Line_f2_ext_bis,Line_f3_ext_bis,Line_f4_ext_bis], True, False) 
		geompy.addToStudy(Line_1D2_ext,'Line_1D2_ext')
		
		self.Line_1D1 = Line_1D1_ext
		self.Line_1D2 = Line_1D2_ext
		
		geompy.addToStudy(Arc_1_ins,"Arc_1_ins")
		geompy.addToStudy(Arc_2_ins,"Arc_2_ins")
		geompy.addToStudy(Arc_3_ins,"Arc_3_ins")
		geompy.addToStudy(Arc_4_ins,"Arc_4_ins")
		geompy.addToStudy(Arc_1_ins_bis,"Arc_1_ins_bis")
		geompy.addToStudy(Arc_2_ins_bis,"Arc_2_ins_bis")
		geompy.addToStudy(Arc_3_ins_bis,"Arc_3_ins_bis")
		geompy.addToStudy(Arc_4_ins_bis,"Arc_4_ins_bis")
		geompy.addToStudy(Line_f1_ext,"Line_f1_ext")
		geompy.addToStudy(Line_f2_ext,"Line_f2_ext")
		geompy.addToStudy(Line_f3_ext,"Line_f3_ext")
		geompy.addToStudy(Line_f4_ext,"Line_f4_ext")
		geompy.addToStudy(Line_f1_ext_bis,"Line_f1_ext_bis")
		geompy.addToStudy(Line_f2_ext_bis,"Line_f2_ext_bis")
		geompy.addToStudy(Line_f3_ext_bis,"Line_f3_ext_bis")
		geompy.addToStudy(Line_f4_ext_bis,"Line_f4_ext_bis")
		geompy.addToStudy(Line_diag_ext1,"Line_diag_ext1")
		geompy.addToStudy(Line_diag_ext2,"Line_diag_ext2")
		geompy.addToStudy(Line_diag_ext3,"Line_diag_ext3")
		geompy.addToStudy(Line_diag_ext4,"Line_diag_ext4")
		geompy.addToStudy(Line_diag_ext1_bis,"Line_diag_ext1_bis")
		geompy.addToStudy(Line_diag_ext2_bis,"Line_diag_ext2_bis")
		geompy.addToStudy(Line_diag_ext3_bis,"Line_diag_ext3_bis")
		geompy.addToStudy(Line_diag_ext4_bis,"Line_diag_ext4_bis")
		geompy.addToStudy(Vertex_Inlet_1,'Vertex_Inlet_1')
		geompy.addToStudy(Vertex_Inlet_2,'Vertex_Inlet_2')
		geompy.addToStudy(Vertex_Inlet_3,'Vertex_Inlet_3')
		geompy.addToStudy(Vertex_Inlet_4,'Vertex_Inlet_4')
		
		#Face creation 
		
		Face_ext1 = geompy.MakeFaceWires([Line_diag_ext1,Arc_1_ins,Line_diag_ext2,Line_f1_ext],1)
		Face_ext2 = geompy.MakeFaceWires([Line_diag_ext2,Arc_2_ins,Line_diag_ext3,Line_f2_ext],1)
		Face_ext3 = geompy.MakeFaceWires([Line_diag_ext3,Arc_3_ins,Line_diag_ext4,Line_f3_ext],1)
		Face_ext4 = geompy.MakeFaceWires([Line_diag_ext4,Arc_4_ins,Line_diag_ext1,Line_f4_ext],1)
		
		geompy.addToStudy(Face_ext1,"Face_ext1")
		geompy.addToStudy(Face_ext2,"Face_ext2")
		geompy.addToStudy(Face_ext3,"Face_ext3")
		geompy.addToStudy(Face_ext4,"Face_ext4")
		
		
		Inlet_face = geompy.MakeFaceWires([Line_Inlet_1,Line_Inlet_2,Line_Inlet_3,Line_Inlet_4],1)
		geompy.addToStudy(Inlet_face,'Inlet_face')
		
		Outlet_face = geompy.MakeTranslationTwoPoints(Inlet_face,self.Vertex_Center_In,self.Vertex_Center_Out)
		geompy.addToStudy(Outlet_face,'Outlet_face')
		
		#Circle and pipe creation for groups
		
		Circle_ins = geompy.MakeFuseList([Arc_1_ins,Arc_2_ins,Arc_3_ins,Arc_4_ins])
		Ins_ext_face = geompy.MakePipe(Circle_ins, self.Sketch)
		
		#Pipe creation
		Fuse_ext_air = geompy.MakeFuseList([Face_ext1, Face_ext2, Face_ext3, Face_ext4], True, False)
		geompy.addToStudy(Fuse_ext_air,'Fuse_ext_air')
		Pipe_external = geompy.MakePipe(Fuse_ext_air, self.Sketch)
		geompy.addToStudy(Pipe_external,"Pipe_external")
		
		self.Geom = Pipe_external
		
		#Group creation 
		Temp = geompy.GetInPlace(Pipe_external,self.Line_1D1,True)
		Subshape1 = geompy.SubShapeAll(Temp,geompy.ShapeType['EDGE'])
		Group_Line_1D1 = geompy.CreateGroup(Pipe_external, geompy.ShapeType['EDGE'])
		geompy.UnionList(Group_Line_1D1,Subshape1)
		geompy.addToStudyInFather(Pipe_external,Group_Line_1D1, 'Line_1D1')
		self.Line_1D1 = Group_Line_1D1
		
		Temp = geompy.GetInPlace(Pipe_external,self.Line_1D2,True)
		Subshape1 = geompy.SubShapeAll(Temp,geompy.ShapeType['EDGE'])
		Group_Line_1D2 = geompy.CreateGroup(Pipe_external, geompy.ShapeType['EDGE'])
		geompy.UnionList(Group_Line_1D2,Subshape1)
		geompy.addToStudyInFather(Pipe_external,Group_Line_1D2, 'Line_1D2')
		self.Line_1D2 = Group_Line_1D2
		
		self.Geom = Pipe_external
		
		Temp = geompy.GetInPlace(Pipe_external,Ins_ext_face,True)
		Subshape1 = geompy.SubShapeAll(Temp,geompy.ShapeType['FACE'])
		Group_Ins_ext_face = geompy.CreateGroup(Pipe_external, geompy.ShapeType['FACE'])
		geompy.UnionList(Group_Ins_ext_face,Subshape1)
		geompy.addToStudyInFather(Pipe_external,Group_Ins_ext_face, 'Ins_ext_face')
		self.Group.append(Group(group=Group_Ins_ext_face,name=self.Name+'_Ins_ext_face',type="FACE"))
		self.Group.append(Group(group=Group_Ins_ext_face,name='Ins_ext_face',type="FACE"))
		
		Temp = geompy.GetInPlace(Pipe_external,Inlet_face,True)
		Subshape1 = geompy.SubShapeAll(Temp,geompy.ShapeType['FACE'])
		Group_Inlet_face = geompy.CreateGroup(Pipe_external, geompy.ShapeType['FACE'])
		geompy.UnionList(Group_Inlet_face,Subshape1)
		geompy.addToStudyInFather(Pipe_external,Group_Inlet_face, 'Inlet_face')
		self.Group.append(Group(group=Group_Inlet_face,name=self.Name+'_Inlet_face',type="FACE"))
		self.Group.append(Group(group=Group_Inlet_face,name='Inlet_face',type="FACE"))
		
		Temp = geompy.GetInPlace(Pipe_external,Outlet_face,True)
		Subshape1 = geompy.SubShapeAll(Temp,geompy.ShapeType['FACE'])
		Group_Outlet_face = geompy.CreateGroup(Pipe_external, geompy.ShapeType['FACE'])
		geompy.UnionList(Group_Outlet_face,Subshape1)
		geompy.addToStudyInFather(Pipe_external,Group_Outlet_face, 'Outlet_face')
		self.Group.append(Group(group=Group_Outlet_face,name=self.Name+'_Outlet_face',type="FACE"))
		self.Group.append(Group(group=Group_Outlet_face,name='Outlet_face',type="FACE"))
		
		Local_boxes = uCF.Boxes(geompy=geompy)
		Box_cut_room = [geompy.MakePipe(Inlet_face,self.Sketch)]
		geompy.addToStudy(Box_cut_room[0],'Box_cut_room')
	
		for box in Box_cut_room : 
			Box1 = Local_boxes.box(name="Box_pipe")
			Box1.set_Geom(box)
			Box1.Generate_Partition_Plan()
			self.Parent_object.Cut_objects.append(Box1)
		
	def Generate_elbow(self) : 
		geompy=self.geompy
		
		if (self.Inlet_normal == [1,0,0] or self.Inlet_normal==[-1,0,0]):
            
			Vertex_f1_ext = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1]-(self.ins_r+self.Ext_air_size),self.Inlet_position[2]-(self.ins_r+self.Ext_air_size))
			
			Vertex_f2_ext = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1]-(self.ins_r+self.Ext_air_size),self.Inlet_position[2]+(self.ins_r+self.Ext_air_size))
			
			Vertex_f3_ext = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1]+(self.ins_r+self.Ext_air_size),self.Inlet_position[2]+(self.ins_r+self.Ext_air_size))
			
			Vertex_f4_ext = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1]+(self.ins_r+self.Ext_air_size),self.Inlet_position[2]-(self.ins_r+self.Ext_air_size))

			Vertex_1_ins = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1],self.Inlet_position[2]-self.ins_r)
			
			Vertex_2_ins = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1]-self.ins_r,self.Inlet_position[2])
			
			Vertex_3_ins = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1],self.Inlet_position[2]+self.ins_r)
			
			Vertex_4_ins = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1]+self.ins_r,self.Inlet_position[2])
		
		elif (self.Inlet_normal == [0,1,0] or self.Inlet_normal==[0,1,0]):
			
			Vertex_f1_ext = geompy.MakeVertex(self.Inlet_position[0]+(self.ins_r+self.Ext_air_size),self.Inlet_position[1],self.Inlet_position[2]-(self.ins_r+self.Ext_air_size))
			
			Vertex_f2_ext = geompy.MakeVertex(self.Inlet_position[0]+(self.ins_r+self.Ext_air_size),self.Inlet_position[1],self.Inlet_position[2]+(self.ins_r+self.Ext_air_size))
			
			Vertex_f3_ext = geompy.MakeVertex(self.Inlet_position[0]-(self.ins_r+self.Ext_air_size),self.Inlet_position[1],self.Inlet_position[2]+(self.ins_r+self.Ext_air_size))
			
			Vertex_f4_ext = geompy.MakeVertex(self.Inlet_position[0]-(self.ins_r+self.Ext_air_size),self.Inlet_position[1],self.Inlet_position[2]-(self.ins_r+self.Ext_air_size))
			
			Vertex_1_ins = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1],self.Inlet_position[2]-self.ins_r)
			
			Vertex_2_ins = geompy.MakeVertex(self.Inlet_position[0]+self.ins_r,self.Inlet_position[1],self.Inlet_position[2])
			
			Vertex_3_ins = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1],self.Inlet_position[2]+self.ins_r)
			
			Vertex_4_ins = geompy.MakeVertex(self.Inlet_position[0]-self.ins_r,self.Inlet_position[1],self.Inlet_position[2])
		
		elif (self.Inlet_normal == [0,0,1] or self.Inlet_normal==[0,0,-1]): 
			
			Vertex_f1_ext = geompy.MakeVertex(self.Inlet_position[0]-(self.ins_r+self.Ext_air_size),self.Inlet_position[1]-(self.ins_r+self.Ext_air_size),self.Inlet_position[2])
			
			Vertex_f2_ext = geompy.MakeVertex(self.Inlet_position[0]-(self.ins_r + self.Ext_air_size),self.Inlet_position[1]+(self.ins_r+self.Ext_air_size),self.Inlet_position[2])
			
			Vertex_f3_ext = geompy.MakeVertex(self.Inlet_position[0]+self.ins_r+self.Ext_air_size,self.Inlet_position[1]+(self.ins_r+self.Ext_air_size),self.Inlet_position[2])
			
			Vertex_f4_ext = geompy.MakeVertex(self.Inlet_position[0]+(self.ins_r+self.Ext_air_size),self.Inlet_position[1]-(self.ins_r+self.Ext_air_size),self.Inlet_position[2])
			
			Vertex_1_ins = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1]-self.ins_r,self.Inlet_position[2])
			
			Vertex_2_ins = geompy.MakeVertex(self.Inlet_position[0]-self.ins_r,self.Inlet_position[1],self.Inlet_position[2])
			
			Vertex_3_ins = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1]+self.ins_r,self.Inlet_position[2])
			
			Vertex_4_ins = geompy.MakeVertex(self.Inlet_position[0]+self.ins_r,self.Inlet_position[1],self.Inlet_position[2])
			
			
		Vertex_Inlet_1 = Vertex_f1_ext 
		Vertex_Inlet_2 = Vertex_f2_ext
		Vertex_Inlet_3 = Vertex_f3_ext
		Vertex_Inlet_4 = Vertex_f4_ext
			
		Vertex_1_ins = geompy.MakeRotation(Vertex_1_ins, self.Vector_rotate[0], self.angle_rotate[0]*math.pi/180.0)
		Vertex_2_ins = geompy.MakeRotation(Vertex_2_ins, self.Vector_rotate[0], self.angle_rotate[0]*math.pi/180.0)
		Vertex_3_ins = geompy.MakeRotation(Vertex_3_ins, self.Vector_rotate[0], self.angle_rotate[0]*math.pi/180.0)
		Vertex_4_ins = geompy.MakeRotation(Vertex_4_ins, self.Vector_rotate[0], self.angle_rotate[0]*math.pi/180.0)
		
		
		if (self.Outlet_normal == [1,0,0] or self.Outlet_normal==[-1,0,0]):
            
			Vertex_f1_ext_bis = geompy.MakeVertex(self.Outlet_position[0],self.Outlet_position[1]-(self.ins_r+self.Ext_air_size),self.Outlet_position[2]-(self.ins_r+self.Ext_air_size))
			
			Vertex_f2_ext_bis = geompy.MakeVertex(self.Outlet_position[0],self.Outlet_position[1]-(self.ins_r+self.Ext_air_size),self.Outlet_position[2]+(self.ins_r+self.Ext_air_size))
			
			Vertex_f3_ext_bis = geompy.MakeVertex(self.Outlet_position[0],self.Outlet_position[1]+(self.ins_r+self.Ext_air_size),self.Outlet_position[2]+(self.ins_r+self.Ext_air_size))
			
			Vertex_f4_ext_bis = geompy.MakeVertex(self.Outlet_position[0],self.Outlet_position[1]+(self.ins_r+self.Ext_air_size),self.Outlet_position[2]-(self.ins_r+self.Ext_air_size))

			Vertex_1_ins_bis = geompy.MakeVertex(self.Outlet_position[0],self.Outlet_position[1],self.Outlet_position[2]-self.ins_r)
			
			Vertex_2_ins_bis = geompy.MakeVertex(self.Outlet_position[0],self.Outlet_position[1]-self.ins_r,self.Outlet_position[2])
			
			Vertex_3_ins_bis = geompy.MakeVertex(self.Outlet_position[0],self.Outlet_position[1],self.Outlet_position[2]+self.ins_r)
			
			Vertex_4_ins_bis = geompy.MakeVertex(self.Outlet_position[0],self.Outlet_position[1]+self.ins_r,self.Outlet_position[2])

		
		elif (self.Outlet_normal == [0,1,0] or self.Outlet_normal==[0,-1,0]):
			
			Vertex_f1_ext_bis = geompy.MakeVertex(self.Outlet_position[0]+(self.ins_r+self.Ext_air_size),self.Outlet_position[1],self.Outlet_position[2]-(self.ins_r+self.Ext_air_size))
			
			Vertex_f2_ext_bis = geompy.MakeVertex(self.Outlet_position[0]+(self.ins_r+self.Ext_air_size),self.Outlet_position[1],self.Outlet_position[2]+(self.ins_r+self.Ext_air_size))
			
			Vertex_f3_ext_bis = geompy.MakeVertex(self.Outlet_position[0]-(self.ins_r+self.Ext_air_size),self.Outlet_position[1],self.Outlet_position[2]+(self.ins_r+self.Ext_air_size))
			
			Vertex_f4_ext_bis = geompy.MakeVertex(self.Outlet_position[0]-(self.ins_r+self.Ext_air_size),self.Outlet_position[1],self.Outlet_position[2]-(self.ins_r+self.Ext_air_size))
			
			Vertex_1_ins_bis = geompy.MakeVertex(self.Outlet_position[0],self.Outlet_position[1],self.Outlet_position[2]-self.ins_r)
			
			Vertex_2_ins_bis = geompy.MakeVertex(self.Outlet_position[0]+self.ins_r,self.Outlet_position[1],self.Outlet_position[2])
			
			Vertex_3_ins_bis = geompy.MakeVertex(self.Outlet_position[0],self.Outlet_position[1],self.Outlet_position[2]+self.ins_r)
			
			Vertex_4_ins_bis = geompy.MakeVertex(self.Outlet_position[0]-self.ins_r,self.Outlet_position[1],self.Outlet_position[2])
			
		
		elif (self.Outlet_normal == [0,0,1] or self.Outlet_normal==[0,0,-1]): 
			
			Vertex_f1_ext_bis = geompy.MakeVertex(self.Outlet_position[0]-(self.ins_r+self.Ext_air_size),self.Outlet_position[1]-(self.ins_r+self.Ext_air_size),self.Outlet_position[2])
			
			Vertex_f2_ext_bis = geompy.MakeVertex(self.Outlet_position[0]-(self.ins_r + self.Ext_air_size),self.Outlet_position[1]+(self.ins_r+self.Ext_air_size),self.Outlet_position[2])
			
			Vertex_f3_ext_bis = geompy.MakeVertex(self.Outlet_position[0]+self.ins_r+self.Ext_air_size,self.Outlet_position[1]+(self.ins_r+self.Ext_air_size),self.Outlet_position[2])
			
			Vertex_f4_ext_bis = geompy.MakeVertex(self.Outlet_position[0]+(self.ins_r+self.Ext_air_size),self.Outlet_position[1]-(self.ins_r+self.Ext_air_size),self.Outlet_position[2])
			
			Vertex_1_ins_bis = geompy.MakeVertex(self.Outlet_position[0],self.Outlet_position[1]-self.ins_r,self.Outlet_position[2])
			
			Vertex_2_ins_bis = geompy.MakeVertex(self.Outlet_position[0]-self.ins_r,self.Outlet_position[1],self.Outlet_position[2])
			
			Vertex_3_ins_bis = geompy.MakeVertex(self.Outlet_position[0],self.Outlet_position[1]+self.ins_r,self.Outlet_position[2])
			
			Vertex_4_ins_bis = geompy.MakeVertex(self.Outlet_position[0]+self.ins_r,self.Outlet_position[1],self.Outlet_position[2])
			
		Vertex_Outlet_1 = Vertex_f1_ext_bis
		Vertex_Outlet_2 = Vertex_f2_ext_bis
		Vertex_Outlet_3 = Vertex_f3_ext_bis
		Vertex_Outlet_4 = Vertex_f4_ext_bis
			
		Vertex_1_ins_bis = geompy.MakeRotation(Vertex_1_ins_bis, self.Vector_rotate[1], self.angle_rotate[1]*math.pi/180.0)
		Vertex_2_ins_bis = geompy.MakeRotation(Vertex_2_ins_bis, self.Vector_rotate[1], self.angle_rotate[1]*math.pi/180.0)
		Vertex_3_ins_bis = geompy.MakeRotation(Vertex_3_ins_bis, self.Vector_rotate[1], self.angle_rotate[1]*math.pi/180.0)
		Vertex_4_ins_bis = geompy.MakeRotation(Vertex_4_ins_bis, self.Vector_rotate[1], self.angle_rotate[1]*math.pi/180.0)
		
		geompy.addToStudy(Vertex_f1_ext,'Vertex_f1_ext')
		geompy.addToStudy(Vertex_f2_ext,'Vertex_f2_ext')
		geompy.addToStudy(Vertex_f3_ext,'Vertex_f3_ext')
		geompy.addToStudy(Vertex_f4_ext,'Vertex_f4_ext')
		geompy.addToStudy(Vertex_f1_ext_bis,'Vertex_f1_ext_bis')
		geompy.addToStudy(Vertex_f2_ext_bis,'Vertex_f2_ext_bis')
		geompy.addToStudy(Vertex_f3_ext_bis,'Vertex_f3_ext_bis')
		geompy.addToStudy(Vertex_f4_ext_bis,'Vertex_f4_ext_bis')
		geompy.addToStudy(Vertex_1_ins,'Vertex_1_ins')
		geompy.addToStudy(Vertex_2_ins,'Vertex_2_ins')
		geompy.addToStudy(Vertex_3_ins,'Vertex_3_ins')
		geompy.addToStudy(Vertex_4_ins,'Vertex_4_ins')
		geompy.addToStudy(Vertex_1_ins_bis,'Vertex_1_ins_bis')
		geompy.addToStudy(Vertex_2_ins_bis,'Vertex_2_ins_bis')
		geompy.addToStudy(Vertex_3_ins_bis,'Vertex_3_ins_bis')
		geompy.addToStudy(Vertex_4_ins_bis,'Vertex_4_ins_bis')
		geompy.addToStudy(Vertex_Inlet_1,'Vertex_Inlet_1')
		geompy.addToStudy(Vertex_Inlet_2,'Vertex_Inlet_2')
		geompy.addToStudy(Vertex_Inlet_3,'Vertex_Inlet_3')
		geompy.addToStudy(Vertex_Inlet_4,'Vertex_Inlet_4')
		
		###Arc and lines creations
		Arc_1_ins = geompy.MakeArcCenter(self.Vertex_Center_In,Vertex_1_ins,Vertex_2_ins)
		Arc_2_ins = geompy.MakeArcCenter(self.Vertex_Center_In,Vertex_2_ins,Vertex_3_ins)
		Arc_3_ins = geompy.MakeArcCenter(self.Vertex_Center_In,Vertex_3_ins,Vertex_4_ins)
		Arc_4_ins = geompy.MakeArcCenter(self.Vertex_Center_In,Vertex_4_ins,Vertex_1_ins)
		
		Arc_1_ins_bis = geompy.MakeArcCenter(self.Vertex_Center_Out,Vertex_1_ins_bis,Vertex_2_ins_bis)
		Arc_2_ins_bis = geompy.MakeArcCenter(self.Vertex_Center_Out,Vertex_2_ins_bis,Vertex_3_ins_bis)
		Arc_3_ins_bis = geompy.MakeArcCenter(self.Vertex_Center_Out,Vertex_3_ins_bis,Vertex_4_ins_bis)
		Arc_4_ins_bis = geompy.MakeArcCenter(self.Vertex_Center_Out,Vertex_4_ins_bis,Vertex_1_ins_bis)
		
		Line_f1_ext = geompy.MakeLineTwoPnt(Vertex_f1_ext, Vertex_f2_ext)
		Line_f2_ext = geompy.MakeLineTwoPnt(Vertex_f2_ext, Vertex_f3_ext)
		Line_f3_ext = geompy.MakeLineTwoPnt(Vertex_f3_ext, Vertex_f4_ext)
		Line_f4_ext = geompy.MakeLineTwoPnt(Vertex_f4_ext, Vertex_f1_ext)
		
		Line_f1_ext_bis = geompy.MakeLineTwoPnt(Vertex_f1_ext_bis, Vertex_f2_ext_bis)
		Line_f2_ext_bis = geompy.MakeLineTwoPnt(Vertex_f2_ext_bis, Vertex_f3_ext_bis)
		Line_f3_ext_bis = geompy.MakeLineTwoPnt(Vertex_f3_ext_bis, Vertex_f4_ext_bis)
		Line_f4_ext_bis = geompy.MakeLineTwoPnt(Vertex_f4_ext_bis, Vertex_f1_ext_bis)
		
		Line_diag_ext1 = geompy.MakeLineTwoPnt(Vertex_f1_ext, Vertex_1_ins)
		Line_diag_ext2 = geompy.MakeLineTwoPnt(Vertex_f2_ext, Vertex_2_ins)
		Line_diag_ext3 = geompy.MakeLineTwoPnt(Vertex_f3_ext, Vertex_3_ins)
		Line_diag_ext4 = geompy.MakeLineTwoPnt(Vertex_f4_ext, Vertex_4_ins)
		
		Line_diag_ext1_bis = geompy.MakeLineTwoPnt(Vertex_f1_ext_bis, Vertex_1_ins_bis)
		Line_diag_ext2_bis = geompy.MakeLineTwoPnt(Vertex_f2_ext_bis, Vertex_2_ins_bis)
		Line_diag_ext3_bis = geompy.MakeLineTwoPnt(Vertex_f3_ext_bis, Vertex_3_ins_bis)
		Line_diag_ext4_bis = geompy.MakeLineTwoPnt(Vertex_f4_ext_bis, Vertex_4_ins_bis)
		
		Line_Inlet_1 = geompy.MakeLineTwoPnt(Vertex_Inlet_1,Vertex_Inlet_2)
		Line_Inlet_2 = geompy.MakeLineTwoPnt(Vertex_Inlet_2,Vertex_Inlet_3)
		Line_Inlet_3 = geompy.MakeLineTwoPnt(Vertex_Inlet_3,Vertex_Inlet_4)
		Line_Inlet_4 = geompy.MakeLineTwoPnt(Vertex_Inlet_4,Vertex_Inlet_1)
		
		Line_Outlet_1 = geompy.MakeLineTwoPnt(Vertex_Outlet_1,Vertex_Outlet_2)
		Line_Outlet_2 = geompy.MakeLineTwoPnt(Vertex_Outlet_2,Vertex_Outlet_3)
		Line_Outlet_3 = geompy.MakeLineTwoPnt(Vertex_Outlet_3,Vertex_Outlet_4)
		Line_Outlet_4 = geompy.MakeLineTwoPnt(Vertex_Outlet_4,Vertex_Outlet_1)
		
		Line_1D1_ext = geompy.MakeFuseList([Line_diag_ext1,Line_diag_ext2,Line_diag_ext3,Line_diag_ext4,Line_diag_ext1_bis,Line_diag_ext2_bis,Line_diag_ext3_bis,Line_diag_ext4_bis], True, False) 
		geompy.addToStudy(Line_1D1_ext,'Line_1D1_ext')
		
		Line_1D2_ext = geompy.MakeFuseList([Arc_1_ins,Arc_2_ins,Arc_3_ins,Arc_4_ins,Arc_1_ins_bis,Arc_2_ins_bis,Arc_3_ins_bis,Arc_4_ins_bis,Line_f1_ext,Line_f2_ext,Line_f3_ext,Line_f4_ext,Line_f1_ext_bis,Line_f2_ext_bis,Line_f3_ext_bis,Line_f4_ext_bis], True, False) 
		geompy.addToStudy(Line_1D2_ext,'Line_1D2_ext')
		
		self.Line_1D1 = Line_1D1_ext
		self.Line_1D2 = Line_1D2_ext
		
		geompy.addToStudy(Arc_1_ins,"Arc_1_ins")
		geompy.addToStudy(Arc_2_ins,"Arc_2_ins")
		geompy.addToStudy(Arc_3_ins,"Arc_3_ins")
		geompy.addToStudy(Arc_4_ins,"Arc_4_ins")
		geompy.addToStudy(Arc_1_ins_bis,"Arc_1_ins_bis")
		geompy.addToStudy(Arc_2_ins_bis,"Arc_2_ins_bis")
		geompy.addToStudy(Arc_3_ins_bis,"Arc_3_ins_bis")
		geompy.addToStudy(Arc_4_ins_bis,"Arc_4_ins_bis")
		geompy.addToStudy(Line_f1_ext,"Line_f1_ext")
		geompy.addToStudy(Line_f2_ext,"Line_f2_ext")
		geompy.addToStudy(Line_f3_ext,"Line_f3_ext")
		geompy.addToStudy(Line_f4_ext,"Line_f4_ext")
		geompy.addToStudy(Line_f1_ext_bis,"Line_f1_ext_bis")
		geompy.addToStudy(Line_f2_ext_bis,"Line_f2_ext_bis")
		geompy.addToStudy(Line_f3_ext_bis,"Line_f3_ext_bis")
		geompy.addToStudy(Line_f4_ext_bis,"Line_f4_ext_bis")
		geompy.addToStudy(Line_diag_ext1,"Line_diag_ext1")
		geompy.addToStudy(Line_diag_ext2,"Line_diag_ext2")
		geompy.addToStudy(Line_diag_ext3,"Line_diag_ext3")
		geompy.addToStudy(Line_diag_ext4,"Line_diag_ext4")
		geompy.addToStudy(Line_diag_ext1_bis,"Line_diag_ext1_bis")
		geompy.addToStudy(Line_diag_ext2_bis,"Line_diag_ext2_bis")
		geompy.addToStudy(Line_diag_ext3_bis,"Line_diag_ext3_bis")
		geompy.addToStudy(Line_diag_ext4_bis,"Line_diag_ext4_bis")
		geompy.addToStudy(Line_Inlet_1,'Line_Inlet_1')
		geompy.addToStudy(Line_Inlet_2,'Line_Inlet_2')
		geompy.addToStudy(Line_Inlet_3,'Line_Inlet_3')
		geompy.addToStudy(Line_Inlet_4,'Line_Inlet_4')
		geompy.addToStudy(Line_Outlet_1,'Line_Outlet_1')
		geompy.addToStudy(Line_Outlet_2,'Line_Outlet_2')
		geompy.addToStudy(Line_Outlet_3,'Line_Outlet_3')
		geompy.addToStudy(Line_Outlet_4,'Line_Outlet_4')
		
		
		#Face creation 
		
		Face_ext1 = geompy.MakeFaceWires([Line_diag_ext1,Arc_1_ins,Line_diag_ext2,Line_f1_ext],1)
		Face_ext2 = geompy.MakeFaceWires([Line_diag_ext2,Arc_2_ins,Line_diag_ext3,Line_f2_ext],1)
		Face_ext3 = geompy.MakeFaceWires([Line_diag_ext3,Arc_3_ins,Line_diag_ext4,Line_f3_ext],1)
		Face_ext4 = geompy.MakeFaceWires([Line_diag_ext4,Arc_4_ins,Line_diag_ext1,Line_f4_ext],1)
		
		geompy.addToStudy(Face_ext1,"Face_ext1")
		geompy.addToStudy(Face_ext2,"Face_ext2")
		geompy.addToStudy(Face_ext3,"Face_ext3")
		geompy.addToStudy(Face_ext4,"Face_ext4")
		
		
		Inlet_face = geompy.MakeFaceWires([Line_Inlet_1,Line_Inlet_2,Line_Inlet_3,Line_Inlet_4],1)
		geompy.addToStudy(Inlet_face,'Inlet_face')
		
		Outlet_face = geompy.MakeFaceWires([Line_Outlet_1,Line_Outlet_2,Line_Outlet_3,Line_Outlet_4],1)
		geompy.addToStudy(Outlet_face,'Outlet_face')
		
		#Circle and pipe creation for groups
		
		Circle_ins = geompy.MakeFuseList([Arc_1_ins,Arc_2_ins,Arc_3_ins,Arc_4_ins])
		Ins_ext_face = geompy.MakePipe(Circle_ins, self.Sketch)
		
		#Pipe creation
		Fuse_ext_air = geompy.MakeFuseList([Face_ext1, Face_ext2, Face_ext3, Face_ext4], True, False)
		geompy.addToStudy(Fuse_ext_air,'Fuse_ext_air')
		Pipe_external = geompy.MakePipe(Fuse_ext_air, self.Sketch)
		geompy.addToStudy(Pipe_external,"Pipe_external")
		
		self.Geom = Pipe_external
		
		Extract_pipe = geompy.MakePipe(Inlet_face,self.Sketch)
		geompy.addToStudy(Extract_pipe,"Extact_pipe")
		self.Extract_pipe = Extract_pipe
		
		#Group creation 
		Temp = geompy.GetInPlace(Pipe_external,self.Line_1D1,True)
		Subshape1 = geompy.SubShapeAll(Temp,geompy.ShapeType['EDGE'])
		Group_Line_1D1 = geompy.CreateGroup(Pipe_external, geompy.ShapeType['EDGE'])
		geompy.UnionList(Group_Line_1D1,Subshape1)
		geompy.addToStudyInFather(Pipe_external,Group_Line_1D1, 'Line_1D1')
		self.Line_1D1 = Group_Line_1D1
		
		Temp = geompy.GetInPlace(Pipe_external,self.Line_1D2,True)
		Subshape1 = geompy.SubShapeAll(Temp,geompy.ShapeType['EDGE'])
		Group_Line_1D2 = geompy.CreateGroup(Pipe_external, geompy.ShapeType['EDGE'])
		geompy.UnionList(Group_Line_1D2,Subshape1)
		geompy.addToStudyInFather(Pipe_external,Group_Line_1D2, 'Line_1D2')
		self.Line_1D2 = Group_Line_1D2
		
		self.Geom = Pipe_external
		
		Temp = geompy.GetInPlace(Pipe_external,Ins_ext_face,True)
		Subshape1 = geompy.SubShapeAll(Temp,geompy.ShapeType['FACE'])
		Group_Ins_ext_face = geompy.CreateGroup(Pipe_external, geompy.ShapeType['FACE'])
		geompy.UnionList(Group_Ins_ext_face,Subshape1)
		geompy.addToStudyInFather(Pipe_external,Group_Ins_ext_face, 'Ins_ext_face')
		self.Group.append(Group(group=Group_Ins_ext_face,name=self.Name+'_Ins_ext_face',type="FACE"))
		self.Group.append(Group(group=Group_Ins_ext_face,name='Ins_ext_face',type="FACE"))
		
		Temp = geompy.GetInPlace(Pipe_external,Inlet_face,True)
		Subshape1 = geompy.SubShapeAll(Temp,geompy.ShapeType['FACE'])
		Group_Inlet_face = geompy.CreateGroup(Pipe_external, geompy.ShapeType['FACE'])
		geompy.UnionList(Group_Inlet_face,Subshape1)
		geompy.addToStudyInFather(Pipe_external,Group_Inlet_face, 'Inlet_face')
		self.Group.append(Group(group=Group_Inlet_face,name=self.Name+'_Inlet_face',type="FACE"))
		self.Group.append(Group(group=Group_Inlet_face,name='Inlet_face',type="FACE"))
		
		Temp = geompy.GetInPlace(Pipe_external,Outlet_face,True)
		Subshape1 = geompy.SubShapeAll(Temp,geompy.ShapeType['FACE'])
		Group_Outlet_face = geompy.CreateGroup(Pipe_external, geompy.ShapeType['FACE'])
		geompy.UnionList(Group_Outlet_face,Subshape1)
		geompy.addToStudyInFather(Pipe_external,Group_Outlet_face, 'Outlet_face')
		self.Group.append(Group(group=Group_Outlet_face,name=self.Name+'_Outlet_face',type="FACE"))
		self.Group.append(Group(group=Group_Outlet_face,name='Outlet_face',type="FACE"))
		
	def set_mesh_parameter(self,
							n_cells_thick,
								n_cells_larg,
							cells_size_long):
		
		self.n_cells_thick = n_cells_thick
		self.n_cells_larg = n_cells_larg
		self.cells_size_long =cells_size_long
		
	def Generate_Mesh(self) :
		Generate_Mesh(self)
		
	def set_mesh_group_from_geom(self):        
		set_mesh_group_from_geom(self)
		
	def export_Mesh(self,dumpPath=None):
		if dumpPath != None :
			self.dumpPath = dumpPath
		filename=os.path.join(self.dumpPath,
								self.Name+'.med')
		try:
			os.makedirs(self.dumpPath)
		except:
			pass
		try :
			self.mesh.ExportMED(filename,
								auto_groups=0,
								version=41,
								overwrite=1,
								meshPart=None,
								autoDimension=1)
			print('mesh created : %s'%(filename))
			return filename
		except:
			print('ExportMED() failed. Invalid file name?')
			return None
		
class Insulation() : 
	def __init__(self,name,geompy,smesh) :
		self.Name = name
		self.Parent_object = None
		self.smesh= smesh
		self.geompy = geompy
		self.Geom = None
		self.mesh = None
		self.Group = []
		self.Line_1D1 = None
		self.Line_1D2 = None
		self.Line_1D3 = None
		self.diameter = None
		self.L = None
		self.W = None
		self.Outlet_normal = None
		self.Inlet_position = None
		self.Outlet_position = None
		self.Length = None
		self.Vertex_Center_In= None
		self.Vertex_Center_Out = None
		self.Vector_rotate = None
		self.angle_rotate = None
		self.pipe_ext_r = None
		self.ins_r = None
		self.Sketch = None
		self.n_cells_thick = 2
		self.n_cells_larg = 5
		self.cells_size_long = 0.2
		self.dumpPath=None
		
	def Generate_straigth_pipe(self) :
		geompy=self.geompy
		if (self.Outlet_normal == [1,0,0] or self.Outlet_normal==[-1,0,0]):
			Vertex_1_pip_ext = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1],self.Inlet_position[2]-self.pipe_ext_r)
				
			Vertex_2_pip_ext = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1]-self.pipe_ext_r,self.Inlet_position[2])
			
			Vertex_3_pip_ext = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1],self.Inlet_position[2]+self.pipe_ext_r)
			
			Vertex_4_pip_ext = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1]+self.pipe_ext_r,self.Inlet_position[2])
			
			Vertex_1_ins = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1],self.Inlet_position[2]-self.ins_r)
			
			Vertex_2_ins = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1]-self.ins_r,self.Inlet_position[2])
			
			Vertex_3_ins = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1],self.Inlet_position[2]+self.ins_r)
			
			Vertex_4_ins = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1]+self.ins_r,self.Inlet_position[2])
			
			Vertex_Inlet_1 = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1]-5.0,self.Inlet_position[2]-5.0)

			Vertex_Inlet_2 = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1]-5.0,self.Inlet_position[2]+5.0)
			
			Vertex_Inlet_3 = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1]+5.0,self.Inlet_position[2]+5.0)
			
			Vertex_Inlet_4 = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1]+5.0,self.Inlet_position[2]-5.0) 
		
		elif (self.Outlet_normal == [0,1,0] or self.Outlet_normal==[0,1,0]):
			Vertex_1_pip_ext = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1],self.Inlet_position[2]-self.pipe_ext_r)
			
			Vertex_2_pip_ext = geompy.MakeVertex(self.Inlet_position[0]+self.pipe_ext_r,self.Inlet_position[1],self.Inlet_position[2])
			
			Vertex_3_pip_ext = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1],self.Inlet_position[2]+self.pipe_ext_r)
			
			Vertex_4_pip_ext = geompy.MakeVertex(self.Inlet_position[0]-self.pipe_ext_r,self.Inlet_position[1],self.Inlet_position[2])
			
			Vertex_1_ins = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1],self.Inlet_position[2]-self.ins_r)
			
			Vertex_2_ins = geompy.MakeVertex(self.Inlet_position[0]+self.ins_r,self.Inlet_position[1],self.Inlet_position[2])
			
			Vertex_3_ins = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1],self.Inlet_position[2]+self.ins_r)
			
			Vertex_4_ins = geompy.MakeVertex(self.Inlet_position[0]-self.ins_r,self.Inlet_position[1],self.Inlet_position[2])
			
			Vertex_Inlet_1 = geompy.MakeVertex(self.Inlet_position[0]+5.0,self.Inlet_position[1],self.Inlet_position[2]-5.0)
			
			Vertex_Inlet_2 = geompy.MakeVertex(self.Inlet_position[0]+5.0,self.Inlet_position[1],self.Inlet_position[2]+5.0)
			
			Vertex_Inlet_3 = geompy.MakeVertex(self.Inlet_position[0]-5.0,self.Inlet_position[1],self.Inlet_position[2]+5.0)
			
			Vertex_Inlet_4 = geompy.MakeVertex(self.Inlet_position[0]-5.0,self.Inlet_position[1],self.Inlet_position[2]-5.0)
		
		elif (self.Outlet_normal == [0,0,1] or self.Outlet_normal==[0,0,-1]): 
			
			Vertex_1_pip_ext = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1]-self.pipe_ext_r,self.Inlet_position[2])
			
			Vertex_2_pip_ext = geompy.MakeVertex(self.Inlet_position[0]-self.pipe_ext_r,self.Inlet_position[1],self.Inlet_position[2])
			
			Vertex_3_pip_ext = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1]+self.pipe_ext_r,self.Inlet_position[2])
			
			Vertex_4_pip_ext = geompy.MakeVertex(self.Inlet_position[0]+self.pipe_ext_r,self.Inlet_position[1],self.Inlet_position[2])
			
			Vertex_1_ins = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1]-self.ins_r,self.Inlet_position[2])
			
			Vertex_2_ins = geompy.MakeVertex(self.Inlet_position[0]-self.ins_r,self.Inlet_position[1],self.Inlet_position[2])
			
			Vertex_3_ins = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1]+self.ins_r,self.Inlet_position[2])
			
			Vertex_4_ins = geompy.MakeVertex(self.Inlet_position[0]+self.ins_r,self.Inlet_position[1],self.Inlet_position[2])
			
			Vertex_Inlet_1 = geompy.MakeVertex(self.Inlet_position[0]-5.0,self.Inlet_position[1]-5.0,self.Inlet_position[2])
			
			Vertex_Inlet_2 = geompy.MakeVertex(self.Inlet_position[0]-5.0,self.Inlet_position[1]+5.0,self.Inlet_position[2])
			
			Vertex_Inlet_3 = geompy.MakeVertex(self.Inlet_position[0]+5.0,self.Inlet_position[1]+5.0,self.Inlet_position[2])
			
			Vertex_Inlet_4 = geompy.MakeVertex(self.Inlet_position[0]+5.0,self.Inlet_position[1]-5.0,self.Inlet_position[2])
			
			
		Vertex_1_pip_ext = geompy.MakeRotation(Vertex_1_pip_ext, self.Vector_rotate, self.angle_rotate*math.pi/180.0)
		Vertex_2_pip_ext = geompy.MakeRotation(Vertex_2_pip_ext, self.Vector_rotate, self.angle_rotate*math.pi/180.0)
		Vertex_3_pip_ext = geompy.MakeRotation(Vertex_3_pip_ext, self.Vector_rotate, self.angle_rotate*math.pi/180.0)
		Vertex_4_pip_ext = geompy.MakeRotation(Vertex_4_pip_ext, self.Vector_rotate, self.angle_rotate*math.pi/180.0)
		
		Vertex_1_ins = geompy.MakeRotation(Vertex_1_ins, self.Vector_rotate, self.angle_rotate*math.pi/180.0)
		Vertex_2_ins = geompy.MakeRotation(Vertex_2_ins, self.Vector_rotate, self.angle_rotate*math.pi/180.0)
		Vertex_3_ins = geompy.MakeRotation(Vertex_3_ins, self.Vector_rotate, self.angle_rotate*math.pi/180.0)
		Vertex_4_ins = geompy.MakeRotation(Vertex_4_ins, self.Vector_rotate, self.angle_rotate*math.pi/180.0)
		
		Vertex_1_pip_ext_bis = geompy.MakeTranslationTwoPoints(Vertex_1_pip_ext,self.Vertex_Center_In,self.Vertex_Center_Out)
		Vertex_2_pip_ext_bis = geompy.MakeTranslationTwoPoints(Vertex_2_pip_ext,self.Vertex_Center_In,self.Vertex_Center_Out)
		Vertex_3_pip_ext_bis = geompy.MakeTranslationTwoPoints(Vertex_3_pip_ext,self.Vertex_Center_In,self.Vertex_Center_Out)
		Vertex_4_pip_ext_bis = geompy.MakeTranslationTwoPoints(Vertex_4_pip_ext,self.Vertex_Center_In,self.Vertex_Center_Out)
		
		Vertex_1_ins_bis = geompy.MakeTranslationTwoPoints(Vertex_1_ins,self.Vertex_Center_In,self.Vertex_Center_Out)
		Vertex_2_ins_bis = geompy.MakeTranslationTwoPoints(Vertex_2_ins,self.Vertex_Center_In,self.Vertex_Center_Out)
		Vertex_3_ins_bis = geompy.MakeTranslationTwoPoints(Vertex_3_ins,self.Vertex_Center_In,self.Vertex_Center_Out)
		Vertex_4_ins_bis = geompy.MakeTranslationTwoPoints(Vertex_4_ins,self.Vertex_Center_In,self.Vertex_Center_Out)
		
		geompy.addToStudy(Vertex_1_pip_ext,'Vertex_1_pip_ext')
		geompy.addToStudy(Vertex_2_pip_ext,'Vertex_2_pip_ext')
		geompy.addToStudy(Vertex_3_pip_ext,'Vertex_3_pip_ext')
		geompy.addToStudy(Vertex_4_pip_ext,'Vertex_4_pip_ext')
		geompy.addToStudy(Vertex_1_pip_ext_bis,'Vertex_1_pip_ext_bis')
		geompy.addToStudy(Vertex_2_pip_ext_bis,'Vertex_2_pip_ext_bis')
		geompy.addToStudy(Vertex_3_pip_ext_bis,'Vertex_3_pip_ext_bis')
		geompy.addToStudy(Vertex_4_pip_ext_bis,'Vertex_4_pip_ext_bis')
		geompy.addToStudy(Vertex_1_ins,'Vertex_1_ins')
		geompy.addToStudy(Vertex_2_ins,'Vertex_2_ins')
		geompy.addToStudy(Vertex_3_ins,'Vertex_3_ins')
		geompy.addToStudy(Vertex_4_ins,'Vertex_4_ins')
		geompy.addToStudy(Vertex_1_ins_bis,'Vertex_1_ins_bis')
		geompy.addToStudy(Vertex_2_ins_bis,'Vertex_2_ins_bis')
		geompy.addToStudy(Vertex_3_ins_bis,'Vertex_3_ins_bis')
		geompy.addToStudy(Vertex_4_ins_bis,'Vertex_4_ins_bis')
		geompy.addToStudy(Vertex_Inlet_1,'Vertex_Inlet_1')
		geompy.addToStudy(Vertex_Inlet_2,'Vertex_Inlet_2')
		geompy.addToStudy(Vertex_Inlet_3,'Vertex_Inlet_3')
		geompy.addToStudy(Vertex_Inlet_4,'Vertex_Inlet_4')
		
		###Arc and lines creations
		
		Arc_1_pip_ext = geompy.MakeArcCenter(self.Vertex_Center_In,Vertex_1_pip_ext,Vertex_2_pip_ext)
		Arc_2_pip_ext = geompy.MakeArcCenter(self.Vertex_Center_In,Vertex_2_pip_ext,Vertex_3_pip_ext)
		Arc_3_pip_ext = geompy.MakeArcCenter(self.Vertex_Center_In,Vertex_3_pip_ext,Vertex_4_pip_ext)
		Arc_4_pip_ext = geompy.MakeArcCenter(self.Vertex_Center_In,Vertex_4_pip_ext,Vertex_1_pip_ext)
		
		Arc_1_pip_ext_bis = geompy.MakeArcCenter(self.Vertex_Center_Out,Vertex_1_pip_ext_bis,Vertex_2_pip_ext_bis)
		Arc_2_pip_ext_bis = geompy.MakeArcCenter(self.Vertex_Center_Out,Vertex_2_pip_ext_bis,Vertex_3_pip_ext_bis)
		Arc_3_pip_ext_bis = geompy.MakeArcCenter(self.Vertex_Center_Out,Vertex_3_pip_ext_bis,Vertex_4_pip_ext_bis)
		Arc_4_pip_ext_bis = geompy.MakeArcCenter(self.Vertex_Center_Out,Vertex_4_pip_ext_bis,Vertex_1_pip_ext_bis)
		
		Arc_1_ins = geompy.MakeArcCenter(self.Vertex_Center_In,Vertex_1_ins,Vertex_2_ins)
		Arc_2_ins = geompy.MakeArcCenter(self.Vertex_Center_In,Vertex_2_ins,Vertex_3_ins)
		Arc_3_ins = geompy.MakeArcCenter(self.Vertex_Center_In,Vertex_3_ins,Vertex_4_ins)
		Arc_4_ins = geompy.MakeArcCenter(self.Vertex_Center_In,Vertex_4_ins,Vertex_1_ins)
		
		Arc_1_ins_bis = geompy.MakeArcCenter(self.Vertex_Center_Out,Vertex_1_ins_bis,Vertex_2_ins_bis)
		Arc_2_ins_bis = geompy.MakeArcCenter(self.Vertex_Center_Out,Vertex_2_ins_bis,Vertex_3_ins_bis)
		Arc_3_ins_bis = geompy.MakeArcCenter(self.Vertex_Center_Out,Vertex_3_ins_bis,Vertex_4_ins_bis)
		Arc_4_ins_bis = geompy.MakeArcCenter(self.Vertex_Center_Out,Vertex_4_ins_bis,Vertex_1_ins_bis)
		
		Line_1_ins = geompy.MakeLineTwoPnt(Vertex_1_pip_ext, Vertex_1_ins)
		Line_2_ins = geompy.MakeLineTwoPnt(Vertex_2_pip_ext, Vertex_2_ins)
		Line_3_ins = geompy.MakeLineTwoPnt(Vertex_3_pip_ext, Vertex_3_ins)
		Line_4_ins = geompy.MakeLineTwoPnt(Vertex_4_pip_ext, Vertex_4_ins)
		
		Line_1_ins_bis = geompy.MakeLineTwoPnt(Vertex_1_pip_ext_bis, Vertex_1_ins_bis)
		Line_2_ins_bis = geompy.MakeLineTwoPnt(Vertex_2_pip_ext_bis, Vertex_2_ins_bis)
		Line_3_ins_bis = geompy.MakeLineTwoPnt(Vertex_3_pip_ext_bis, Vertex_3_ins_bis)
		Line_4_ins_bis = geompy.MakeLineTwoPnt(Vertex_4_pip_ext_bis, Vertex_4_ins_bis)
		
		Line_Inlet_1 = geompy.MakeLineTwoPnt(Vertex_Inlet_1,Vertex_Inlet_2)
		Line_Inlet_2 = geompy.MakeLineTwoPnt(Vertex_Inlet_2,Vertex_Inlet_3)
		Line_Inlet_3 = geompy.MakeLineTwoPnt(Vertex_Inlet_3,Vertex_Inlet_4)
		Line_Inlet_4 = geompy.MakeLineTwoPnt(Vertex_Inlet_4,Vertex_Inlet_1)
		
		Line_1D1_ins  =geompy.MakeFuseList([Line_1_ins,Line_2_ins,Line_3_ins,Line_4_ins,Line_1_ins_bis,Line_2_ins_bis,Line_3_ins_bis,Line_4_ins_bis], True, False) 
		geompy.addToStudy(Line_1D1_ins,'Line_1D1_ins')
		Line_1D2_ins=geompy.MakeFuseList([Arc_1_ins,Arc_2_ins,Arc_3_ins,Arc_4_ins,Arc_1_ins_bis,Arc_2_ins_bis,Arc_3_ins_bis,Arc_4_ins_bis,Arc_1_pip_ext,Arc_2_pip_ext,Arc_3_pip_ext,Arc_4_pip_ext,Arc_1_pip_ext_bis,Arc_2_pip_ext_bis,Arc_3_pip_ext_bis,Arc_4_pip_ext_bis], True, False) 
		geompy.addToStudy(Line_1D2_ins,'Line_1D2_ins')
		
		self.Line_1D1 = Line_1D1_ins
		self.Line_1D2 = Line_1D2_ins
		
		geompy.addToStudy(Arc_1_ins,"Arc_1_ins")
		geompy.addToStudy(Arc_2_ins,"Arc_2_ins")
		geompy.addToStudy(Arc_3_ins,"Arc_3_ins")
		geompy.addToStudy(Arc_4_ins,"Arc_4_ins")
		geompy.addToStudy(Arc_1_ins_bis,"Arc_1_ins_bis")
		geompy.addToStudy(Arc_2_ins_bis,"Arc_2_ins_bis")
		geompy.addToStudy(Arc_3_ins_bis,"Arc_3_ins_bis")
		geompy.addToStudy(Arc_4_ins_bis,"Arc_4_ins_bis")
		geompy.addToStudy(Arc_1_pip_ext,"Arc_1_pip_ext")
		geompy.addToStudy(Arc_2_pip_ext,"Arc_2_pip_ext")
		geompy.addToStudy(Arc_3_pip_ext,"Arc_3_pip_ext")
		geompy.addToStudy(Arc_4_pip_ext,"Arc_4_pip_ext")
		geompy.addToStudy(Arc_1_pip_ext_bis,"Arc_1_pip_ext_bis")
		geompy.addToStudy(Arc_2_pip_ext_bis,"Arc_2_pip_ext_bis")
		geompy.addToStudy(Arc_3_pip_ext_bis,"Arc_3_pip_ext_bis")
		geompy.addToStudy(Arc_4_pip_ext_bis,"Arc_4_pip_ext_bis")
		geompy.addToStudy(Line_1_ins,"Line_1_ins")
		geompy.addToStudy(Line_2_ins,"Line_2_ins")
		geompy.addToStudy(Line_3_ins,"Line_3_ins")
		geompy.addToStudy(Line_4_ins,"Line_4_ins")
		geompy.addToStudy(Line_1_ins_bis,"Line_1_ins_bis")
		geompy.addToStudy(Line_2_ins_bis,"Line_2_ins_bis")
		geompy.addToStudy(Line_3_ins_bis,"Line_3_ins_bis")
		geompy.addToStudy(Line_4_ins_bis,"Line_4_ins_bis")
		geompy.addToStudy(Vertex_Inlet_1,'Vertex_Inlet_1')
		geompy.addToStudy(Vertex_Inlet_2,'Vertex_Inlet_2')
		geompy.addToStudy(Vertex_Inlet_3,'Vertex_Inlet_3')
		geompy.addToStudy(Vertex_Inlet_4,'Vertex_Inlet_4')
		
		#Face creation 
		
		Face_ins1 = geompy.MakeFaceWires([Line_1_ins,Arc_1_pip_ext,Line_2_ins,Arc_1_ins],1)
		Face_ins2 = geompy.MakeFaceWires([Line_2_ins,Arc_2_pip_ext,Line_3_ins,Arc_2_ins],1)
		Face_ins3 = geompy.MakeFaceWires([Line_3_ins,Arc_3_pip_ext,Line_4_ins,Arc_3_ins],1)
		Face_ins4 = geompy.MakeFaceWires([Line_4_ins,Arc_4_pip_ext,Line_1_ins,Arc_4_ins],1)
		
		geompy.addToStudy(Face_ins1,"Face_ins1")
		geompy.addToStudy(Face_ins2,"Face_ins2")
		geompy.addToStudy(Face_ins3,"Face_ins3")
		geompy.addToStudy(Face_ins4,"Face_ins4")
		
		Inlet_face = geompy.MakeFaceWires([Line_Inlet_1,Line_Inlet_2,Line_Inlet_3,Line_Inlet_4],1)
		geompy.addToStudy(Inlet_face,'Inlet_face')
		
		Outlet_face = geompy.MakeTranslationTwoPoints(Inlet_face,self.Vertex_Center_In,self.Vertex_Center_Out)
		geompy.addToStudy(Outlet_face,'Outlet_face')
		
		#Circle and pipe creation for groups
		
		Circle_pipe_ext = geompy.MakeFuseList([Arc_1_pip_ext,Arc_2_pip_ext,Arc_3_pip_ext,Arc_4_pip_ext])
		Steel_ext_face = geompy.MakePipe(Circle_pipe_ext, self.Sketch)
		
		Circle_ins = geompy.MakeFuseList([Arc_1_ins,Arc_2_ins,Arc_3_ins,Arc_4_ins])
		Ins_ext_face = geompy.MakePipe(Circle_ins, self.Sketch)
		
		#Pipe creation
		Fuse_ins = geompy.MakeFuseList([Face_ins1, Face_ins2, Face_ins3, Face_ins4], True, False)
		geompy.addToStudy(Fuse_ins,'Fuse_ins')
		Insulation = geompy.MakePipe(Fuse_ins, self.Sketch)
		geompy.addToStudy(Insulation,"Insulation")
		
		self.Geom = Insulation
		
		#Group creation 
		Temp = geompy.GetInPlace(Insulation,self.Line_1D1,True)
		Subshape1 = geompy.SubShapeAll(Temp,geompy.ShapeType['EDGE'])
		Group_Line_1D1 = geompy.CreateGroup(Insulation, geompy.ShapeType['EDGE'])
		geompy.UnionList(Group_Line_1D1,Subshape1)
		geompy.addToStudyInFather(Insulation,Group_Line_1D1, 'Line_1D1')
		self.Line_1D1 = Group_Line_1D1
		
		Temp = geompy.GetInPlace(Insulation,self.Line_1D2,True)
		Subshape1 = geompy.SubShapeAll(Temp,geompy.ShapeType['EDGE'])
		Group_Line_1D2 = geompy.CreateGroup(Insulation, geompy.ShapeType['EDGE'])
		geompy.UnionList(Group_Line_1D2,Subshape1)
		geompy.addToStudyInFather(Insulation,Group_Line_1D2, 'Line_1D2')
		self.Line_1D2 = Group_Line_1D2
		
		self.Geom = Insulation
		
		Temp = geompy.GetInPlace(Insulation,Ins_ext_face,True)
		Subshape1 = geompy.SubShapeAll(Temp,geompy.ShapeType['FACE'])
		Group_Ins_ext_face = geompy.CreateGroup(Insulation, geompy.ShapeType['FACE'])
		geompy.UnionList(Group_Ins_ext_face,Subshape1)
		geompy.addToStudyInFather(Insulation,Group_Ins_ext_face, 'Ins_ext_face')
		self.Group.append(Group(group=Group_Ins_ext_face,name=self.Name+'_Ins_ext_face',type="FACE"))
		self.Group.append(Group(group=Group_Ins_ext_face,name='Ins_ext_face',type="FACE"))
		
		Temp = geompy.GetInPlace(Insulation,Steel_ext_face,True)
		Subshape1 = geompy.SubShapeAll(Temp,geompy.ShapeType['FACE'])
		Group_Steel_ext_face = geompy.CreateGroup(Insulation, geompy.ShapeType['FACE'])
		geompy.UnionList(Group_Steel_ext_face,Subshape1)
		geompy.addToStudyInFather(Insulation,Group_Steel_ext_face, 'Ins_int_face')
		self.Group.append(Group(group=Group_Steel_ext_face,name=self.Name+'_Ins_int_face',type="FACE"))
		self.Group.append(Group(group=Group_Steel_ext_face,name='Ins_int_face',type="FACE"))
		
		
		Temp = geompy.GetInPlace(Insulation,Inlet_face,True)
		Subshape1 = geompy.SubShapeAll(Temp,geompy.ShapeType['FACE'])
		Group_Inlet_face = geompy.CreateGroup(Insulation, geompy.ShapeType['FACE'])
		geompy.UnionList(Group_Inlet_face,Subshape1)
		geompy.addToStudyInFather(Insulation,Group_Inlet_face, 'Inlet_face')
		self.Group.append(Group(group=Group_Inlet_face,name=self.Name+'_Inlet_face',type="FACE"))
		self.Group.append(Group(group=Group_Inlet_face,name='Inlet_face',type="FACE"))
		
		Temp = geompy.GetInPlace(Insulation,Outlet_face,True)
		Subshape1 = geompy.SubShapeAll(Temp,geompy.ShapeType['FACE'])
		Group_Outlet_face = geompy.CreateGroup(Insulation, geompy.ShapeType['FACE'])
		geompy.UnionList(Group_Outlet_face,Subshape1)
		geompy.addToStudyInFather(Insulation,Group_Outlet_face, 'Outlet_face')
		self.Group.append(Group(group=Group_Outlet_face,name=self.Name+'_Outlet_face',type="FACE"))
		self.Group.append(Group(group=Group_Outlet_face,name='Outlet_face',type="FACE"))
		
	def Generate_elbow(self) :
		geompy=self.geompy
		if (self.Inlet_normal == [1,0,0] or self.Inlet_normal==[-1,0,0]):
			Vertex_1_pip_ext = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1],self.Inlet_position[2]-self.pipe_ext_r)
				
			Vertex_2_pip_ext = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1]-self.pipe_ext_r,self.Inlet_position[2])
			
			Vertex_3_pip_ext = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1],self.Inlet_position[2]+self.pipe_ext_r)
			
			Vertex_4_pip_ext = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1]+self.pipe_ext_r,self.Inlet_position[2])

			Vertex_1_ins = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1],self.Inlet_position[2]-self.ins_r)
			
			Vertex_2_ins = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1]-self.ins_r,self.Inlet_position[2])
			
			Vertex_3_ins = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1],self.Inlet_position[2]+self.ins_r)
			
			Vertex_4_ins = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1]+self.ins_r,self.Inlet_position[2])
			
			Vertex_Inlet_1 = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1]-5.0,self.Inlet_position[2]-5.0)

			Vertex_Inlet_2 = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1]-5.0,self.Inlet_position[2]+5.0)
			
			Vertex_Inlet_3 = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1]+5.0,self.Inlet_position[2]+5.0)
			
			Vertex_Inlet_4 = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1]+5.0,self.Inlet_position[2]-5.0) 
		
		elif (self.Inlet_normal == [0,1,0] or self.Inlet_normal==[0,1,0]):
			
			Vertex_1_pip_ext = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1],self.Inlet_position[2]-self.pipe_ext_r)
			
			Vertex_2_pip_ext = geompy.MakeVertex(self.Inlet_position[0]+self.pipe_ext_r,self.Inlet_position[1],self.Inlet_position[2])
			
			Vertex_3_pip_ext = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1],self.Inlet_position[2]+self.pipe_ext_r)
			
			Vertex_4_pip_ext = geompy.MakeVertex(self.Inlet_position[0]-self.pipe_ext_r,self.Inlet_position[1],self.Inlet_position[2])
			
			Vertex_1_ins = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1],self.Inlet_position[2]-self.ins_r)
			
			Vertex_2_ins = geompy.MakeVertex(self.Inlet_position[0]+self.ins_r,self.Inlet_position[1],self.Inlet_position[2])
			
			Vertex_3_ins = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1],self.Inlet_position[2]+self.ins_r)
			
			Vertex_4_ins = geompy.MakeVertex(self.Inlet_position[0]-self.ins_r,self.Inlet_position[1],self.Inlet_position[2])
			
			Vertex_Inlet_1 = geompy.MakeVertex(self.Inlet_position[0]+5.0,self.Inlet_position[1],self.Inlet_position[2]-5.0)
			
			Vertex_Inlet_2 = geompy.MakeVertex(self.Inlet_position[0]+5.0,self.Inlet_position[1],self.Inlet_position[2]+5.0)
			
			Vertex_Inlet_3 = geompy.MakeVertex(self.Inlet_position[0]-5.0,self.Inlet_position[1],self.Inlet_position[2]+5.0)
			
			Vertex_Inlet_4 = geompy.MakeVertex(self.Inlet_position[0]-5.0,self.Inlet_position[1],self.Inlet_position[2]-5.0)
		
		elif (self.Inlet_normal == [0,0,1] or self.Inlet_normal==[0,0,-1]): 
			
			Vertex_1_pip_ext = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1]-self.pipe_ext_r,self.Inlet_position[2])
			
			Vertex_2_pip_ext = geompy.MakeVertex(self.Inlet_position[0]-self.pipe_ext_r,self.Inlet_position[1],self.Inlet_position[2])
			
			Vertex_3_pip_ext = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1]+self.pipe_ext_r,self.Inlet_position[2])
			
			Vertex_4_pip_ext = geompy.MakeVertex(self.Inlet_position[0]+self.pipe_ext_r,self.Inlet_position[1],self.Inlet_position[2])
			
			Vertex_1_ins = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1]-self.ins_r,self.Inlet_position[2])
			
			Vertex_2_ins = geompy.MakeVertex(self.Inlet_position[0]-self.ins_r,self.Inlet_position[1],self.Inlet_position[2])
			
			Vertex_3_ins = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1]+self.ins_r,self.Inlet_position[2])
			
			Vertex_4_ins = geompy.MakeVertex(self.Inlet_position[0]+self.ins_r,self.Inlet_position[1],self.Inlet_position[2])
			
			Vertex_Inlet_1 = geompy.MakeVertex(self.Inlet_position[0]-5.0,self.Inlet_position[1]-5.0,self.Inlet_position[2])
			
			Vertex_Inlet_2 = geompy.MakeVertex(self.Inlet_position[0]-5.0,self.Inlet_position[1]+5.0,self.Inlet_position[2])
			
			Vertex_Inlet_3 = geompy.MakeVertex(self.Inlet_position[0]+5.0,self.Inlet_position[1]+5.0,self.Inlet_position[2])
			
			Vertex_Inlet_4 = geompy.MakeVertex(self.Inlet_position[0]+5.0,self.Inlet_position[1]-5.0,self.Inlet_position[2])
        
		Vertex_1_pip_ext = geompy.MakeRotation(Vertex_1_pip_ext, self.Vector_rotate[0], self.angle_rotate[0]*math.pi/180.0)
		Vertex_2_pip_ext = geompy.MakeRotation(Vertex_2_pip_ext, self.Vector_rotate[0], self.angle_rotate[0]*math.pi/180.0)
		Vertex_3_pip_ext = geompy.MakeRotation(Vertex_3_pip_ext, self.Vector_rotate[0], self.angle_rotate[0]*math.pi/180.0)
		Vertex_4_pip_ext = geompy.MakeRotation(Vertex_4_pip_ext, self.Vector_rotate[0], self.angle_rotate[0]*math.pi/180.0)
        
		Vertex_1_ins = geompy.MakeRotation(Vertex_1_ins, self.Vector_rotate[0], self.angle_rotate[0]*math.pi/180.0)
		Vertex_2_ins = geompy.MakeRotation(Vertex_2_ins, self.Vector_rotate[0], self.angle_rotate[0]*math.pi/180.0)
		Vertex_3_ins = geompy.MakeRotation(Vertex_3_ins, self.Vector_rotate[0], self.angle_rotate[0]*math.pi/180.0)
		Vertex_4_ins = geompy.MakeRotation(Vertex_4_ins, self.Vector_rotate[0], self.angle_rotate[0]*math.pi/180.0)
		
		if (self.Outlet_normal == [1,0,0] or self.Outlet_normal==[-1,0,0]):
            
			Vertex_1_pip_ext_bis = geompy.MakeVertex(self.Outlet_position[0],self.Outlet_position[1],self.Outlet_position[2]-self.pipe_ext_r)
				
			Vertex_2_pip_ext_bis = geompy.MakeVertex(self.Outlet_position[0],self.Outlet_position[1]-self.pipe_ext_r,self.Outlet_position[2])
			
			Vertex_3_pip_ext_bis = geompy.MakeVertex(self.Outlet_position[0],self.Outlet_position[1],self.Outlet_position[2]+self.pipe_ext_r)
			
			Vertex_4_pip_ext_bis = geompy.MakeVertex(self.Outlet_position[0],self.Outlet_position[1]+self.pipe_ext_r,self.Outlet_position[2])

			Vertex_1_ins_bis = geompy.MakeVertex(self.Outlet_position[0],self.Outlet_position[1],self.Outlet_position[2]-self.ins_r)
			
			Vertex_2_ins_bis = geompy.MakeVertex(self.Outlet_position[0],self.Outlet_position[1]-self.ins_r,self.Outlet_position[2])
			
			Vertex_3_ins_bis = geompy.MakeVertex(self.Outlet_position[0],self.Outlet_position[1],self.Outlet_position[2]+self.ins_r)
			
			Vertex_4_ins_bis = geompy.MakeVertex(self.Outlet_position[0],self.Outlet_position[1]+self.ins_r,self.Outlet_position[2])
			
			Vertex_Outlet_1 = geompy.MakeVertex(self.Outlet_position[0],self.Outlet_position[1]-5.0,self.Outlet_position[2]-5.0)

			Vertex_Outlet_2 = geompy.MakeVertex(self.Outlet_position[0],self.Outlet_position[1]-5.0,self.Outlet_position[2]+5.0)
			
			Vertex_Outlet_3 = geompy.MakeVertex(self.Outlet_position[0],self.Outlet_position[1]+5.0,self.Outlet_position[2]+5.0)
			
			Vertex_Outlet_4 = geompy.MakeVertex(self.Outlet_position[0],self.Outlet_position[1]+5.0,self.Outlet_position[2]-5.0) 

		
		elif (self.Outlet_normal == [0,1,0] or self.Outlet_normal==[0,-1,0]):
			
			Vertex_1_pip_ext_bis = geompy.MakeVertex(self.Outlet_position[0],self.Outlet_position[1],self.Outlet_position[2]-self.pipe_ext_r)
			
			Vertex_2_pip_ext_bis = geompy.MakeVertex(self.Outlet_position[0]+self.pipe_ext_r,self.Outlet_position[1],self.Outlet_position[2])
			
			Vertex_3_pip_ext_bis = geompy.MakeVertex(self.Outlet_position[0],self.Outlet_position[1],self.Outlet_position[2]+self.pipe_ext_r)
			
			Vertex_4_pip_ext_bis = geompy.MakeVertex(self.Outlet_position[0]-self.pipe_ext_r,self.Outlet_position[1],self.Outlet_position[2])
			
			Vertex_1_ins_bis = geompy.MakeVertex(self.Outlet_position[0],self.Outlet_position[1],self.Outlet_position[2]-self.ins_r)
			
			Vertex_2_ins_bis = geompy.MakeVertex(self.Outlet_position[0]+self.ins_r,self.Outlet_position[1],self.Outlet_position[2])
			
			Vertex_3_ins_bis = geompy.MakeVertex(self.Outlet_position[0],self.Outlet_position[1],self.Outlet_position[2]+self.ins_r)
			
			Vertex_4_ins_bis = geompy.MakeVertex(self.Outlet_position[0]-self.ins_r,self.Outlet_position[1],self.Outlet_position[2])
			
			Vertex_Outlet_1 = geompy.MakeVertex(self.Outlet_position[0]+5.0,self.Outlet_position[1],self.Outlet_position[2]-5.0)
			
			Vertex_Outlet_2 = geompy.MakeVertex(self.Outlet_position[0]+5.0,self.Outlet_position[1],self.Outlet_position[2]+5.0)
			
			Vertex_Outlet_3 = geompy.MakeVertex(self.Outlet_position[0]-5.0,self.Outlet_position[1],self.Outlet_position[2]+5.0)
			
			Vertex_Outlet_4 = geompy.MakeVertex(self.Outlet_position[0]-5.0,self.Outlet_position[1],self.Outlet_position[2]-5.0)
			
		
		elif (self.Outlet_normal == [0,0,1] or self.Outlet_normal==[0,0,-1]): 
			
			Vertex_1_pip_ext_bis = geompy.MakeVertex(self.Outlet_position[0],self.Outlet_position[1]-self.pipe_ext_r,self.Outlet_position[2])
			
			Vertex_2_pip_ext_bis = geompy.MakeVertex(self.Outlet_position[0]-self.pipe_ext_r,self.Outlet_position[1],self.Outlet_position[2])
			
			Vertex_3_pip_ext_bis = geompy.MakeVertex(self.Outlet_position[0],self.Outlet_position[1]+self.pipe_ext_r,self.Outlet_position[2])
			
			Vertex_4_pip_ext_bis = geompy.MakeVertex(self.Outlet_position[0]+self.pipe_ext_r,self.Outlet_position[1],self.Outlet_position[2])
			
			Vertex_1_ins_bis = geompy.MakeVertex(self.Outlet_position[0],self.Outlet_position[1]-self.ins_r,self.Outlet_position[2])
			
			Vertex_2_ins_bis = geompy.MakeVertex(self.Outlet_position[0]-self.ins_r,self.Outlet_position[1],self.Outlet_position[2])
			
			Vertex_3_ins_bis = geompy.MakeVertex(self.Outlet_position[0],self.Outlet_position[1]+self.ins_r,self.Outlet_position[2])
			
			Vertex_4_ins_bis = geompy.MakeVertex(self.Outlet_position[0]+self.ins_r,self.Outlet_position[1],self.Outlet_position[2])
			
			Vertex_Outlet_1 = geompy.MakeVertex(self.Outlet_position[0]-5.0,self.Outlet_position[1]-5.0,self.Outlet_position[2])
			
			Vertex_Outlet_2 = geompy.MakeVertex(self.Outlet_position[0]-5.0,self.Outlet_position[1]+5.0,self.Outlet_position[2])
			
			Vertex_Outlet_3 = geompy.MakeVertex(self.Outlet_position[0]+5.0,self.Outlet_position[1]+5.0,self.Outlet_position[2])
			
			Vertex_Outlet_4 = geompy.MakeVertex(self.Outlet_position[0]+5.0,self.Outlet_position[1]-5.0,self.Outlet_position[2])
			
		Vertex_1_pip_ext_bis = geompy.MakeRotation(Vertex_1_pip_ext_bis, self.Vector_rotate[1], self.angle_rotate[1]*math.pi/180.0)
		Vertex_2_pip_ext_bis = geompy.MakeRotation(Vertex_2_pip_ext_bis, self.Vector_rotate[1], self.angle_rotate[1]*math.pi/180.0)
		Vertex_3_pip_ext_bis = geompy.MakeRotation(Vertex_3_pip_ext_bis, self.Vector_rotate[1], self.angle_rotate[1]*math.pi/180.0)
		Vertex_4_pip_ext_bis = geompy.MakeRotation(Vertex_4_pip_ext_bis, self.Vector_rotate[1], self.angle_rotate[1]*math.pi/180.0)
		
		Vertex_1_ins_bis = geompy.MakeRotation(Vertex_1_ins_bis, self.Vector_rotate[1], self.angle_rotate[1]*math.pi/180.0)
		Vertex_2_ins_bis = geompy.MakeRotation(Vertex_2_ins_bis, self.Vector_rotate[1], self.angle_rotate[1]*math.pi/180.0)
		Vertex_3_ins_bis = geompy.MakeRotation(Vertex_3_ins_bis, self.Vector_rotate[1], self.angle_rotate[1]*math.pi/180.0)
		Vertex_4_ins_bis = geompy.MakeRotation(Vertex_4_ins_bis, self.Vector_rotate[1], self.angle_rotate[1]*math.pi/180.0)
		
		geompy.addToStudy(Vertex_1_pip_ext,'Vertex_1_pip_ext')
		geompy.addToStudy(Vertex_2_pip_ext,'Vertex_2_pip_ext')
		geompy.addToStudy(Vertex_3_pip_ext,'Vertex_3_pip_ext')
		geompy.addToStudy(Vertex_4_pip_ext,'Vertex_4_pip_ext')
		geompy.addToStudy(Vertex_1_pip_ext_bis,'Vertex_1_pip_ext_bis')
		geompy.addToStudy(Vertex_2_pip_ext_bis,'Vertex_2_pip_ext_bis')
		geompy.addToStudy(Vertex_3_pip_ext_bis,'Vertex_3_pip_ext_bis')
		geompy.addToStudy(Vertex_4_pip_ext_bis,'Vertex_4_pip_ext_bis')
		geompy.addToStudy(Vertex_1_ins,'Vertex_1_ins')
		geompy.addToStudy(Vertex_2_ins,'Vertex_2_ins')
		geompy.addToStudy(Vertex_3_ins,'Vertex_3_ins')
		geompy.addToStudy(Vertex_4_ins,'Vertex_4_ins')
		geompy.addToStudy(Vertex_1_ins_bis,'Vertex_1_ins_bis')
		geompy.addToStudy(Vertex_2_ins_bis,'Vertex_2_ins_bis')
		geompy.addToStudy(Vertex_3_ins_bis,'Vertex_3_ins_bis')
		geompy.addToStudy(Vertex_4_ins_bis,'Vertex_4_ins_bis')
		geompy.addToStudy(Vertex_Inlet_1,'Vertex_Inlet_1')
		geompy.addToStudy(Vertex_Inlet_2,'Vertex_Inlet_2')
		geompy.addToStudy(Vertex_Inlet_3,'Vertex_Inlet_3')
		geompy.addToStudy(Vertex_Inlet_4,'Vertex_Inlet_4')
		geompy.addToStudy(Vertex_Outlet_1,'Vertex_Outlet_1')
		geompy.addToStudy(Vertex_Outlet_1,'Vertex_Outlet_2')
		geompy.addToStudy(Vertex_Outlet_1,'Vertex_Outlet_3')
		geompy.addToStudy(Vertex_Outlet_1,'Vertex_Outlet_4')
		
		###Arc and lines creations
		Arc_1_ins = geompy.MakeArcCenter(self.Vertex_Center_In,Vertex_1_ins,Vertex_2_ins)
		Arc_2_ins = geompy.MakeArcCenter(self.Vertex_Center_In,Vertex_2_ins,Vertex_3_ins)
		Arc_3_ins = geompy.MakeArcCenter(self.Vertex_Center_In,Vertex_3_ins,Vertex_4_ins)
		Arc_4_ins = geompy.MakeArcCenter(self.Vertex_Center_In,Vertex_4_ins,Vertex_1_ins)
		
		Arc_1_ins_bis = geompy.MakeArcCenter(self.Vertex_Center_Out,Vertex_1_ins_bis,Vertex_2_ins_bis)
		Arc_2_ins_bis = geompy.MakeArcCenter(self.Vertex_Center_Out,Vertex_2_ins_bis,Vertex_3_ins_bis)
		Arc_3_ins_bis = geompy.MakeArcCenter(self.Vertex_Center_Out,Vertex_3_ins_bis,Vertex_4_ins_bis)
		Arc_4_ins_bis = geompy.MakeArcCenter(self.Vertex_Center_Out,Vertex_4_ins_bis,Vertex_1_ins_bis)
		
		Arc_1_pip_ext = geompy.MakeArcCenter(self.Vertex_Center_In,Vertex_1_pip_ext,Vertex_2_pip_ext)
		Arc_2_pip_ext = geompy.MakeArcCenter(self.Vertex_Center_In,Vertex_2_pip_ext,Vertex_3_pip_ext)
		Arc_3_pip_ext = geompy.MakeArcCenter(self.Vertex_Center_In,Vertex_3_pip_ext,Vertex_4_pip_ext)
		Arc_4_pip_ext = geompy.MakeArcCenter(self.Vertex_Center_In,Vertex_4_pip_ext,Vertex_1_pip_ext)
		
		Arc_1_pip_ext_bis = geompy.MakeArcCenter(self.Vertex_Center_Out,Vertex_1_pip_ext_bis,Vertex_2_pip_ext_bis)
		Arc_2_pip_ext_bis = geompy.MakeArcCenter(self.Vertex_Center_Out,Vertex_2_pip_ext_bis,Vertex_3_pip_ext_bis)
		Arc_3_pip_ext_bis = geompy.MakeArcCenter(self.Vertex_Center_Out,Vertex_3_pip_ext_bis,Vertex_4_pip_ext_bis)
		Arc_4_pip_ext_bis = geompy.MakeArcCenter(self.Vertex_Center_Out,Vertex_4_pip_ext_bis,Vertex_1_pip_ext_bis)
		
		Line_1_ins = geompy.MakeLineTwoPnt(Vertex_1_pip_ext, Vertex_1_ins)
		Line_2_ins = geompy.MakeLineTwoPnt(Vertex_2_pip_ext, Vertex_2_ins)
		Line_3_ins = geompy.MakeLineTwoPnt(Vertex_3_pip_ext, Vertex_3_ins)
		Line_4_ins = geompy.MakeLineTwoPnt(Vertex_4_pip_ext, Vertex_4_ins)
		
		Line_1_ins_bis = geompy.MakeLineTwoPnt(Vertex_1_pip_ext_bis, Vertex_1_ins_bis)
		Line_2_ins_bis = geompy.MakeLineTwoPnt(Vertex_2_pip_ext_bis, Vertex_2_ins_bis)
		Line_3_ins_bis = geompy.MakeLineTwoPnt(Vertex_3_pip_ext_bis, Vertex_3_ins_bis)
		Line_4_ins_bis = geompy.MakeLineTwoPnt(Vertex_4_pip_ext_bis, Vertex_4_ins_bis)
		
		Line_Inlet_1 = geompy.MakeLineTwoPnt(Vertex_Inlet_1,Vertex_Inlet_2)
		Line_Inlet_2 = geompy.MakeLineTwoPnt(Vertex_Inlet_2,Vertex_Inlet_3)
		Line_Inlet_3 = geompy.MakeLineTwoPnt(Vertex_Inlet_3,Vertex_Inlet_4)
		Line_Inlet_4 = geompy.MakeLineTwoPnt(Vertex_Inlet_4,Vertex_Inlet_1)
		
		Line_Outlet_1 = geompy.MakeLineTwoPnt(Vertex_Outlet_1,Vertex_Outlet_2)
		Line_Outlet_2 = geompy.MakeLineTwoPnt(Vertex_Outlet_2,Vertex_Outlet_3)
		Line_Outlet_3 = geompy.MakeLineTwoPnt(Vertex_Outlet_3,Vertex_Outlet_4)
		Line_Outlet_4 = geompy.MakeLineTwoPnt(Vertex_Outlet_4,Vertex_Outlet_1)
		
		Line_1D1_ins  =geompy.MakeFuseList([Line_1_ins,Line_2_ins,Line_3_ins,Line_4_ins,Line_1_ins_bis,Line_2_ins_bis,Line_3_ins_bis,Line_4_ins_bis], True, False) 
		geompy.addToStudy(Line_1D1_ins,'Line_1D1_ins')
		Line_1D2_ins=geompy.MakeFuseList([Arc_1_ins,Arc_2_ins,Arc_3_ins,Arc_4_ins,Arc_1_ins_bis,Arc_2_ins_bis,Arc_3_ins_bis,Arc_4_ins_bis,Arc_1_pip_ext,Arc_2_pip_ext,Arc_3_pip_ext,Arc_4_pip_ext,Arc_1_pip_ext_bis,Arc_2_pip_ext_bis,Arc_3_pip_ext_bis,Arc_4_pip_ext_bis], True, False) 
		geompy.addToStudy(Line_1D2_ins,'Line_1D2_ins')
		
		self.Line_1D1 = Line_1D1_ins
		self.Line_1D2 = Line_1D2_ins
		
		geompy.addToStudy(Arc_1_ins,"Arc_1_ins")
		geompy.addToStudy(Arc_2_ins,"Arc_2_ins")
		geompy.addToStudy(Arc_3_ins,"Arc_3_ins")
		geompy.addToStudy(Arc_4_ins,"Arc_4_ins")
		geompy.addToStudy(Arc_1_ins_bis,"Arc_1_ins_bis")
		geompy.addToStudy(Arc_2_ins_bis,"Arc_2_ins_bis")
		geompy.addToStudy(Arc_3_ins_bis,"Arc_3_ins_bis")
		geompy.addToStudy(Arc_4_ins_bis,"Arc_4_ins_bis")
		geompy.addToStudy(Arc_1_pip_ext,"Arc_1_pip_ext")
		geompy.addToStudy(Arc_2_pip_ext,"Arc_2_pip_ext")
		geompy.addToStudy(Arc_3_pip_ext,"Arc_3_pip_ext")
		geompy.addToStudy(Arc_4_pip_ext,"Arc_4_pip_ext")
		geompy.addToStudy(Arc_1_pip_ext_bis,"Arc_1_pip_ext_bis")
		geompy.addToStudy(Arc_2_pip_ext_bis,"Arc_2_pip_ext_bis")
		geompy.addToStudy(Arc_3_pip_ext_bis,"Arc_3_pip_ext_bis")
		geompy.addToStudy(Arc_4_pip_ext_bis,"Arc_4_pip_ext_bis")
		geompy.addToStudy(Line_1_ins,"Line_1_ins")
		geompy.addToStudy(Line_2_ins,"Line_2_ins")
		geompy.addToStudy(Line_3_ins,"Line_3_ins")
		geompy.addToStudy(Line_4_ins,"Line_4_ins")
		geompy.addToStudy(Line_1_ins_bis,"Line_1_ins_bis")
		geompy.addToStudy(Line_2_ins_bis,"Line_2_ins_bis")
		geompy.addToStudy(Line_3_ins_bis,"Line_3_ins_bis")
		geompy.addToStudy(Line_4_ins_bis,"Line_4_ins_bis")
		geompy.addToStudy(Line_Inlet_1,"Line_Inlet_1")
		geompy.addToStudy(Line_Inlet_2,"Line_Inlet_2")
		geompy.addToStudy(Line_Inlet_3,"Line_Inlet_3")
		geompy.addToStudy(Line_Inlet_4,"Line_Inlet_4")
		geompy.addToStudy(Line_Outlet_1,"Line_Outlet_1")
		geompy.addToStudy(Line_Outlet_2,"Line_Outlet_2")
		geompy.addToStudy(Line_Outlet_3,"Line_Outlet_3")
		geompy.addToStudy(Line_Outlet_4,"Line_Outlet_4")
		
		#Face creation 
		
		Face_ins1 = geompy.MakeFaceWires([Line_1_ins,Arc_1_pip_ext,Line_2_ins,Arc_1_ins],1)
		Face_ins2 = geompy.MakeFaceWires([Line_2_ins,Arc_2_pip_ext,Line_3_ins,Arc_2_ins],1)
		Face_ins3 = geompy.MakeFaceWires([Line_3_ins,Arc_3_pip_ext,Line_4_ins,Arc_3_ins],1)
		Face_ins4 = geompy.MakeFaceWires([Line_4_ins,Arc_4_pip_ext,Line_1_ins,Arc_4_ins],1)
		
		geompy.addToStudy(Face_ins1,"Face_ins1")
		geompy.addToStudy(Face_ins2,"Face_ins2")
		geompy.addToStudy(Face_ins3,"Face_ins3")
		geompy.addToStudy(Face_ins4,"Face_ins4")
		
		Inlet_face = geompy.MakeFaceWires([Line_Inlet_1,Line_Inlet_2,Line_Inlet_3,Line_Inlet_4],1)
		geompy.addToStudy(Inlet_face,'Inlet_face')
		
		Outlet_face = geompy.MakeFaceWires([Line_Outlet_1,Line_Outlet_2,Line_Outlet_3,Line_Outlet_4],1)
		geompy.addToStudy(Inlet_face,'Inlet_face')
		
		#Circle and pipe creation for groups
		
		Circle_pipe_ext = geompy.MakeFuseList([Arc_1_pip_ext,Arc_2_pip_ext,Arc_3_pip_ext,Arc_4_pip_ext])
		Steel_ext_face = geompy.MakePipe(Circle_pipe_ext, self.Sketch)
		
		Circle_ins = geompy.MakeFuseList([Arc_1_ins,Arc_2_ins,Arc_3_ins,Arc_4_ins])
		Ins_ext_face = geompy.MakePipe(Circle_ins, self.Sketch)
		
		#Pipe creation
		Fuse_ins = geompy.MakeFuseList([Face_ins1, Face_ins2, Face_ins3, Face_ins4], True, False)
		geompy.addToStudy(Fuse_ins,'Fuse_ins')
		Insulation = geompy.MakePipe(Fuse_ins, self.Sketch)
		geompy.addToStudy(Insulation,"Insulation")
		
		self.Geom = Insulation
		
		#Group creation 
		Temp = geompy.GetInPlace(Insulation,self.Line_1D1,True)
		Subshape1 = geompy.SubShapeAll(Temp,geompy.ShapeType['EDGE'])
		Group_Line_1D1 = geompy.CreateGroup(Insulation, geompy.ShapeType['EDGE'])
		geompy.UnionList(Group_Line_1D1,Subshape1)
		geompy.addToStudyInFather(Insulation,Group_Line_1D1, 'Line_1D1')
		self.Line_1D1 = Group_Line_1D1
		
		Temp = geompy.GetInPlace(Insulation,self.Line_1D2,True)
		Subshape1 = geompy.SubShapeAll(Temp,geompy.ShapeType['EDGE'])
		Group_Line_1D2 = geompy.CreateGroup(Insulation, geompy.ShapeType['EDGE'])
		geompy.UnionList(Group_Line_1D2,Subshape1)
		geompy.addToStudyInFather(Insulation,Group_Line_1D2, 'Line_1D2')
		self.Line_1D2 = Group_Line_1D2
		
		self.Geom = Insulation
		
		Temp = geompy.GetInPlace(Insulation,Ins_ext_face,True)
		Subshape1 = geompy.SubShapeAll(Temp,geompy.ShapeType['FACE'])
		Group_Ins_ext_face = geompy.CreateGroup(Insulation, geompy.ShapeType['FACE'])
		geompy.UnionList(Group_Ins_ext_face,Subshape1)
		geompy.addToStudyInFather(Insulation,Group_Ins_ext_face, 'Ins_ext_face')
		self.Group.append(Group(group=Group_Ins_ext_face,name=self.Name+'_Ins_ext_face',type="FACE"))
		self.Group.append(Group(group=Group_Ins_ext_face,name='Ins_ext_face',type="FACE"))
		
		Temp = geompy.GetInPlace(Insulation,Steel_ext_face,True)
		Subshape1 = geompy.SubShapeAll(Temp,geompy.ShapeType['FACE'])
		Group_Steel_ext_face = geompy.CreateGroup(Insulation, geompy.ShapeType['FACE'])
		geompy.UnionList(Group_Steel_ext_face,Subshape1)
		geompy.addToStudyInFather(Insulation,Group_Steel_ext_face, 'Ins_int_face')
		self.Group.append(Group(group=Group_Steel_ext_face,name=self.Name+'_Ins_int_face',type="FACE"))
		self.Group.append(Group(group=Group_Steel_ext_face,name='Ins_int_face',type="FACE"))
		
		Temp = geompy.GetInPlace(Insulation,Inlet_face,True)
		Subshape1 = geompy.SubShapeAll(Temp,geompy.ShapeType['FACE'])
		Group_Inlet_face = geompy.CreateGroup(Insulation, geompy.ShapeType['FACE'])
		geompy.UnionList(Group_Inlet_face,Subshape1)
		geompy.addToStudyInFather(Insulation,Group_Inlet_face, 'Inlet_face')
		self.Group.append(Group(group=Group_Inlet_face,name=self.Name+'_Inlet_face',type="FACE"))
		self.Group.append(Group(group=Group_Inlet_face,name='Inlet_face',type="FACE"))
		
		Temp = geompy.GetInPlace(Insulation,Outlet_face,True)
		Subshape1 = geompy.SubShapeAll(Temp,geompy.ShapeType['FACE'])
		Group_Outlet_face = geompy.CreateGroup(Insulation, geompy.ShapeType['FACE'])
		geompy.UnionList(Group_Outlet_face,Subshape1)
		geompy.addToStudyInFather(Insulation,Group_Outlet_face, 'Outlet_face')
		self.Group.append(Group(group=Group_Outlet_face,name=self.Name+'_Outlet_face',type="FACE"))
		self.Group.append(Group(group=Group_Outlet_face,name='Outlet_face',type="FACE"))
		
	def Generate_Mesh(self) :
		Generate_Mesh(self)
		
	def set_mesh_group_from_geom(self):        
		set_mesh_group_from_geom(self)
		
		
	def set_mesh_parameter(self,
							n_cells_thick,
							n_cells_larg,
							cells_size_long):
		
		self.n_cells_thick = n_cells_thick
		self.n_cells_larg = n_cells_larg
		self.cells_size_long =cells_size_long
		
	def export_Mesh(self,dumpPath=None):
		if dumpPath != None :
			self.dumpPath = dumpPath
		filename=os.path.join(self.dumpPath,
								self.Name+'.med')
		try:
			os.makedirs(self.dumpPath)
		except:
			pass
		try :
			self.mesh.ExportMED(filename,
								auto_groups=0,
								version=41,
								overwrite=1,
								meshPart=None,
								autoDimension=1)
			print('mesh created : %s'%(filename))
			return filename
		except:
			print('ExportMED() failed. Invalid file name?')
			return None
				
class Steel() :
	def __init__(self,name,geompy,smesh) :
		self.Name = name
		self.Parent_object = None
		self.smesh= smesh
		self.geompy = geompy
		self.Geom = None
		self.mesh = None
		self.Group = []
		self.Line_1D1 = None
		self.Line_1D2 = None
		self.Line_1D3 = None
		self.diameter = None
		self.L = None
		self.W = None
		self.Outlet_normal = None
		self.Inlet_position = None
		self.Outlet_position = None
		self.Length = None
		self.Vertex_Center_In= None
		self.Vertex_Center_Out = None
		self.Vector_rotate = None
		self.angle_rotate = None
		self.pipe_ext_r = None
		self.pipe_int_r = None
		self.Sketch = None
		self.n_cells_thick = 2
		self.n_cells_larg = 5
		self.cells_size_long = 0.2
		self.dumpPath=None
		
	def Generate_straigth_pipe(self) :
		geompy=self.geompy
		if (self.Outlet_normal == [1,0,0] or self.Outlet_normal==[-1,0,0]):
			Vertex_1_pip_int = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1],self.Inlet_position[2]-self.pipe_int_r)
				
			Vertex_2_pip_int = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1]-self.pipe_int_r,self.Inlet_position[2])
			
			Vertex_3_pip_int = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1],self.Inlet_position[2]+self.pipe_int_r)
			
			Vertex_4_pip_int = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1]+self.pipe_int_r,self.Inlet_position[2])
			
			Vertex_1_pip_ext = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1],self.Inlet_position[2]-self.pipe_ext_r)
				
			Vertex_2_pip_ext = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1]-self.pipe_ext_r,self.Inlet_position[2])
			
			Vertex_3_pip_ext = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1],self.Inlet_position[2]+self.pipe_ext_r)
			
			Vertex_4_pip_ext = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1]+self.pipe_ext_r,self.Inlet_position[2])
			
			Vertex_Inlet_1 = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1]-5.0,self.Inlet_position[2]-5.0)

			Vertex_Inlet_2 = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1]-5.0,self.Inlet_position[2]+5.0)
			
			Vertex_Inlet_3 = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1]+5.0,self.Inlet_position[2]+5.0)
			
			Vertex_Inlet_4 = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1]+5.0,self.Inlet_position[2]-5.0) 
		
		elif (self.Outlet_normal == [0,1,0] or self.Outlet_normal==[0,1,0]):
		
			Vertex_1_pip_int = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1],self.Inlet_position[2]-self.pipe_int_r)
			
			Vertex_2_pip_int = geompy.MakeVertex(self.Inlet_position[0]+self.pipe_int_r,self.Inlet_position[1],self.Inlet_position[2])
			
			Vertex_3_pip_int = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1],self.Inlet_position[2]+self.pipe_int_r)
			
			Vertex_4_pip_int = geompy.MakeVertex(self.Inlet_position[0]-self.pipe_int_r,self.Inlet_position[1],self.Inlet_position[2])
			
			Vertex_1_pip_ext = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1],self.Inlet_position[2]-self.pipe_ext_r)
			
			Vertex_2_pip_ext = geompy.MakeVertex(self.Inlet_position[0]+self.pipe_ext_r,self.Inlet_position[1],self.Inlet_position[2])
			
			Vertex_3_pip_ext = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1],self.Inlet_position[2]+self.pipe_ext_r)
			
			Vertex_4_pip_ext = geompy.MakeVertex(self.Inlet_position[0]-self.pipe_ext_r,self.Inlet_position[1],self.Inlet_position[2])
			
			Vertex_Inlet_1 = geompy.MakeVertex(self.Inlet_position[0]+5.0,self.Inlet_position[1],self.Inlet_position[2]-5.0)
			
			Vertex_Inlet_2 = geompy.MakeVertex(self.Inlet_position[0]+5.0,self.Inlet_position[1],self.Inlet_position[2]+5.0)
			
			Vertex_Inlet_3 = geompy.MakeVertex(self.Inlet_position[0]-5.0,self.Inlet_position[1],self.Inlet_position[2]+5.0)
			
			Vertex_Inlet_4 = geompy.MakeVertex(self.Inlet_position[0]-5.0,self.Inlet_position[1],self.Inlet_position[2]-5.0)
			
		elif (self.Outlet_normal == [0,0,1] or self.Outlet_normal==[0,0,-1]): 
			
			Vertex_1_pip_int = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1]-self.pipe_int_r,self.Inlet_position[2])
			
			Vertex_2_pip_int = geompy.MakeVertex(self.Inlet_position[0]-self.pipe_int_r,self.Inlet_position[1],self.Inlet_position[2])
			
			Vertex_3_pip_int = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1]+self.pipe_int_r,self.Inlet_position[2])
			
			Vertex_4_pip_int = geompy.MakeVertex(self.Inlet_position[0]+self.pipe_int_r,self.Inlet_position[1],self.Inlet_position[2])
			
			Vertex_1_pip_ext = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1]-self.pipe_ext_r,self.Inlet_position[2])
			
			Vertex_2_pip_ext = geompy.MakeVertex(self.Inlet_position[0]-self.pipe_ext_r,self.Inlet_position[1],self.Inlet_position[2])
			
			Vertex_3_pip_ext = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1]+self.pipe_ext_r,self.Inlet_position[2])
			
			Vertex_4_pip_ext = geompy.MakeVertex(self.Inlet_position[0]+self.pipe_ext_r,self.Inlet_position[1],self.Inlet_position[2])
			
			Vertex_Inlet_1 = geompy.MakeVertex(self.Inlet_position[0]-5.0,self.Inlet_position[1]-5.0,self.Inlet_position[2])
			
			Vertex_Inlet_2 = geompy.MakeVertex(self.Inlet_position[0]-5.0,self.Inlet_position[1]+5.0,self.Inlet_position[2])
			
			Vertex_Inlet_3 = geompy.MakeVertex(self.Inlet_position[0]+5.0,self.Inlet_position[1]+5.0,self.Inlet_position[2])
			
			Vertex_Inlet_4 = geompy.MakeVertex(self.Inlet_position[0]+5.0,self.Inlet_position[1]-5.0,self.Inlet_position[2])
			
		Vertex_1_pip_int = geompy.MakeRotation(Vertex_1_pip_int, self.Vector_rotate, self.angle_rotate*math.pi/180.0)
		Vertex_2_pip_int = geompy.MakeRotation(Vertex_2_pip_int, self.Vector_rotate, self.angle_rotate*math.pi/180.0)
		Vertex_3_pip_int = geompy.MakeRotation(Vertex_3_pip_int, self.Vector_rotate, self.angle_rotate*math.pi/180.0)
		Vertex_4_pip_int = geompy.MakeRotation(Vertex_4_pip_int, self.Vector_rotate, self.angle_rotate*math.pi/180.0)
		
		Vertex_1_pip_ext = geompy.MakeRotation(Vertex_1_pip_ext, self.Vector_rotate, self.angle_rotate*math.pi/180.0)
		Vertex_2_pip_ext = geompy.MakeRotation(Vertex_2_pip_ext, self.Vector_rotate, self.angle_rotate*math.pi/180.0)
		Vertex_3_pip_ext = geompy.MakeRotation(Vertex_3_pip_ext, self.Vector_rotate, self.angle_rotate*math.pi/180.0)
		Vertex_4_pip_ext = geompy.MakeRotation(Vertex_4_pip_ext, self.Vector_rotate, self.angle_rotate*math.pi/180.0)
			
		Vertex_1_pip_int_bis = geompy.MakeTranslationTwoPoints(Vertex_1_pip_int,self.Vertex_Center_In,self.Vertex_Center_Out)
		Vertex_2_pip_int_bis = geompy.MakeTranslationTwoPoints(Vertex_2_pip_int,self.Vertex_Center_In,self.Vertex_Center_Out)
		Vertex_3_pip_int_bis = geompy.MakeTranslationTwoPoints(Vertex_3_pip_int,self.Vertex_Center_In,self.Vertex_Center_Out)
		Vertex_4_pip_int_bis = geompy.MakeTranslationTwoPoints(Vertex_4_pip_int,self.Vertex_Center_In,self.Vertex_Center_Out)
		
		Vertex_1_pip_ext_bis = geompy.MakeTranslationTwoPoints(Vertex_1_pip_ext,self.Vertex_Center_In,self.Vertex_Center_Out)
		Vertex_2_pip_ext_bis = geompy.MakeTranslationTwoPoints(Vertex_2_pip_ext,self.Vertex_Center_In,self.Vertex_Center_Out)
		Vertex_3_pip_ext_bis = geompy.MakeTranslationTwoPoints(Vertex_3_pip_ext,self.Vertex_Center_In,self.Vertex_Center_Out)
		Vertex_4_pip_ext_bis = geompy.MakeTranslationTwoPoints(Vertex_4_pip_ext,self.Vertex_Center_In,self.Vertex_Center_Out)
		
		geompy.addToStudy(Vertex_1_pip_int,'Vertex_1_pip_int')
		geompy.addToStudy(Vertex_2_pip_int,'Vertex_2_pip_int')
		geompy.addToStudy(Vertex_3_pip_int,'Vertex_3_pip_int')
		geompy.addToStudy(Vertex_4_pip_int,'Vertex_4_pip_int')
		geompy.addToStudy(Vertex_1_pip_ext,'Vertex_1_pip_ext')
		geompy.addToStudy(Vertex_2_pip_ext,'Vertex_2_pip_ext')
		geompy.addToStudy(Vertex_3_pip_ext,'Vertex_3_pip_ext')
		geompy.addToStudy(Vertex_4_pip_ext,'Vertex_4_pip_ext')
		geompy.addToStudy(Vertex_1_pip_int_bis,'Vertex_1_pip_int_bis')
		geompy.addToStudy(Vertex_2_pip_int_bis,'Vertex_2_pip_int_bis')
		geompy.addToStudy(Vertex_3_pip_int_bis,'Vertex_3_pip_int_bis')
		geompy.addToStudy(Vertex_4_pip_int_bis,'Vertex_4_pip_int_bis')
		geompy.addToStudy(Vertex_1_pip_ext_bis,'Vertex_1_pip_ext_bis')
		geompy.addToStudy(Vertex_2_pip_ext_bis,'Vertex_2_pip_ext_bis')
		geompy.addToStudy(Vertex_3_pip_ext_bis,'Vertex_3_pip_ext_bis')
		geompy.addToStudy(Vertex_4_pip_ext_bis,'Vertex_4_pip_ext_bis')
		geompy.addToStudy(Vertex_Inlet_1,'Vertex_Inlet_1')
		geompy.addToStudy(Vertex_Inlet_2,'Vertex_Inlet_2')
		geompy.addToStudy(Vertex_Inlet_3,'Vertex_Inlet_3')
		geompy.addToStudy(Vertex_Inlet_4,'Vertex_Inlet_4')
		
		
		###Arc and lines creations
		
		Arc_1_pip_int = geompy.MakeArcCenter(self.Vertex_Center_In,Vertex_1_pip_int,Vertex_2_pip_int)
		Arc_2_pip_int = geompy.MakeArcCenter(self.Vertex_Center_In,Vertex_2_pip_int,Vertex_3_pip_int)
		Arc_3_pip_int = geompy.MakeArcCenter(self.Vertex_Center_In,Vertex_3_pip_int,Vertex_4_pip_int)
		Arc_4_pip_int = geompy.MakeArcCenter(self.Vertex_Center_In,Vertex_4_pip_int,Vertex_1_pip_int)
		
		Arc_1_pip_int_bis = geompy.MakeArcCenter(self.Vertex_Center_Out,Vertex_1_pip_int_bis,Vertex_2_pip_int_bis)
		Arc_2_pip_int_bis = geompy.MakeArcCenter(self.Vertex_Center_Out,Vertex_2_pip_int_bis,Vertex_3_pip_int_bis)
		Arc_3_pip_int_bis = geompy.MakeArcCenter(self.Vertex_Center_Out,Vertex_3_pip_int_bis,Vertex_4_pip_int_bis)
		Arc_4_pip_int_bis = geompy.MakeArcCenter(self.Vertex_Center_Out,Vertex_4_pip_int_bis,Vertex_1_pip_int_bis)
		
		Arc_1_pip_ext = geompy.MakeArcCenter(self.Vertex_Center_In,Vertex_1_pip_ext,Vertex_2_pip_ext)
		Arc_2_pip_ext = geompy.MakeArcCenter(self.Vertex_Center_In,Vertex_2_pip_ext,Vertex_3_pip_ext)
		Arc_3_pip_ext = geompy.MakeArcCenter(self.Vertex_Center_In,Vertex_3_pip_ext,Vertex_4_pip_ext)
		Arc_4_pip_ext = geompy.MakeArcCenter(self.Vertex_Center_In,Vertex_4_pip_ext,Vertex_1_pip_ext)
		
		Arc_1_pip_ext_bis = geompy.MakeArcCenter(self.Vertex_Center_Out,Vertex_1_pip_ext_bis,Vertex_2_pip_ext_bis)
		Arc_2_pip_ext_bis = geompy.MakeArcCenter(self.Vertex_Center_Out,Vertex_2_pip_ext_bis,Vertex_3_pip_ext_bis)
		Arc_3_pip_ext_bis = geompy.MakeArcCenter(self.Vertex_Center_Out,Vertex_3_pip_ext_bis,Vertex_4_pip_ext_bis)
		Arc_4_pip_ext_bis = geompy.MakeArcCenter(self.Vertex_Center_Out,Vertex_4_pip_ext_bis,Vertex_1_pip_ext_bis)
		
		Line_1_pip = geompy.MakeLineTwoPnt(Vertex_1_pip_int, Vertex_1_pip_ext)
		Line_2_pip = geompy.MakeLineTwoPnt(Vertex_2_pip_int, Vertex_2_pip_ext)
		Line_3_pip = geompy.MakeLineTwoPnt(Vertex_3_pip_int, Vertex_3_pip_ext)
		Line_4_pip = geompy.MakeLineTwoPnt(Vertex_4_pip_int, Vertex_4_pip_ext)
		
		Line_1_pip_bis = geompy.MakeLineTwoPnt(Vertex_1_pip_int_bis, Vertex_1_pip_ext_bis)
		Line_2_pip_bis = geompy.MakeLineTwoPnt(Vertex_2_pip_int_bis, Vertex_2_pip_ext_bis)
		Line_3_pip_bis = geompy.MakeLineTwoPnt(Vertex_3_pip_int_bis, Vertex_3_pip_ext_bis)
		Line_4_pip_bis = geompy.MakeLineTwoPnt(Vertex_4_pip_int_bis, Vertex_4_pip_ext_bis)
		
		Line_Inlet_1 = geompy.MakeLineTwoPnt(Vertex_Inlet_1,Vertex_Inlet_2)
		Line_Inlet_2 = geompy.MakeLineTwoPnt(Vertex_Inlet_2,Vertex_Inlet_3)
		Line_Inlet_3 = geompy.MakeLineTwoPnt(Vertex_Inlet_3,Vertex_Inlet_4)
		Line_Inlet_4 = geompy.MakeLineTwoPnt(Vertex_Inlet_4,Vertex_Inlet_1)
		
		geompy.addToStudy(Arc_1_pip_int,"Arc_1_pip_int")
		geompy.addToStudy(Arc_2_pip_int,"Arc_2_pip_int")
		geompy.addToStudy(Arc_3_pip_int,"Arc_3_pip_int")
		geompy.addToStudy(Arc_4_pip_int,"Arc_4_pip_int")
		geompy.addToStudy(Arc_1_pip_int_bis,"Arc_1_pip_int_bis")
		geompy.addToStudy(Arc_2_pip_int_bis,"Arc_2_pip_int_bis")
		geompy.addToStudy(Arc_3_pip_int_bis,"Arc_3_pip_int_bis")
		geompy.addToStudy(Arc_4_pip_int_bis,"Arc_4_pip_int_bis")
		geompy.addToStudy(Arc_1_pip_ext,"Arc_1_pip_ext")
		geompy.addToStudy(Arc_2_pip_ext,"Arc_2_pip_ext")
		geompy.addToStudy(Arc_3_pip_ext,"Arc_3_pip_ext")
		geompy.addToStudy(Arc_4_pip_ext,"Arc_4_pip_ext")
		geompy.addToStudy(Arc_1_pip_ext_bis,"Arc_1_pip_ext_bis")
		geompy.addToStudy(Arc_2_pip_ext_bis,"Arc_2_pip_ext_bis")
		geompy.addToStudy(Arc_3_pip_ext_bis,"Arc_3_pip_ext_bis")
		geompy.addToStudy(Arc_4_pip_ext_bis,"Arc_4_pip_ext_bis")
		geompy.addToStudy(Line_1_pip,"Line_1_pip")
		geompy.addToStudy(Line_2_pip,"Line_2_pip")
		geompy.addToStudy(Line_3_pip,"Line_3_pip")
		geompy.addToStudy(Line_4_pip,"Line_4_pip")
		geompy.addToStudy(Line_1_pip_bis,"Line_1_pip_bis")
		geompy.addToStudy(Line_2_pip_bis,"Line_2_pip_bis")
		geompy.addToStudy(Line_3_pip_bis,"Line_3_pip_bis")
		geompy.addToStudy(Line_4_pip_bis,"Line_4_pip_bis")
		geompy.addToStudy(Vertex_Inlet_1,'Vertex_Inlet_1')
		geompy.addToStudy(Vertex_Inlet_2,'Vertex_Inlet_2')
		geompy.addToStudy(Vertex_Inlet_3,'Vertex_Inlet_3')
		geompy.addToStudy(Vertex_Inlet_4,'Vertex_Inlet_4')
		
		Line_1D1_Steel =geompy.MakeFuseList([Line_1_pip,Line_2_pip,Line_3_pip,Line_4_pip,Line_1_pip_bis,Line_2_pip_bis,Line_3_pip_bis,Line_4_pip_bis],True,False)
		geompy.addToStudy(Line_1D1_Steel,'Line_1D1_Steel')
		
		Line_1D2_Steel =geompy.MakeFuseList([Arc_1_pip_ext,Arc_2_pip_ext,Arc_3_pip_ext,Arc_4_pip_ext,Arc_1_pip_ext_bis,Arc_2_pip_ext_bis,Arc_3_pip_ext_bis,Arc_4_pip_ext_bis,Arc_1_pip_int,Arc_2_pip_int,Arc_3_pip_int,Arc_4_pip_int,Arc_1_pip_int_bis,Arc_2_pip_int_bis,Arc_3_pip_int_bis,Arc_4_pip_int_bis],True,False)
		geompy.addToStudy(Line_1D1_Steel,'Line_1D1_Steel')
		self.Line_1D1 = Line_1D1_Steel
		self.Line_1D2 = Line_1D2_Steel
		
		#Face creation
		
		Face_pipe1 = geompy.MakeFaceWires([Line_1_pip,Arc_1_pip_int,Line_2_pip,Arc_1_pip_ext],1)
		Face_pipe2 = geompy.MakeFaceWires([Line_2_pip,Arc_2_pip_int,Line_3_pip,Arc_2_pip_ext],1)
		Face_pipe3 = geompy.MakeFaceWires([Line_3_pip,Arc_3_pip_int,Line_4_pip,Arc_3_pip_ext],1)
		Face_pipe4 = geompy.MakeFaceWires([Line_4_pip,Arc_4_pip_int,Line_1_pip,Arc_4_pip_ext],1)
		
		geompy.addToStudy(Face_pipe1,"Face_pipe1")
		geompy.addToStudy(Face_pipe2,"Face_pipe2")
		geompy.addToStudy(Face_pipe3,"Face_pipe3")
		geompy.addToStudy(Face_pipe4,"Face_pipe4")
		
		Inlet_face = geompy.MakeFaceWires([Line_Inlet_1,Line_Inlet_2,Line_Inlet_3,Line_Inlet_4],1)
		geompy.addToStudy(Inlet_face,'Inlet_face')
		
		Outlet_face = geompy.MakeTranslationTwoPoints(Inlet_face,self.Vertex_Center_In,self.Vertex_Center_Out)
		geompy.addToStudy(Outlet_face,'Outlet_face')
		
		#Circle and pipe creation for groups
		Circle_pipe_int = geompy.MakeFuseList([Arc_1_pip_int,Arc_2_pip_int,Arc_3_pip_int,Arc_4_pip_int])
		
		Steel_int_face = geompy.MakePipe(Circle_pipe_int, self.Sketch)
		geompy.addToStudy(Steel_int_face,'Steel_int_face')
		
		Circle_pipe_ext = geompy.MakeFuseList([Arc_1_pip_ext,Arc_2_pip_ext,Arc_3_pip_ext,Arc_4_pip_ext])
		Steel_ext_face = geompy.MakePipe(Circle_pipe_ext, self.Sketch)
		

		
		#Pipe creation
		Fuse_Steel = geompy.MakeFuseList([Face_pipe1, Face_pipe2, Face_pipe3, Face_pipe4], True, False)
		geompy.addToStudy(Fuse_Steel,'Fuse_Steel')
		Steel = geompy.MakePipe(Fuse_Steel, self.Sketch)
		geompy.addToStudy(Steel,"Steel")
		self.Geom = Steel
		
		#Group creation 
		Temp = geompy.GetInPlace(Steel,self.Line_1D1,True)
		Subshape1 = geompy.SubShapeAll(Temp,geompy.ShapeType['EDGE'])
		Group_Line_1D1 = geompy.CreateGroup(Steel, geompy.ShapeType['EDGE'])
		geompy.UnionList(Group_Line_1D1,Subshape1)
		geompy.addToStudyInFather(Steel,Group_Line_1D1, 'Line_1D1')
		self.Line_1D1 = Group_Line_1D1
		
		Temp = geompy.GetInPlace(Steel,self.Line_1D2,True)
		Subshape1 = geompy.SubShapeAll(Temp,geompy.ShapeType['EDGE'])
		Group_Line_1D2 = geompy.CreateGroup(Steel, geompy.ShapeType['EDGE'])
		geompy.UnionList(Group_Line_1D2,Subshape1)
		geompy.addToStudyInFather(Steel,Group_Line_1D2, 'Line_1D2')
		self.Line_1D2 = Group_Line_1D2
		
		self.Geom = Steel
		
		Temp = geompy.GetInPlace(Steel,Steel_ext_face,True)
		Subshape1 = geompy.SubShapeAll(Temp,geompy.ShapeType['FACE'])
		Group_Steel_ext_face = geompy.CreateGroup(Steel, geompy.ShapeType['FACE'])
		geompy.UnionList(Group_Steel_ext_face,Subshape1)
		geompy.addToStudyInFather(Steel,Group_Steel_ext_face, 'Steel_ext_face')
		self.Group.append(Group(group=Group_Steel_ext_face,name=self.Name+'_Steel_ext_face',type="FACE"))
		self.Group.append(Group(group=Group_Steel_ext_face,name='Steel_ext_face',type="FACE"))
		
		Temp = geompy.GetInPlace(Steel,Steel_int_face,True)
		Subshape1 = geompy.SubShapeAll(Temp,geompy.ShapeType['FACE'])
		Group_Steel_int_face = geompy.CreateGroup(Steel, geompy.ShapeType['FACE'])
		geompy.UnionList(Group_Steel_int_face,Subshape1)
		geompy.addToStudyInFather(Steel,Group_Steel_int_face, 'Steel_int_face')
		self.Group.append(Group(group=Group_Steel_int_face,name=self.Name+'_Steel_int_face',type="FACE"))
		self.Group.append(Group(group=Group_Steel_int_face,name='Steel_int_face',type="FACE"))
		
		Temp = geompy.GetInPlace(Steel,Inlet_face,True)
		Subshape1 = geompy.SubShapeAll(Temp,geompy.ShapeType['FACE'])
		Group_Inlet_face = geompy.CreateGroup(Steel, geompy.ShapeType['FACE'])
		geompy.UnionList(Group_Inlet_face,Subshape1)
		geompy.addToStudyInFather(Steel,Group_Inlet_face, 'Inlet_face')
		self.Group.append(Group(group=Group_Inlet_face,name=self.Name+'_Inlet_face',type="FACE"))
		self.Group.append(Group(group=Group_Inlet_face,name='Inlet_face',type="FACE"))
		
		
		Temp = geompy.GetInPlace(Steel,Outlet_face,True)
		Subshape1 = geompy.SubShapeAll(Temp,geompy.ShapeType['FACE'])
		Group_Outlet_face = geompy.CreateGroup(Steel, geompy.ShapeType['FACE'])
		geompy.UnionList(Group_Outlet_face,Subshape1)
		geompy.addToStudyInFather(Steel,Group_Outlet_face, 'Outlet_face')
		self.Group.append(Group(group=Group_Outlet_face,name=self.Name+'_Outlet_face',type="FACE"))
		self.Group.append(Group(group=Group_Outlet_face,name='Outlet_face',type="FACE"))
		
	def Generate_elbow(self) :
		geompy=self.geompy
		if (self.Inlet_normal == [1,0,0] or self.Inlet_normal==[-1,0,0]):
			Vertex_1_pip_ext = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1],self.Inlet_position[2]-self.pipe_ext_r)
				
			Vertex_2_pip_ext = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1]-self.pipe_ext_r,self.Inlet_position[2])
			
			Vertex_3_pip_ext = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1],self.Inlet_position[2]+self.pipe_ext_r)
			
			Vertex_4_pip_ext = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1]+self.pipe_ext_r,self.Inlet_position[2])

			Vertex_1_pip_int = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1],self.Inlet_position[2]-self.pipe_int_r)
				
			Vertex_2_pip_int = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1]-self.pipe_int_r,self.Inlet_position[2])
			
			Vertex_3_pip_int = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1],self.Inlet_position[2]+self.pipe_int_r)
			
			Vertex_4_pip_int = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1]+self.pipe_int_r,self.Inlet_position[2])
			
			Vertex_Inlet_1 = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1]-5.0,self.Inlet_position[2]-5.0)

			Vertex_Inlet_2 = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1]-5.0,self.Inlet_position[2]+5.0)
			
			Vertex_Inlet_3 = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1]+5.0,self.Inlet_position[2]+5.0)
			
			Vertex_Inlet_4 = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1]+5.0,self.Inlet_position[2]-5.0) 
		
		elif (self.Inlet_normal == [0,1,0] or self.Inlet_normal==[0,1,0]):
			
			Vertex_1_pip_ext = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1],self.Inlet_position[2]-self.pipe_ext_r)
			
			Vertex_2_pip_ext = geompy.MakeVertex(self.Inlet_position[0]+self.pipe_ext_r,self.Inlet_position[1],self.Inlet_position[2])
			
			Vertex_3_pip_ext = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1],self.Inlet_position[2]+self.pipe_ext_r)
			
			Vertex_4_pip_ext = geompy.MakeVertex(self.Inlet_position[0]-self.pipe_ext_r,self.Inlet_position[1],self.Inlet_position[2])
			
			Vertex_1_pip_int = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1],self.Inlet_position[2]-self.pipe_int_r)
			
			Vertex_2_pip_int = geompy.MakeVertex(self.Inlet_position[0]+self.pipe_int_r,self.Inlet_position[1],self.Inlet_position[2])
			
			Vertex_3_pip_int = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1],self.Inlet_position[2]+self.pipe_int_r)
			
			Vertex_4_pip_int = geompy.MakeVertex(self.Inlet_position[0]-self.pipe_int_r,self.Inlet_position[1],self.Inlet_position[2])
			
			Vertex_Inlet_1 = geompy.MakeVertex(self.Inlet_position[0]+5.0,self.Inlet_position[1],self.Inlet_position[2]-5.0)
			
			Vertex_Inlet_2 = geompy.MakeVertex(self.Inlet_position[0]+5.0,self.Inlet_position[1],self.Inlet_position[2]+5.0)
			
			Vertex_Inlet_3 = geompy.MakeVertex(self.Inlet_position[0]-5.0,self.Inlet_position[1],self.Inlet_position[2]+5.0)
			
			Vertex_Inlet_4 = geompy.MakeVertex(self.Inlet_position[0]-5.0,self.Inlet_position[1],self.Inlet_position[2]-5.0)
		
		elif (self.Inlet_normal == [0,0,1] or self.Inlet_normal==[0,0,-1]): 
			
			Vertex_1_pip_ext = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1]-self.pipe_ext_r,self.Inlet_position[2])
			
			Vertex_2_pip_ext = geompy.MakeVertex(self.Inlet_position[0]-self.pipe_ext_r,self.Inlet_position[1],self.Inlet_position[2])
			
			Vertex_3_pip_ext = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1]+self.pipe_ext_r,self.Inlet_position[2])
			
			Vertex_4_pip_ext = geompy.MakeVertex(self.Inlet_position[0]+self.pipe_ext_r,self.Inlet_position[1],self.Inlet_position[2])
			
			Vertex_1_pip_int = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1]-self.pipe_int_r,self.Inlet_position[2])
			
			Vertex_2_pip_int = geompy.MakeVertex(self.Inlet_position[0]-self.pipe_int_r,self.Inlet_position[1],self.Inlet_position[2])
			
			Vertex_3_pip_int = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1]+self.pipe_int_r,self.Inlet_position[2])
			
			Vertex_4_pip_int = geompy.MakeVertex(self.Inlet_position[0]+self.pipe_int_r,self.Inlet_position[1],self.Inlet_position[2])
			
			Vertex_Inlet_1 = geompy.MakeVertex(self.Inlet_position[0]-5.0,self.Inlet_position[1]-5.0,self.Inlet_position[2])
			
			Vertex_Inlet_2 = geompy.MakeVertex(self.Inlet_position[0]-5.0,self.Inlet_position[1]+5.0,self.Inlet_position[2])
			
			Vertex_Inlet_3 = geompy.MakeVertex(self.Inlet_position[0]+5.0,self.Inlet_position[1]+5.0,self.Inlet_position[2])
			
			Vertex_Inlet_4 = geompy.MakeVertex(self.Inlet_position[0]+5.0,self.Inlet_position[1]-5.0,self.Inlet_position[2])
        
		Vertex_1_pip_ext = geompy.MakeRotation(Vertex_1_pip_ext, self.Vector_rotate[0], self.angle_rotate[0]*math.pi/180.0)
		Vertex_2_pip_ext = geompy.MakeRotation(Vertex_2_pip_ext, self.Vector_rotate[0], self.angle_rotate[0]*math.pi/180.0)
		Vertex_3_pip_ext = geompy.MakeRotation(Vertex_3_pip_ext, self.Vector_rotate[0], self.angle_rotate[0]*math.pi/180.0)
		Vertex_4_pip_ext = geompy.MakeRotation(Vertex_4_pip_ext, self.Vector_rotate[0], self.angle_rotate[0]*math.pi/180.0)
        
		Vertex_1_pip_int = geompy.MakeRotation(Vertex_1_pip_int, self.Vector_rotate[0], self.angle_rotate[0]*math.pi/180.0)
		Vertex_2_pip_int = geompy.MakeRotation(Vertex_2_pip_int, self.Vector_rotate[0], self.angle_rotate[0]*math.pi/180.0)
		Vertex_3_pip_int = geompy.MakeRotation(Vertex_3_pip_int, self.Vector_rotate[0], self.angle_rotate[0]*math.pi/180.0)
		Vertex_4_pip_int = geompy.MakeRotation(Vertex_4_pip_int, self.Vector_rotate[0], self.angle_rotate[0]*math.pi/180.0)
		
		if (self.Outlet_normal == [1,0,0] or self.Outlet_normal==[-1,0,0]):
            
			Vertex_1_pip_ext_bis = geompy.MakeVertex(self.Outlet_position[0],self.Outlet_position[1],self.Outlet_position[2]-self.pipe_ext_r)
				
			Vertex_2_pip_ext_bis = geompy.MakeVertex(self.Outlet_position[0],self.Outlet_position[1]-self.pipe_ext_r,self.Outlet_position[2])
			
			Vertex_3_pip_ext_bis = geompy.MakeVertex(self.Outlet_position[0],self.Outlet_position[1],self.Outlet_position[2]+self.pipe_ext_r)
			
			Vertex_4_pip_ext_bis = geompy.MakeVertex(self.Outlet_position[0],self.Outlet_position[1]+self.pipe_ext_r,self.Outlet_position[2])

			Vertex_1_pip_int_bis = geompy.MakeVertex(self.Outlet_position[0],self.Outlet_position[1],self.Outlet_position[2]-self.pipe_int_r)
				
			Vertex_2_pip_int_bis = geompy.MakeVertex(self.Outlet_position[0],self.Outlet_position[1]-self.pipe_int_r,self.Outlet_position[2])
			
			Vertex_3_pip_int_bis = geompy.MakeVertex(self.Outlet_position[0],self.Outlet_position[1],self.Outlet_position[2]+self.pipe_int_r)
			
			Vertex_4_pip_int_bis = geompy.MakeVertex(self.Outlet_position[0],self.Outlet_position[1]+self.pipe_int_r,self.Outlet_position[2])
			
			Vertex_Outlet_1 = geompy.MakeVertex(self.Outlet_position[0],self.Outlet_position[1]-5.0,self.Outlet_position[2]-5.0)

			Vertex_Outlet_2 = geompy.MakeVertex(self.Outlet_position[0],self.Outlet_position[1]-5.0,self.Outlet_position[2]+5.0)
			
			Vertex_Outlet_3 = geompy.MakeVertex(self.Outlet_position[0],self.Outlet_position[1]+5.0,self.Outlet_position[2]+5.0)
			
			Vertex_Outlet_4 = geompy.MakeVertex(self.Outlet_position[0],self.Outlet_position[1]+5.0,self.Outlet_position[2]-5.0) 

		
		elif (self.Outlet_normal == [0,1,0] or self.Outlet_normal==[0,-1,0]):
			
			Vertex_1_pip_ext_bis = geompy.MakeVertex(self.Outlet_position[0],self.Outlet_position[1],self.Outlet_position[2]-self.pipe_ext_r)
			
			Vertex_2_pip_ext_bis = geompy.MakeVertex(self.Outlet_position[0]+self.pipe_ext_r,self.Outlet_position[1],self.Outlet_position[2])
			
			Vertex_3_pip_ext_bis = geompy.MakeVertex(self.Outlet_position[0],self.Outlet_position[1],self.Outlet_position[2]+self.pipe_ext_r)
			
			Vertex_4_pip_ext_bis = geompy.MakeVertex(self.Outlet_position[0]-self.pipe_ext_r,self.Outlet_position[1],self.Outlet_position[2])
			
			Vertex_1_pip_int_bis = geompy.MakeVertex(self.Outlet_position[0],self.Outlet_position[1],self.Outlet_position[2]-self.pipe_int_r)
			
			Vertex_2_pip_int_bis = geompy.MakeVertex(self.Outlet_position[0]+self.pipe_int_r,self.Outlet_position[1],self.Outlet_position[2])
			
			Vertex_3_pip_int_bis = geompy.MakeVertex(self.Outlet_position[0],self.Outlet_position[1],self.Outlet_position[2]+self.pipe_int_r)
			
			Vertex_4_pip_int_bis = geompy.MakeVertex(self.Outlet_position[0]-self.pipe_int_r,self.Outlet_position[1],self.Outlet_position[2])
			
			Vertex_Outlet_1 = geompy.MakeVertex(self.Outlet_position[0]+5.0,self.Outlet_position[1],self.Outlet_position[2]-5.0)
			
			Vertex_Outlet_2 = geompy.MakeVertex(self.Outlet_position[0]+5.0,self.Outlet_position[1],self.Outlet_position[2]+5.0)
			
			Vertex_Outlet_3 = geompy.MakeVertex(self.Outlet_position[0]-5.0,self.Outlet_position[1],self.Outlet_position[2]+5.0)
			
			Vertex_Outlet_4 = geompy.MakeVertex(self.Outlet_position[0]-5.0,self.Outlet_position[1],self.Outlet_position[2]-5.0)
			
		
		elif (self.Outlet_normal == [0,0,1] or self.Outlet_normal==[0,0,-1]): 
			
			Vertex_1_pip_ext_bis = geompy.MakeVertex(self.Outlet_position[0],self.Outlet_position[1]-self.pipe_ext_r,self.Outlet_position[2])
			
			Vertex_2_pip_ext_bis = geompy.MakeVertex(self.Outlet_position[0]-self.pipe_ext_r,self.Outlet_position[1],self.Outlet_position[2])
			
			Vertex_3_pip_ext_bis = geompy.MakeVertex(self.Outlet_position[0],self.Outlet_position[1]+self.pipe_ext_r,self.Outlet_position[2])
			
			Vertex_4_pip_ext_bis = geompy.MakeVertex(self.Outlet_position[0]+self.pipe_ext_r,self.Outlet_position[1],self.Outlet_position[2])
			
			Vertex_1_pip_int_bis = geompy.MakeVertex(self.Outlet_position[0],self.Outlet_position[1]-self.pipe_int_r,self.Outlet_position[2])
			
			Vertex_2_pip_int_bis = geompy.MakeVertex(self.Outlet_position[0]-self.pipe_int_r,self.Outlet_position[1],self.Outlet_position[2])
			
			Vertex_3_pip_int_bis = geompy.MakeVertex(self.Outlet_position[0],self.Outlet_position[1]+self.pipe_int_r,self.Outlet_position[2])
			
			Vertex_4_pip_int_bis = geompy.MakeVertex(self.Outlet_position[0]+self.pipe_int_r,self.Outlet_position[1],self.Outlet_position[2])
			
			Vertex_Outlet_1 = geompy.MakeVertex(self.Outlet_position[0]-5.0,self.Outlet_position[1]-5.0,self.Outlet_position[2])
			
			Vertex_Outlet_2 = geompy.MakeVertex(self.Outlet_position[0]-5.0,self.Outlet_position[1]+5.0,self.Outlet_position[2])
			
			Vertex_Outlet_3 = geompy.MakeVertex(self.Outlet_position[0]+5.0,self.Outlet_position[1]+5.0,self.Outlet_position[2])
			
			Vertex_Outlet_4 = geompy.MakeVertex(self.Outlet_position[0]+5.0,self.Outlet_position[1]-5.0,self.Outlet_position[2])
			
		Vertex_1_pip_ext_bis = geompy.MakeRotation(Vertex_1_pip_ext_bis, self.Vector_rotate[1], self.angle_rotate[1]*math.pi/180.0)
		Vertex_2_pip_ext_bis = geompy.MakeRotation(Vertex_2_pip_ext_bis, self.Vector_rotate[1], self.angle_rotate[1]*math.pi/180.0)
		Vertex_3_pip_ext_bis = geompy.MakeRotation(Vertex_3_pip_ext_bis, self.Vector_rotate[1], self.angle_rotate[1]*math.pi/180.0)
		Vertex_4_pip_ext_bis = geompy.MakeRotation(Vertex_4_pip_ext_bis, self.Vector_rotate[1], self.angle_rotate[1]*math.pi/180.0)
		
		Vertex_1_pip_int_bis = geompy.MakeRotation(Vertex_1_pip_int_bis, self.Vector_rotate[1], self.angle_rotate[1]*math.pi/180.0)
		Vertex_2_pip_int_bis = geompy.MakeRotation(Vertex_2_pip_int_bis, self.Vector_rotate[1], self.angle_rotate[1]*math.pi/180.0)
		Vertex_3_pip_int_bis = geompy.MakeRotation(Vertex_3_pip_int_bis, self.Vector_rotate[1], self.angle_rotate[1]*math.pi/180.0)
		Vertex_4_pip_int_bis = geompy.MakeRotation(Vertex_4_pip_int_bis, self.Vector_rotate[1], self.angle_rotate[1]*math.pi/180.0)
		
		geompy.addToStudy(Vertex_1_pip_ext,'Vertex_1_pip_ext')
		geompy.addToStudy(Vertex_2_pip_ext,'Vertex_2_pip_ext')
		geompy.addToStudy(Vertex_3_pip_ext,'Vertex_3_pip_ext')
		geompy.addToStudy(Vertex_4_pip_ext,'Vertex_4_pip_ext')
		geompy.addToStudy(Vertex_1_pip_ext_bis,'Vertex_1_pip_ext_bis')
		geompy.addToStudy(Vertex_2_pip_ext_bis,'Vertex_2_pip_ext_bis')
		geompy.addToStudy(Vertex_3_pip_ext_bis,'Vertex_3_pip_ext_bis')
		geompy.addToStudy(Vertex_4_pip_ext_bis,'Vertex_4_pip_ext_bis')
		geompy.addToStudy(Vertex_1_pip_int,'Vertex_1_pip_int')
		geompy.addToStudy(Vertex_2_pip_int,'Vertex_2_pip_int')
		geompy.addToStudy(Vertex_3_pip_int,'Vertex_3_pip_int')
		geompy.addToStudy(Vertex_4_pip_int,'Vertex_4_pip_int')
		geompy.addToStudy(Vertex_1_pip_int_bis,'Vertex_1_pip_int_bis')
		geompy.addToStudy(Vertex_2_pip_int_bis,'Vertex_2_pip_int_bis')
		geompy.addToStudy(Vertex_3_pip_int_bis,'Vertex_3_pip_int_bis')
		geompy.addToStudy(Vertex_4_pip_int_bis,'Vertex_4_pip_int_bis')
		geompy.addToStudy(Vertex_Inlet_1,'Vertex_Inlet_1')
		geompy.addToStudy(Vertex_Inlet_2,'Vertex_Inlet_2')
		geompy.addToStudy(Vertex_Inlet_3,'Vertex_Inlet_3')
		geompy.addToStudy(Vertex_Inlet_4,'Vertex_Inlet_4')
		geompy.addToStudy(Vertex_Outlet_1,'Vertex_Outlet_1')
		geompy.addToStudy(Vertex_Outlet_1,'Vertex_Outlet_2')
		geompy.addToStudy(Vertex_Outlet_1,'Vertex_Outlet_3')
		geompy.addToStudy(Vertex_Outlet_1,'Vertex_Outlet_4')
		
		###Arc and lines creations
		Arc_1_pip_int = geompy.MakeArcCenter(self.Vertex_Center_In,Vertex_1_pip_int,Vertex_2_pip_int)
		Arc_2_pip_int = geompy.MakeArcCenter(self.Vertex_Center_In,Vertex_2_pip_int,Vertex_3_pip_int)
		Arc_3_pip_int = geompy.MakeArcCenter(self.Vertex_Center_In,Vertex_3_pip_int,Vertex_4_pip_int)
		Arc_4_pip_int = geompy.MakeArcCenter(self.Vertex_Center_In,Vertex_4_pip_int,Vertex_1_pip_int)
		
		Arc_1_pip_int_bis = geompy.MakeArcCenter(self.Vertex_Center_Out,Vertex_1_pip_int_bis,Vertex_2_pip_int_bis)
		Arc_2_pip_int_bis = geompy.MakeArcCenter(self.Vertex_Center_Out,Vertex_2_pip_int_bis,Vertex_3_pip_int_bis)
		Arc_3_pip_int_bis = geompy.MakeArcCenter(self.Vertex_Center_Out,Vertex_3_pip_int_bis,Vertex_4_pip_int_bis)
		Arc_4_pip_int_bis = geompy.MakeArcCenter(self.Vertex_Center_Out,Vertex_4_pip_int_bis,Vertex_1_pip_int_bis)
		
		Arc_1_pip_ext = geompy.MakeArcCenter(self.Vertex_Center_In,Vertex_1_pip_ext,Vertex_2_pip_ext)
		Arc_2_pip_ext = geompy.MakeArcCenter(self.Vertex_Center_In,Vertex_2_pip_ext,Vertex_3_pip_ext)
		Arc_3_pip_ext = geompy.MakeArcCenter(self.Vertex_Center_In,Vertex_3_pip_ext,Vertex_4_pip_ext)
		Arc_4_pip_ext = geompy.MakeArcCenter(self.Vertex_Center_In,Vertex_4_pip_ext,Vertex_1_pip_ext)
		
		Arc_1_pip_ext_bis = geompy.MakeArcCenter(self.Vertex_Center_Out,Vertex_1_pip_ext_bis,Vertex_2_pip_ext_bis)
		Arc_2_pip_ext_bis = geompy.MakeArcCenter(self.Vertex_Center_Out,Vertex_2_pip_ext_bis,Vertex_3_pip_ext_bis)
		Arc_3_pip_ext_bis = geompy.MakeArcCenter(self.Vertex_Center_Out,Vertex_3_pip_ext_bis,Vertex_4_pip_ext_bis)
		Arc_4_pip_ext_bis = geompy.MakeArcCenter(self.Vertex_Center_Out,Vertex_4_pip_ext_bis,Vertex_1_pip_ext_bis)
		
		Line_1_pip = geompy.MakeLineTwoPnt(Vertex_1_pip_int, Vertex_1_pip_ext)
		Line_2_pip = geompy.MakeLineTwoPnt(Vertex_2_pip_int, Vertex_2_pip_ext)
		Line_3_pip = geompy.MakeLineTwoPnt(Vertex_3_pip_int, Vertex_3_pip_ext)
		Line_4_pip = geompy.MakeLineTwoPnt(Vertex_4_pip_int, Vertex_4_pip_ext)
		
		Line_1_pip_bis = geompy.MakeLineTwoPnt(Vertex_1_pip_int_bis, Vertex_1_pip_ext_bis)
		Line_2_pip_bis = geompy.MakeLineTwoPnt(Vertex_2_pip_int_bis, Vertex_2_pip_ext_bis)
		Line_3_pip_bis = geompy.MakeLineTwoPnt(Vertex_3_pip_int_bis, Vertex_3_pip_ext_bis)
		Line_4_pip_bis = geompy.MakeLineTwoPnt(Vertex_4_pip_int_bis, Vertex_4_pip_ext_bis)
		
		Line_Inlet_1 = geompy.MakeLineTwoPnt(Vertex_Inlet_1,Vertex_Inlet_2)
		Line_Inlet_2 = geompy.MakeLineTwoPnt(Vertex_Inlet_2,Vertex_Inlet_3)
		Line_Inlet_3 = geompy.MakeLineTwoPnt(Vertex_Inlet_3,Vertex_Inlet_4)
		Line_Inlet_4 = geompy.MakeLineTwoPnt(Vertex_Inlet_4,Vertex_Inlet_1)
		
		Line_Outlet_1 = geompy.MakeLineTwoPnt(Vertex_Outlet_1,Vertex_Outlet_2)
		Line_Outlet_2 = geompy.MakeLineTwoPnt(Vertex_Outlet_2,Vertex_Outlet_3)
		Line_Outlet_3 = geompy.MakeLineTwoPnt(Vertex_Outlet_3,Vertex_Outlet_4)
		Line_Outlet_4 = geompy.MakeLineTwoPnt(Vertex_Outlet_4,Vertex_Outlet_1)
		
		Line_1D1_Steel =geompy.MakeFuseList([Line_1_pip,Line_2_pip,Line_3_pip,Line_4_pip,Line_1_pip_bis,Line_2_pip_bis,Line_3_pip_bis,Line_4_pip_bis],True,False)
		geompy.addToStudy(Line_1D1_Steel,'Line_1D1_Steel')
		
		Line_1D2_Steel =geompy.MakeFuseList([Arc_1_pip_ext,Arc_2_pip_ext,Arc_3_pip_ext,Arc_4_pip_ext,Arc_1_pip_ext_bis,Arc_2_pip_ext_bis,Arc_3_pip_ext_bis,Arc_4_pip_ext_bis,Arc_1_pip_int,Arc_2_pip_int,Arc_3_pip_int,Arc_4_pip_int,Arc_1_pip_int_bis,Arc_2_pip_int_bis,Arc_3_pip_int_bis,Arc_4_pip_int_bis],True,False)
		geompy.addToStudy(Line_1D1_Steel,'Line_1D1_Steel')
		self.Line_1D1 = Line_1D1_Steel
		self.Line_1D2 = Line_1D2_Steel
		
		geompy.addToStudy(Arc_1_pip_int,"Arc_1_pip_int")
		geompy.addToStudy(Arc_2_pip_int,"Arc_2_pip_int")
		geompy.addToStudy(Arc_3_pip_int,"Arc_3_pip_int")
		geompy.addToStudy(Arc_4_pip_int,"Arc_4_pip_int")
		geompy.addToStudy(Arc_1_pip_int_bis,"Arc_1_pip_int_bis")
		geompy.addToStudy(Arc_2_pip_int_bis,"Arc_2_pip_int_bis")
		geompy.addToStudy(Arc_3_pip_int_bis,"Arc_3_pip_int_bis")
		geompy.addToStudy(Arc_4_pip_int_bis,"Arc_4_pip_int_bis")
		geompy.addToStudy(Arc_1_pip_ext,"Arc_1_pip_ext")
		geompy.addToStudy(Arc_2_pip_ext,"Arc_2_pip_ext")
		geompy.addToStudy(Arc_3_pip_ext,"Arc_3_pip_ext")
		geompy.addToStudy(Arc_4_pip_ext,"Arc_4_pip_ext")
		geompy.addToStudy(Arc_1_pip_ext_bis,"Arc_1_pip_ext_bis")
		geompy.addToStudy(Arc_2_pip_ext_bis,"Arc_2_pip_ext_bis")
		geompy.addToStudy(Arc_3_pip_ext_bis,"Arc_3_pip_ext_bis")
		geompy.addToStudy(Arc_4_pip_ext_bis,"Arc_4_pip_ext_bis")
		geompy.addToStudy(Line_1_pip,"Line_1_pip")
		geompy.addToStudy(Line_2_pip,"Line_2_pip")
		geompy.addToStudy(Line_3_pip,"Line_3_pip")
		geompy.addToStudy(Line_4_pip,"Line_4_pip")
		geompy.addToStudy(Line_1_pip_bis,"Line_1_pip_bis")
		geompy.addToStudy(Line_2_pip_bis,"Line_2_pip_bis")
		geompy.addToStudy(Line_3_pip_bis,"Line_3_pip_bis")
		geompy.addToStudy(Line_4_pip_bis,"Line_4_pip_bis")
		geompy.addToStudy(Line_Inlet_1,"Line_Inlet_1")
		geompy.addToStudy(Line_Inlet_2,"Line_Inlet_2")
		geompy.addToStudy(Line_Inlet_3,"Line_Inlet_3")
		geompy.addToStudy(Line_Inlet_4,"Line_Inlet_4")
		geompy.addToStudy(Line_Outlet_1,"Line_Outlet_1")
		geompy.addToStudy(Line_Outlet_2,"Line_Outlet_2")
		geompy.addToStudy(Line_Outlet_3,"Line_Outlet_3")
		geompy.addToStudy(Line_Outlet_4,"Line_Outlet_4")
		
		#Face creation 
		
		Face_pipe1 = geompy.MakeFaceWires([Line_1_pip,Arc_1_pip_int,Line_2_pip,Arc_1_pip_ext],1)
		Face_pipe2 = geompy.MakeFaceWires([Line_2_pip,Arc_2_pip_int,Line_3_pip,Arc_2_pip_ext],1)
		Face_pipe3 = geompy.MakeFaceWires([Line_3_pip,Arc_3_pip_int,Line_4_pip,Arc_3_pip_ext],1)
		Face_pipe4 = geompy.MakeFaceWires([Line_4_pip,Arc_4_pip_int,Line_1_pip,Arc_4_pip_ext],1)
		
		geompy.addToStudy(Face_pipe1,"Face_pipe1")
		geompy.addToStudy(Face_pipe2,"Face_pipe2")
		geompy.addToStudy(Face_pipe3,"Face_pipe3")
		geompy.addToStudy(Face_pipe4,"Face_pipe4")
		
		Inlet_face = geompy.MakeFaceWires([Line_Inlet_1,Line_Inlet_2,Line_Inlet_3,Line_Inlet_4],1)
		geompy.addToStudy(Inlet_face,'Inlet_face')
		
		Outlet_face = geompy.MakeFaceWires([Line_Outlet_1,Line_Outlet_2,Line_Outlet_3,Line_Outlet_4],1)
		geompy.addToStudy(Inlet_face,'Inlet_face')
		
		#Circle and pipe creation for groups
		
		#Circle and pipe creation for groups
		Circle_pipe_int = geompy.MakeFuseList([Arc_1_pip_int,Arc_2_pip_int,Arc_3_pip_int,Arc_4_pip_int])
		
		Steel_int_face = geompy.MakePipe(Circle_pipe_int, self.Sketch)
		geompy.addToStudy(Steel_int_face,'Steel_int_face')
		
		Circle_pipe_ext = geompy.MakeFuseList([Arc_1_pip_ext,Arc_2_pip_ext,Arc_3_pip_ext,Arc_4_pip_ext])
		Steel_ext_face = geompy.MakePipe(Circle_pipe_ext, self.Sketch)
		
		#Pipe creation
		Fuse_Steel = geompy.MakeFuseList([Face_pipe1, Face_pipe2, Face_pipe3, Face_pipe4], True, False)
		geompy.addToStudy(Fuse_Steel,'Fuse_Steel')
		Steel = geompy.MakePipe(Fuse_Steel, self.Sketch)
		geompy.addToStudy(Steel,"Steel")
		self.Geom = Steel
		
		#Group creation 
		Temp = geompy.GetInPlace(Steel,self.Line_1D1,True)
		Subshape1 = geompy.SubShapeAll(Temp,geompy.ShapeType['EDGE'])
		Group_Line_1D1 = geompy.CreateGroup(Steel, geompy.ShapeType['EDGE'])
		geompy.UnionList(Group_Line_1D1,Subshape1)
		geompy.addToStudyInFather(Steel,Group_Line_1D1, 'Line_1D1')
		self.Line_1D1 = Group_Line_1D1
		
		Temp = geompy.GetInPlace(Steel,self.Line_1D2,True)
		Subshape1 = geompy.SubShapeAll(Temp,geompy.ShapeType['EDGE'])
		Group_Line_1D2 = geompy.CreateGroup(Steel, geompy.ShapeType['EDGE'])
		geompy.UnionList(Group_Line_1D2,Subshape1)
		geompy.addToStudyInFather(Steel,Group_Line_1D2, 'Line_1D2')
		self.Line_1D2 = Group_Line_1D2
		
		self.Geom = Steel
		
		Temp = geompy.GetInPlace(Steel,Steel_ext_face,True)
		Subshape1 = geompy.SubShapeAll(Temp,geompy.ShapeType['FACE'])
		Group_Steel_ext_face = geompy.CreateGroup(Steel, geompy.ShapeType['FACE'])
		geompy.UnionList(Group_Steel_ext_face,Subshape1)
		geompy.addToStudyInFather(Steel,Group_Steel_ext_face, 'Steel_ext_face')
		self.Group.append(Group(group=Group_Steel_ext_face,name=self.Name+'_Steel_ext_face',type="FACE"))
		self.Group.append(Group(group=Group_Steel_ext_face,name='Steel_ext_face',type="FACE"))
		
		Temp = geompy.GetInPlace(Steel,Steel_int_face,True)
		Subshape1 = geompy.SubShapeAll(Temp,geompy.ShapeType['FACE'])
		Group_Steel_int_face = geompy.CreateGroup(Steel, geompy.ShapeType['FACE'])
		geompy.UnionList(Group_Steel_int_face,Subshape1)
		geompy.addToStudyInFather(Steel,Group_Steel_int_face, 'Steel_int_face')
		self.Group.append(Group(group=Group_Steel_int_face,name=self.Name+'_Steel_int_face',type="FACE"))
		self.Group.append(Group(group=Group_Steel_int_face,name='Steel_int_face',type="FACE"))
		
		Temp = geompy.GetInPlace(Steel,Inlet_face,True)
		Subshape1 = geompy.SubShapeAll(Temp,geompy.ShapeType['FACE'])
		Group_Inlet_face = geompy.CreateGroup(Steel, geompy.ShapeType['FACE'])
		geompy.UnionList(Group_Inlet_face,Subshape1)
		geompy.addToStudyInFather(Steel,Group_Inlet_face, 'Inlet_face')
		self.Group.append(Group(group=Group_Inlet_face,name=self.Name+'_Inlet_face',type="FACE"))
		self.Group.append(Group(group=Group_Inlet_face,name='Inlet_face',type="FACE"))
		
		
		Temp = geompy.GetInPlace(Steel,Outlet_face,True)
		Subshape1 = geompy.SubShapeAll(Temp,geompy.ShapeType['FACE'])
		Group_Outlet_face = geompy.CreateGroup(Steel, geompy.ShapeType['FACE'])
		geompy.UnionList(Group_Outlet_face,Subshape1)
		geompy.addToStudyInFather(Steel,Group_Outlet_face, 'Outlet_face')
		self.Group.append(Group(group=Group_Outlet_face,name=self.Name+'_Outlet_face',type="FACE"))
		self.Group.append(Group(group=Group_Outlet_face,name='Outlet_face',type="FACE"))
		
	def Generate_Mesh(self) :
		Generate_Mesh(self)
		
	def set_mesh_group_from_geom(self):        
		set_mesh_group_from_geom(self)
		
	def set_mesh_parameter(self,
							n_cells_thick,
							n_cells_larg,
							cells_size_long):
		
		self.n_cells_thick = n_cells_thick
		self.n_cells_larg = n_cells_larg
		self.cells_size_long =cells_size_long
		
	def export_Mesh(self,dumpPath=None):
		if dumpPath != None :
			self.dumpPath = dumpPath
		filename=os.path.join(self.dumpPath,
								self.Name+'.med')
		try:
			os.makedirs(self.dumpPath)
		except:
			pass
		try :
			self.mesh.ExportMED(filename,
								auto_groups=0,
								version=41,
								overwrite=1,
								meshPart=None,
								autoDimension=1)
			print('mesh created : %s'%(filename))
			return filename
		except:
			print('ExportMED() failed. Invalid file name?')
			return None
		
class Internal_fluid() :
	def __init__(self,name,geompy,smesh) :
		self.Name = name
		self.Parent_object = None
		self.smesh= smesh
		self.geompy = geompy
		self.Geom = None
		self.mesh = None
		self.Group = []
		self.Line_1D1 = None
		self.Line_1D2 = None
		self.Line_1D3 = None
		self.diameter = None
		self.L = None
		self.W = None
		self.Outlet_normal = None
		self.Inlet_position = None
		self.Outlet_position = None
		self.Length = None
		self.Vertex_Center_In= None
		self.Vertex_Center_Out = None
		self.Vector_rotate = None
		self.angle_rotate = None
		self.c_int_size = None
		self.pipe_int_r = None
		self.Sketch = None
		self.n_cells_thick = 2
		self.n_cells_larg = 5
		self.cells_size_long = 0.2
		self.dumpPath = None
		
		
	def Generate_straigth_pipe(self) :
		geompy=self.geompy
		
		if (self.Outlet_normal == [1,0,0] or self.Outlet_normal==[-1,0,0]):
			Vertex_f1_int = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1]-self.c_int_size/2,self.Inlet_position[2]-self.c_int_size/2)

			Vertex_f2_int = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1]-self.c_int_size/2,self.Inlet_position[2]+self.c_int_size/2)
			
			Vertex_f3_int = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1]+self.c_int_size/2,self.Inlet_position[2]+self.c_int_size/2)
			
			Vertex_f4_int = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1]+self.c_int_size/2,self.Inlet_position[2]-self.c_int_size/2)
			
			Vertex_1_pip_int = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1],self.Inlet_position[2]-self.pipe_int_r)
			
			Vertex_2_pip_int = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1]-self.pipe_int_r,self.Inlet_position[2])
			
			Vertex_3_pip_int = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1],self.Inlet_position[2]+self.pipe_int_r)
			
			Vertex_4_pip_int = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1]+self.pipe_int_r,self.Inlet_position[2])
			
			Vertex_Inlet_1 = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1]-5.0,self.Inlet_position[2]-5.0)

			Vertex_Inlet_2 = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1]-5.0,self.Inlet_position[2]+5.0)
			
			Vertex_Inlet_3 = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1]+5.0,self.Inlet_position[2]+5.0)
			
			Vertex_Inlet_4 = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1]+5.0,self.Inlet_position[2]-5.0) 
			
		elif (self.Outlet_normal == [0,1,0] or self.Outlet_normal==[0,1,0]):
			
			Vertex_f1_int = geompy.MakeVertex(self.Inlet_position[0]+self.c_int_size/2,self.Inlet_position[1],self.Inlet_position[2]-self.c_int_size/2)
			
			Vertex_f2_int = geompy.MakeVertex(self.Inlet_position[0]+self.c_int_size/2,self.Inlet_position[1],self.Inlet_position[2]+self.c_int_size/2)
			
			Vertex_f3_int = geompy.MakeVertex(self.Inlet_position[0]-self.c_int_size/2,self.Inlet_position[1],self.Inlet_position[2]+self.c_int_size/2)
			
			Vertex_f4_int = geompy.MakeVertex(self.Inlet_position[0]-self.c_int_size/2,self.Inlet_position[1],self.Inlet_position[2]-self.c_int_size/2)
			
			Vertex_1_pip_int = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1],self.Inlet_position[2]-self.pipe_int_r)
			
			Vertex_2_pip_int = geompy.MakeVertex(self.Inlet_position[0]+self.pipe_int_r,self.Inlet_position[1],self.Inlet_position[2])
			
			Vertex_3_pip_int = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1],self.Inlet_position[2]+self.pipe_int_r)
			
			Vertex_4_pip_int = geompy.MakeVertex(self.Inlet_position[0]-self.pipe_int_r,self.Inlet_position[1],self.Inlet_position[2])
			
			Vertex_Inlet_1 = geompy.MakeVertex(self.Inlet_position[0]+5.0,self.Inlet_position[1],self.Inlet_position[2]-5.0)
			
			Vertex_Inlet_2 = geompy.MakeVertex(self.Inlet_position[0]+5.0,self.Inlet_position[1],self.Inlet_position[2]+5.0)
			
			Vertex_Inlet_3 = geompy.MakeVertex(self.Inlet_position[0]-5.0,self.Inlet_position[1],self.Inlet_position[2]+5.0)
			
			Vertex_Inlet_4 = geompy.MakeVertex(self.Inlet_position[0]-5.0,self.Inlet_position[1],self.Inlet_position[2]-5.0)
			
		elif (self.Outlet_normal == [0,0,1] or self.Outlet_normal==[0,0,-1]): 
			
			Vertex_f1_int = geompy.MakeVertex(self.Inlet_position[0]-self.c_int_size/2,self.Inlet_position[1]-self.c_int_size/2,self.Inlet_position[2])
			
			Vertex_f2_int = geompy.MakeVertex(self.Inlet_position[0]-self.c_int_size/2,self.Inlet_position[1]+self.c_int_size/2,self.Inlet_position[2])
			
			Vertex_f3_int = geompy.MakeVertex(self.Inlet_position[0]+self.c_int_size/2,self.Inlet_position[1]+self.c_int_size/2,self.Inlet_position[2])
			
			Vertex_f4_int = geompy.MakeVertex(self.Inlet_position[0]+self.c_int_size/2,self.Inlet_position[1]-self.c_int_size/2,self.Inlet_position[2])
			
			Vertex_1_pip_int = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1]-self.pipe_int_r,self.Inlet_position[2])
			
			Vertex_2_pip_int = geompy.MakeVertex(self.Inlet_position[0]-self.pipe_int_r,self.Inlet_position[1],self.Inlet_position[2])
			
			Vertex_3_pip_int = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1]+self.pipe_int_r,self.Inlet_position[2])
			
			Vertex_4_pip_int = geompy.MakeVertex(self.Inlet_position[0]+self.pipe_int_r,self.Inlet_position[1],self.Inlet_position[2])
			
			Vertex_Inlet_1 = geompy.MakeVertex(self.Inlet_position[0]-5.0,self.Inlet_position[1]-5.0,self.Inlet_position[2])
			
			Vertex_Inlet_2 = geompy.MakeVertex(self.Inlet_position[0]-5.0,self.Inlet_position[1]+5.0,self.Inlet_position[2])
			
			Vertex_Inlet_3 = geompy.MakeVertex(self.Inlet_position[0]+5.0,self.Inlet_position[1]+5.0,self.Inlet_position[2])
			
			Vertex_Inlet_4 = geompy.MakeVertex(self.Inlet_position[0]+5.0,self.Inlet_position[1]-5.0,self.Inlet_position[2])
			
		Vertex_1_pip_int = geompy.MakeRotation(Vertex_1_pip_int, self.Vector_rotate, self.angle_rotate*math.pi/180.0)
		Vertex_2_pip_int = geompy.MakeRotation(Vertex_2_pip_int, self.Vector_rotate, self.angle_rotate*math.pi/180.0)
		Vertex_3_pip_int = geompy.MakeRotation(Vertex_3_pip_int, self.Vector_rotate, self.angle_rotate*math.pi/180.0)
		Vertex_4_pip_int = geompy.MakeRotation(Vertex_4_pip_int, self.Vector_rotate, self.angle_rotate*math.pi/180.0)
		
		Vertex_1_pip_int_bis = geompy.MakeTranslationTwoPoints(Vertex_1_pip_int,self.Vertex_Center_In,self.Vertex_Center_Out)
		Vertex_2_pip_int_bis = geompy.MakeTranslationTwoPoints(Vertex_2_pip_int,self.Vertex_Center_In,self.Vertex_Center_Out)
		Vertex_3_pip_int_bis = geompy.MakeTranslationTwoPoints(Vertex_3_pip_int,self.Vertex_Center_In,self.Vertex_Center_Out)
		Vertex_4_pip_int_bis = geompy.MakeTranslationTwoPoints(Vertex_4_pip_int,self.Vertex_Center_In,self.Vertex_Center_Out)
		
		Vertex_f1_int_bis = geompy.MakeTranslationTwoPoints(Vertex_f1_int,self.Vertex_Center_In,self.Vertex_Center_Out)
		Vertex_f2_int_bis = geompy.MakeTranslationTwoPoints(Vertex_f2_int,self.Vertex_Center_In,self.Vertex_Center_Out)
		Vertex_f3_int_bis = geompy.MakeTranslationTwoPoints(Vertex_f3_int,self.Vertex_Center_In,self.Vertex_Center_Out)
		Vertex_f4_int_bis = geompy.MakeTranslationTwoPoints(Vertex_f4_int,self.Vertex_Center_In,self.Vertex_Center_Out)
		
		geompy.addToStudy(Vertex_f1_int,'Vertex_f1_int')
		geompy.addToStudy(Vertex_f2_int,'Vertex_f2_int')
		geompy.addToStudy(Vertex_f3_int,'Vertex_f3_int')
		geompy.addToStudy(Vertex_f4_int,'Vertex_f4_int') 
		geompy.addToStudy(Vertex_f1_int_bis,'Vertex_f1_int_bis')
		geompy.addToStudy(Vertex_f2_int_bis,'Vertex_f2_int_bis')
		geompy.addToStudy(Vertex_f3_int_bis,'Vertex_f3_int_bis')
		geompy.addToStudy(Vertex_f4_int_bis,'Vertex_f4_int_bis')
		geompy.addToStudy(Vertex_1_pip_int,'Vertex_1_pip_int')
		geompy.addToStudy(Vertex_2_pip_int,'Vertex_2_pip_int')
		geompy.addToStudy(Vertex_3_pip_int,'Vertex_3_pip_int')
		geompy.addToStudy(Vertex_4_pip_int,'Vertex_4_pip_int')
		geompy.addToStudy(Vertex_1_pip_int_bis,'Vertex_1_pip_int_bis')
		geompy.addToStudy(Vertex_2_pip_int_bis,'Vertex_2_pip_int_bis')
		geompy.addToStudy(Vertex_3_pip_int_bis,'Vertex_3_pip_int_bis')
		geompy.addToStudy(Vertex_4_pip_int_bis,'Vertex_4_pip_int_bis')
		geompy.addToStudy(Vertex_Inlet_1,'Vertex_Inlet_1')
		geompy.addToStudy(Vertex_Inlet_2,'Vertex_Inlet_2')
		geompy.addToStudy(Vertex_Inlet_3,'Vertex_Inlet_3')
		geompy.addToStudy(Vertex_Inlet_4,'Vertex_Inlet_4')
		
		###Arc and lines creations
		
		Arc_1_pip_int = geompy.MakeArcCenter(self.Vertex_Center_In,Vertex_1_pip_int,Vertex_2_pip_int)
		Arc_2_pip_int = geompy.MakeArcCenter(self.Vertex_Center_In,Vertex_2_pip_int,Vertex_3_pip_int)
		Arc_3_pip_int = geompy.MakeArcCenter(self.Vertex_Center_In,Vertex_3_pip_int,Vertex_4_pip_int)
		Arc_4_pip_int = geompy.MakeArcCenter(self.Vertex_Center_In,Vertex_4_pip_int,Vertex_1_pip_int)
		
		Arc_1_pip_int_bis = geompy.MakeArcCenter(self.Vertex_Center_Out,Vertex_1_pip_int_bis,Vertex_2_pip_int_bis)
		Arc_2_pip_int_bis = geompy.MakeArcCenter(self.Vertex_Center_Out,Vertex_2_pip_int_bis,Vertex_3_pip_int_bis)
		Arc_3_pip_int_bis = geompy.MakeArcCenter(self.Vertex_Center_Out,Vertex_3_pip_int_bis,Vertex_4_pip_int_bis)
		Arc_4_pip_int_bis = geompy.MakeArcCenter(self.Vertex_Center_Out,Vertex_4_pip_int_bis,Vertex_1_pip_int_bis)
		
		Line_f1_int = geompy.MakeLineTwoPnt(Vertex_f1_int, Vertex_f2_int)
		Line_f2_int = geompy.MakeLineTwoPnt(Vertex_f2_int, Vertex_f3_int)
		Line_f3_int = geompy.MakeLineTwoPnt(Vertex_f3_int, Vertex_f4_int)
		Line_f4_int = geompy.MakeLineTwoPnt(Vertex_f4_int, Vertex_f1_int)
		
		Line_f1_int_bis = geompy.MakeLineTwoPnt(Vertex_f1_int_bis, Vertex_f2_int_bis)
		Line_f2_int_bis = geompy.MakeLineTwoPnt(Vertex_f2_int_bis, Vertex_f3_int_bis)
		Line_f3_int_bis = geompy.MakeLineTwoPnt(Vertex_f3_int_bis, Vertex_f4_int_bis)
		Line_f4_int_bis = geompy.MakeLineTwoPnt(Vertex_f4_int_bis, Vertex_f1_int_bis)
		
		Line_diag_int1 = geompy.MakeLineTwoPnt(Vertex_f1_int, Vertex_1_pip_int)
		Line_diag_int2 = geompy.MakeLineTwoPnt(Vertex_f2_int, Vertex_2_pip_int)
		Line_diag_int3 = geompy.MakeLineTwoPnt(Vertex_f3_int, Vertex_3_pip_int)
		Line_diag_int4 = geompy.MakeLineTwoPnt(Vertex_f4_int, Vertex_4_pip_int)
		
		Line_diag_int1_bis = geompy.MakeLineTwoPnt(Vertex_f1_int_bis, Vertex_1_pip_int_bis)
		Line_diag_int2_bis = geompy.MakeLineTwoPnt(Vertex_f2_int_bis, Vertex_2_pip_int_bis)
		Line_diag_int3_bis = geompy.MakeLineTwoPnt(Vertex_f3_int_bis, Vertex_3_pip_int_bis)
		Line_diag_int4_bis = geompy.MakeLineTwoPnt(Vertex_f4_int_bis, Vertex_4_pip_int_bis)
		
		Line_Inlet_1 = geompy.MakeLineTwoPnt(Vertex_Inlet_1,Vertex_Inlet_2)
		Line_Inlet_2 = geompy.MakeLineTwoPnt(Vertex_Inlet_2,Vertex_Inlet_3)
		Line_Inlet_3 = geompy.MakeLineTwoPnt(Vertex_Inlet_3,Vertex_Inlet_4)
		Line_Inlet_4 = geompy.MakeLineTwoPnt(Vertex_Inlet_4,Vertex_Inlet_1)
		
		geompy.addToStudy(Arc_1_pip_int,"Arc_1_pip_int")
		geompy.addToStudy(Arc_2_pip_int,"Arc_2_pip_int")
		geompy.addToStudy(Arc_3_pip_int,"Arc_3_pip_int")
		geompy.addToStudy(Arc_4_pip_int,"Arc_4_pip_int")
		geompy.addToStudy(Arc_1_pip_int_bis,"Arc_1_pip_int_bis")
		geompy.addToStudy(Arc_2_pip_int_bis,"Arc_2_pip_int_bis")
		geompy.addToStudy(Arc_3_pip_int_bis,"Arc_3_pip_int_bis")
		geompy.addToStudy(Arc_4_pip_int_bis,"Arc_4_pip_int_bis")
		geompy.addToStudy(Line_f1_int,"Line_f1_int")
		geompy.addToStudy(Line_f2_int,"Line_f2_int")
		geompy.addToStudy(Line_f3_int,"Line_f3_int")
		geompy.addToStudy(Line_f4_int,"Line_f4_int")
		geompy.addToStudy(Line_f1_int_bis,"Line_f1_int_bis")
		geompy.addToStudy(Line_f2_int_bis,"Line_f2_int_bis")
		geompy.addToStudy(Line_f3_int_bis,"Line_f3_int_bis")
		geompy.addToStudy(Line_f4_int_bis,"Line_f4_int_bis")
		geompy.addToStudy(Line_diag_int1,"Line_diag_int1")
		geompy.addToStudy(Line_diag_int2,"Line_diag_int2")
		geompy.addToStudy(Line_diag_int3,"Line_diag_int3")
		geompy.addToStudy(Line_diag_int4,"Line_diag_int4")
		geompy.addToStudy(Line_diag_int1_bis,"Line_diag_int1_bis")
		geompy.addToStudy(Line_diag_int2_bis,"Line_diag_int2_bis")
		geompy.addToStudy(Line_diag_int3_bis,"Line_diag_int3_bis")
		geompy.addToStudy(Line_diag_int4_bis,"Line_diag_int4_bis")
		geompy.addToStudy(Line_Inlet_1,'Line_Inlet_1')
		geompy.addToStudy(Line_Inlet_2,'Line_Inlet_2')
		geompy.addToStudy(Line_Inlet_3,'Line_Inlet_3')
		geompy.addToStudy(Line_Inlet_4,'Line_Inlet_4')
		
		Line_1D1_int =geompy.MakeFuseList([Line_diag_int1,Line_diag_int2,Line_diag_int3,Line_diag_int4,Line_diag_int1_bis,Line_diag_int2_bis,Line_diag_int3_bis,Line_diag_int4_bis],True,False)
		geompy.addToStudy(Line_1D1_int,'Line_1D1_int')
		
		Line_1D2_int =geompy.MakeFuseList([Arc_1_pip_int,Arc_2_pip_int,Arc_3_pip_int,Arc_4_pip_int,Arc_1_pip_int_bis,Arc_2_pip_int_bis,Arc_3_pip_int_bis,Arc_4_pip_int_bis,Line_f1_int,Line_f2_int,Line_f3_int,Line_f4_int,Line_f1_int_bis,Line_f2_int_bis,Line_f3_int_bis,Line_f4_int_bis],True,False)
		geompy.addToStudy(Line_1D2_int,'Line_1D2_int')
		
		self.Line_1D1 = Line_1D1_int
		self.Line_1D2 = Line_1D2_int
		
		###Face creation 
		Face_int_c1 = geompy.MakeFaceWires([Line_f1_int,Line_f2_int,Line_f3_int,Line_f4_int],1)
		geompy.addToStudy(Face_int_c1,"Face_int_c1")
		
		Face_int1 = geompy.MakeFaceWires([Line_diag_int1,Arc_1_pip_int,Line_diag_int2,Line_f1_int],1)
		Face_int2 = geompy.MakeFaceWires([Line_diag_int2,Arc_2_pip_int,Line_diag_int3,Line_f2_int],1)
		Face_int3 = geompy.MakeFaceWires([Line_diag_int3,Arc_3_pip_int,Line_diag_int4,Line_f3_int],1)
		Face_int4 = geompy.MakeFaceWires([Line_diag_int4,Arc_4_pip_int,Line_diag_int1,Line_f4_int],1)
		
		geompy.addToStudy(Face_int1,"Face_int1")
		geompy.addToStudy(Face_int2,"Face_int2")
		geompy.addToStudy(Face_int3,"Face_int3")
		geompy.addToStudy(Face_int4,"Face_int4")
		
		#Pipe creation
		Fuse_int = geompy.MakeFuseList([Face_int1, Face_int2, Face_int3, Face_int4,Face_int_c1], True, False)
		geompy.addToStudy(Fuse_int,'Fuse_int')
		Internal_fluid = geompy.MakePipe(Fuse_int, self.Sketch)
		geompy.addToStudy(Internal_fluid,"Internal_fluid")
		
		self.Geom = Internal_fluid
		
		#Circle and pipe creation for groups
		Circle_pipe_int = geompy.MakeFuseList([Arc_1_pip_int,Arc_2_pip_int,Arc_3_pip_int,Arc_4_pip_int])
		
		Steel_int_face = geompy.MakePipe(Circle_pipe_int, self.Sketch)
		geompy.addToStudy(Steel_int_face,'Steel_int_face')
		
		Inlet_face = geompy.MakeFaceWires([Line_Inlet_1,Line_Inlet_2,Line_Inlet_3,Line_Inlet_4],1)
		geompy.addToStudy(Inlet_face,'Inlet_face')
		
		Outlet_face = geompy.MakeTranslationTwoPoints(Inlet_face,self.Vertex_Center_In,self.Vertex_Center_Out)
		geompy.addToStudy(Outlet_face,'Outlet_face')
		
		#Group creation
		
		Temp = geompy.GetInPlace(Internal_fluid,self.Line_1D1,True)
		Subshape1 = geompy.SubShapeAll(Temp,geompy.ShapeType['EDGE'])
		Group_Line_1D1 = geompy.CreateGroup(Internal_fluid, geompy.ShapeType['EDGE'])
		geompy.UnionList(Group_Line_1D1,Subshape1)
		geompy.addToStudyInFather(Internal_fluid,Group_Line_1D1, 'Line_1D1')
		self.Line_1D1 = Group_Line_1D1
		
		Temp = geompy.GetInPlace(Internal_fluid,self.Line_1D2,True)
		Subshape1 = geompy.SubShapeAll(Temp,geompy.ShapeType['EDGE'])
		Group_Line_1D2 = geompy.CreateGroup(Internal_fluid, geompy.ShapeType['EDGE'])
		geompy.UnionList(Group_Line_1D2,Subshape1)
		geompy.addToStudyInFather(Internal_fluid,Group_Line_1D2, 'Line_1D2')
		self.Line_1D2 = Group_Line_1D2
		
		self.Geom = Internal_fluid
		
		
		
		Temp = geompy.GetInPlace(Internal_fluid,Steel_int_face,True)
		Subshape1 = geompy.SubShapeAll(Temp,geompy.ShapeType['FACE'])
		Group_Steel_int_face = geompy.CreateGroup(Internal_fluid, geompy.ShapeType['FACE'])
		geompy.UnionList(Group_Steel_int_face,Subshape1)
		geompy.addToStudyInFather(Internal_fluid,Group_Steel_int_face, 'Steel_int_face')
		self.Group.append(Group(group=Group_Steel_int_face,name=self.Name+'_Steel_int_face',type="FACE"))
		self.Group.append(Group(group=Group_Steel_int_face,name='Steel_int_face',type="FACE"))
		
		Temp = geompy.GetInPlace(Internal_fluid,Inlet_face,True)
		Subshape1 = geompy.SubShapeAll(Temp,geompy.ShapeType['FACE'])
		Group_Inlet_face = geompy.CreateGroup(Internal_fluid, geompy.ShapeType['FACE'])
		geompy.UnionList(Group_Inlet_face,Subshape1)
		geompy.addToStudyInFather(Internal_fluid,Group_Inlet_face, 'Inlet_face')
		
		self.Group.append(Group(group=Group_Inlet_face,name=self.Name+'_Inlet_face',type="FACE"))
		self.Group.append(Group(group=Group_Inlet_face,name='Inlet_face',type="FACE"))
		
		Temp = geompy.GetInPlace(Internal_fluid,Outlet_face,True)
		Subshape1 = geompy.SubShapeAll(Temp,geompy.ShapeType['FACE'])
		Group_Outlet_face = geompy.CreateGroup(Internal_fluid, geompy.ShapeType['FACE'])
		geompy.UnionList(Group_Outlet_face,Subshape1)
		geompy.addToStudyInFather(Internal_fluid,Group_Outlet_face, 'Outlet_face')
		self.Group.append(Group(group=Group_Outlet_face,name=self.Name+'_Outlet_face',type="FACE"))
		self.Group.append(Group(group=Group_Outlet_face,name='Outlet_face',type="FACE"))
		
	def Generate_elbow(self) :
		geompy=self.geompy
		if (self.Inlet_normal == [1,0,0] or self.Inlet_normal==[-1,0,0]):
			Vertex_f1_int = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1]-self.c_int_size/2,self.Inlet_position[2]-self.c_int_size/2)

			Vertex_f2_int = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1]-self.c_int_size/2,self.Inlet_position[2]+self.c_int_size/2)
			
			Vertex_f3_int = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1]+self.c_int_size/2,self.Inlet_position[2]+self.c_int_size/2)
			
			Vertex_f4_int = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1]+self.c_int_size/2,self.Inlet_position[2]-self.c_int_size/2)

			Vertex_1_pip_int = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1],self.Inlet_position[2]-self.pipe_int_r)
				
			Vertex_2_pip_int = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1]-self.pipe_int_r,self.Inlet_position[2])
			
			Vertex_3_pip_int = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1],self.Inlet_position[2]+self.pipe_int_r)
			
			Vertex_4_pip_int = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1]+self.pipe_int_r,self.Inlet_position[2])
			
			Vertex_Inlet_1 = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1]-5.0,self.Inlet_position[2]-5.0)

			Vertex_Inlet_2 = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1]-5.0,self.Inlet_position[2]+5.0)
			
			Vertex_Inlet_3 = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1]+5.0,self.Inlet_position[2]+5.0)
			
			Vertex_Inlet_4 = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1]+5.0,self.Inlet_position[2]-5.0) 
		
		elif (self.Inlet_normal == [0,1,0] or self.Inlet_normal==[0,1,0]):
			
			Vertex_f1_int = geompy.MakeVertex(self.Inlet_position[0]+self.c_int_size/2,self.Inlet_position[1],self.Inlet_position[2]-self.c_int_size/2)
			
			Vertex_f2_int = geompy.MakeVertex(self.Inlet_position[0]+self.c_int_size/2,self.Inlet_position[1],self.Inlet_position[2]+self.c_int_size/2)
			
			Vertex_f3_int = geompy.MakeVertex(self.Inlet_position[0]-self.c_int_size/2,self.Inlet_position[1],self.Inlet_position[2]+self.c_int_size/2)
			
			Vertex_f4_int = geompy.MakeVertex(self.Inlet_position[0]-self.c_int_size/2,self.Inlet_position[1],self.Inlet_position[2]-self.c_int_size/2)
			
			Vertex_1_pip_int = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1],self.Inlet_position[2]-self.pipe_int_r)
			
			Vertex_2_pip_int = geompy.MakeVertex(self.Inlet_position[0]+self.pipe_int_r,self.Inlet_position[1],self.Inlet_position[2])
			
			Vertex_3_pip_int = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1],self.Inlet_position[2]+self.pipe_int_r)
			
			Vertex_4_pip_int = geompy.MakeVertex(self.Inlet_position[0]-self.pipe_int_r,self.Inlet_position[1],self.Inlet_position[2])
			
			Vertex_Inlet_1 = geompy.MakeVertex(self.Inlet_position[0]+5.0,self.Inlet_position[1],self.Inlet_position[2]-5.0)
			
			Vertex_Inlet_2 = geompy.MakeVertex(self.Inlet_position[0]+5.0,self.Inlet_position[1],self.Inlet_position[2]+5.0)
			
			Vertex_Inlet_3 = geompy.MakeVertex(self.Inlet_position[0]-5.0,self.Inlet_position[1],self.Inlet_position[2]+5.0)
			
			Vertex_Inlet_4 = geompy.MakeVertex(self.Inlet_position[0]-5.0,self.Inlet_position[1],self.Inlet_position[2]-5.0)
		
		elif (self.Inlet_normal == [0,0,1] or self.Inlet_normal==[0,0,-1]): 
			
			Vertex_f1_int = geompy.MakeVertex(self.Inlet_position[0]-self.c_int_size/2,self.Inlet_position[1]-self.c_int_size/2,self.Inlet_position[2])
			
			Vertex_f2_int = geompy.MakeVertex(self.Inlet_position[0]-self.c_int_size/2,self.Inlet_position[1]+self.c_int_size/2,self.Inlet_position[2])
			
			Vertex_f3_int = geompy.MakeVertex(self.Inlet_position[0]+self.c_int_size/2,self.Inlet_position[1]+self.c_int_size/2,self.Inlet_position[2])
			
			Vertex_f4_int = geompy.MakeVertex(self.Inlet_position[0]+self.c_int_size/2,self.Inlet_position[1]-self.c_int_size/2,self.Inlet_position[2])
			
			Vertex_1_pip_int = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1]-self.pipe_int_r,self.Inlet_position[2])
			
			Vertex_2_pip_int = geompy.MakeVertex(self.Inlet_position[0]-self.pipe_int_r,self.Inlet_position[1],self.Inlet_position[2])
			
			Vertex_3_pip_int = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1]+self.pipe_int_r,self.Inlet_position[2])
			
			Vertex_4_pip_int = geompy.MakeVertex(self.Inlet_position[0]+self.pipe_int_r,self.Inlet_position[1],self.Inlet_position[2])
			
			Vertex_Inlet_1 = geompy.MakeVertex(self.Inlet_position[0]-5.0,self.Inlet_position[1]-5.0,self.Inlet_position[2])
			
			Vertex_Inlet_2 = geompy.MakeVertex(self.Inlet_position[0]-5.0,self.Inlet_position[1]+5.0,self.Inlet_position[2])
			
			Vertex_Inlet_3 = geompy.MakeVertex(self.Inlet_position[0]+5.0,self.Inlet_position[1]+5.0,self.Inlet_position[2])
			
			Vertex_Inlet_4 = geompy.MakeVertex(self.Inlet_position[0]+5.0,self.Inlet_position[1]-5.0,self.Inlet_position[2])
        
		Vertex_1_pip_int = geompy.MakeRotation(Vertex_1_pip_int, self.Vector_rotate[0], self.angle_rotate[0]*math.pi/180.0)
		Vertex_2_pip_int = geompy.MakeRotation(Vertex_2_pip_int, self.Vector_rotate[0], self.angle_rotate[0]*math.pi/180.0)
		Vertex_3_pip_int = geompy.MakeRotation(Vertex_3_pip_int, self.Vector_rotate[0], self.angle_rotate[0]*math.pi/180.0)
		Vertex_4_pip_int = geompy.MakeRotation(Vertex_4_pip_int, self.Vector_rotate[0], self.angle_rotate[0]*math.pi/180.0)
		
		if (self.Outlet_normal == [1,0,0] or self.Outlet_normal==[-1,0,0]):
            
			Vertex_f1_int_bis = geompy.MakeVertex(self.Outlet_position[0],self.Outlet_position[1]-self.c_int_size/2,self.Outlet_position[2]-self.c_int_size/2)

			Vertex_f2_int_bis = geompy.MakeVertex(self.Outlet_position[0],self.Outlet_position[1]-self.c_int_size/2,self.Outlet_position[2]+self.c_int_size/2)
			
			Vertex_f3_int_bis = geompy.MakeVertex(self.Outlet_position[0],self.Outlet_position[1]+self.c_int_size/2,self.Outlet_position[2]+self.c_int_size/2)
			
			Vertex_f4_int_bis = geompy.MakeVertex(self.Outlet_position[0],self.Outlet_position[1]+self.c_int_size/2,self.Outlet_position[2]-self.c_int_size/2)

			Vertex_1_pip_int_bis = geompy.MakeVertex(self.Outlet_position[0],self.Outlet_position[1],self.Outlet_position[2]-self.pipe_int_r)
				
			Vertex_2_pip_int_bis = geompy.MakeVertex(self.Outlet_position[0],self.Outlet_position[1]-self.pipe_int_r,self.Outlet_position[2])
			
			Vertex_3_pip_int_bis = geompy.MakeVertex(self.Outlet_position[0],self.Outlet_position[1],self.Outlet_position[2]+self.pipe_int_r)
			
			Vertex_4_pip_int_bis = geompy.MakeVertex(self.Outlet_position[0],self.Outlet_position[1]+self.pipe_int_r,self.Outlet_position[2])
			
			Vertex_Outlet_1 = geompy.MakeVertex(self.Outlet_position[0],self.Outlet_position[1]-5.0,self.Outlet_position[2]-5.0)

			Vertex_Outlet_2 = geompy.MakeVertex(self.Outlet_position[0],self.Outlet_position[1]-5.0,self.Outlet_position[2]+5.0)
			
			Vertex_Outlet_3 = geompy.MakeVertex(self.Outlet_position[0],self.Outlet_position[1]+5.0,self.Outlet_position[2]+5.0)
			
			Vertex_Outlet_4 = geompy.MakeVertex(self.Outlet_position[0],self.Outlet_position[1]+5.0,self.Outlet_position[2]-5.0) 

		
		elif (self.Outlet_normal == [0,1,0] or self.Outlet_normal==[0,-1,0]):
			
			Vertex_f1_int_bis = geompy.MakeVertex(self.Outlet_position[0]+self.c_int_size/2,self.Outlet_position[1],self.Outlet_position[2]-self.c_int_size/2)
			
			Vertex_f2_int_bis = geompy.MakeVertex(self.Outlet_position[0]+self.c_int_size/2,self.Outlet_position[1],self.Outlet_position[2]+self.c_int_size/2)
			
			Vertex_f3_int_bis = geompy.MakeVertex(self.Outlet_position[0]-self.c_int_size/2,self.Outlet_position[1],self.Outlet_position[2]+self.c_int_size/2)
			
			Vertex_f4_int_bis = geompy.MakeVertex(self.Outlet_position[0]-self.c_int_size/2,self.Outlet_position[1],self.Outlet_position[2]-self.c_int_size/2)
			
			Vertex_1_pip_int_bis = geompy.MakeVertex(self.Outlet_position[0],self.Outlet_position[1],self.Outlet_position[2]-self.pipe_int_r)
			
			Vertex_2_pip_int_bis = geompy.MakeVertex(self.Outlet_position[0]+self.pipe_int_r,self.Outlet_position[1],self.Outlet_position[2])
			
			Vertex_3_pip_int_bis = geompy.MakeVertex(self.Outlet_position[0],self.Outlet_position[1],self.Outlet_position[2]+self.pipe_int_r)
			
			Vertex_4_pip_int_bis = geompy.MakeVertex(self.Outlet_position[0]-self.pipe_int_r,self.Outlet_position[1],self.Outlet_position[2])
			
			Vertex_Outlet_1 = geompy.MakeVertex(self.Outlet_position[0]+5.0,self.Outlet_position[1],self.Outlet_position[2]-5.0)
			
			Vertex_Outlet_2 = geompy.MakeVertex(self.Outlet_position[0]+5.0,self.Outlet_position[1],self.Outlet_position[2]+5.0)
			
			Vertex_Outlet_3 = geompy.MakeVertex(self.Outlet_position[0]-5.0,self.Outlet_position[1],self.Outlet_position[2]+5.0)
			
			Vertex_Outlet_4 = geompy.MakeVertex(self.Outlet_position[0]-5.0,self.Outlet_position[1],self.Outlet_position[2]-5.0)
			
		
		elif (self.Outlet_normal == [0,0,1] or self.Outlet_normal==[0,0,-1]): 
			
			Vertex_f1_int_bis = geompy.MakeVertex(self.Outlet_position[0]-self.c_int_size/2,self.Outlet_position[1]-self.c_int_size/2,self.Outlet_position[2])
			
			Vertex_f2_int_bis = geompy.MakeVertex(self.Outlet_position[0]-self.c_int_size/2,self.Outlet_position[1]+self.c_int_size/2,self.Outlet_position[2])
			
			Vertex_f3_int_bis = geompy.MakeVertex(self.Outlet_position[0]+self.c_int_size/2,self.Outlet_position[1]+self.c_int_size/2,self.Outlet_position[2])
			
			Vertex_f4_int_bis = geompy.MakeVertex(self.Outlet_position[0]+self.c_int_size/2,self.Outlet_position[1]-self.c_int_size/2,self.Outlet_position[2])
			
			Vertex_1_pip_int_bis = geompy.MakeVertex(self.Outlet_position[0],self.Outlet_position[1]-self.pipe_int_r,self.Outlet_position[2])
			
			Vertex_2_pip_int_bis = geompy.MakeVertex(self.Outlet_position[0]-self.pipe_int_r,self.Outlet_position[1],self.Outlet_position[2])
			
			Vertex_3_pip_int_bis = geompy.MakeVertex(self.Outlet_position[0],self.Outlet_position[1]+self.pipe_int_r,self.Outlet_position[2])
			
			Vertex_4_pip_int_bis = geompy.MakeVertex(self.Outlet_position[0]+self.pipe_int_r,self.Outlet_position[1],self.Outlet_position[2])
			
			Vertex_Outlet_1 = geompy.MakeVertex(self.Outlet_position[0]-5.0,self.Outlet_position[1]-5.0,self.Outlet_position[2])
			
			Vertex_Outlet_2 = geompy.MakeVertex(self.Outlet_position[0]-5.0,self.Outlet_position[1]+5.0,self.Outlet_position[2])
			
			Vertex_Outlet_3 = geompy.MakeVertex(self.Outlet_position[0]+5.0,self.Outlet_position[1]+5.0,self.Outlet_position[2])
			
			Vertex_Outlet_4 = geompy.MakeVertex(self.Outlet_position[0]+5.0,self.Outlet_position[1]-5.0,self.Outlet_position[2])
			
		
		Vertex_1_pip_int_bis = geompy.MakeRotation(Vertex_1_pip_int_bis, self.Vector_rotate[1], self.angle_rotate[1]*math.pi/180.0)
		Vertex_2_pip_int_bis = geompy.MakeRotation(Vertex_2_pip_int_bis, self.Vector_rotate[1], self.angle_rotate[1]*math.pi/180.0)
		Vertex_3_pip_int_bis = geompy.MakeRotation(Vertex_3_pip_int_bis, self.Vector_rotate[1], self.angle_rotate[1]*math.pi/180.0)
		Vertex_4_pip_int_bis = geompy.MakeRotation(Vertex_4_pip_int_bis, self.Vector_rotate[1], self.angle_rotate[1]*math.pi/180.0)
		
		geompy.addToStudy(Vertex_f1_int,'Vertex_f1_int')
		geompy.addToStudy(Vertex_f2_int,'Vertex_f2_int')
		geompy.addToStudy(Vertex_f3_int,'Vertex_f3_int')
		geompy.addToStudy(Vertex_f4_int,'Vertex_f4_int')
		geompy.addToStudy(Vertex_f1_int_bis,'Vertex_f1_int_bis')
		geompy.addToStudy(Vertex_f2_int_bis,'Vertex_f2_int_bis')
		geompy.addToStudy(Vertex_f3_int_bis,'Vertex_f3_int_bis')
		geompy.addToStudy(Vertex_f4_int_bis,'Vertex_f4_int_bis')
		geompy.addToStudy(Vertex_1_pip_int,'Vertex_1_pip_int')
		geompy.addToStudy(Vertex_2_pip_int,'Vertex_2_pip_int')
		geompy.addToStudy(Vertex_3_pip_int,'Vertex_3_pip_int')
		geompy.addToStudy(Vertex_4_pip_int,'Vertex_4_pip_int')
		geompy.addToStudy(Vertex_1_pip_int_bis,'Vertex_1_pip_int_bis')
		geompy.addToStudy(Vertex_2_pip_int_bis,'Vertex_2_pip_int_bis')
		geompy.addToStudy(Vertex_3_pip_int_bis,'Vertex_3_pip_int_bis')
		geompy.addToStudy(Vertex_4_pip_int_bis,'Vertex_4_pip_int_bis')
		geompy.addToStudy(Vertex_Inlet_1,'Vertex_Inlet_1')
		geompy.addToStudy(Vertex_Inlet_2,'Vertex_Inlet_2')
		geompy.addToStudy(Vertex_Inlet_3,'Vertex_Inlet_3')
		geompy.addToStudy(Vertex_Inlet_4,'Vertex_Inlet_4')
		geompy.addToStudy(Vertex_Outlet_1,'Vertex_Outlet_1')
		geompy.addToStudy(Vertex_Outlet_1,'Vertex_Outlet_2')
		geompy.addToStudy(Vertex_Outlet_1,'Vertex_Outlet_3')
		geompy.addToStudy(Vertex_Outlet_1,'Vertex_Outlet_4')
		
		###Arc and lines creations
		
		Arc_1_pip_int = geompy.MakeArcCenter(self.Vertex_Center_In,Vertex_1_pip_int,Vertex_2_pip_int)
		Arc_2_pip_int = geompy.MakeArcCenter(self.Vertex_Center_In,Vertex_2_pip_int,Vertex_3_pip_int)
		Arc_3_pip_int = geompy.MakeArcCenter(self.Vertex_Center_In,Vertex_3_pip_int,Vertex_4_pip_int)
		Arc_4_pip_int = geompy.MakeArcCenter(self.Vertex_Center_In,Vertex_4_pip_int,Vertex_1_pip_int)
		
		Arc_1_pip_int_bis = geompy.MakeArcCenter(self.Vertex_Center_Out,Vertex_1_pip_int_bis,Vertex_2_pip_int_bis)
		Arc_2_pip_int_bis = geompy.MakeArcCenter(self.Vertex_Center_Out,Vertex_2_pip_int_bis,Vertex_3_pip_int_bis)
		Arc_3_pip_int_bis = geompy.MakeArcCenter(self.Vertex_Center_Out,Vertex_3_pip_int_bis,Vertex_4_pip_int_bis)
		Arc_4_pip_int_bis = geompy.MakeArcCenter(self.Vertex_Center_Out,Vertex_4_pip_int_bis,Vertex_1_pip_int_bis)
		
		Line_f1_int = geompy.MakeLineTwoPnt(Vertex_f1_int, Vertex_f2_int)
		Line_f2_int = geompy.MakeLineTwoPnt(Vertex_f2_int, Vertex_f3_int)
		Line_f3_int = geompy.MakeLineTwoPnt(Vertex_f3_int, Vertex_f4_int)
		Line_f4_int = geompy.MakeLineTwoPnt(Vertex_f4_int, Vertex_f1_int)
		
		Line_f1_int_bis = geompy.MakeLineTwoPnt(Vertex_f1_int_bis, Vertex_f2_int_bis)
		Line_f2_int_bis = geompy.MakeLineTwoPnt(Vertex_f2_int_bis, Vertex_f3_int_bis)
		Line_f3_int_bis = geompy.MakeLineTwoPnt(Vertex_f3_int_bis, Vertex_f4_int_bis)
		Line_f4_int_bis = geompy.MakeLineTwoPnt(Vertex_f4_int_bis, Vertex_f1_int_bis)
		
		Line_diag_int1 = geompy.MakeLineTwoPnt(Vertex_f1_int, Vertex_1_pip_int)
		Line_diag_int2 = geompy.MakeLineTwoPnt(Vertex_f2_int, Vertex_2_pip_int)
		Line_diag_int3 = geompy.MakeLineTwoPnt(Vertex_f3_int, Vertex_3_pip_int)
		Line_diag_int4 = geompy.MakeLineTwoPnt(Vertex_f4_int, Vertex_4_pip_int)
		
		Line_diag_int1_bis = geompy.MakeLineTwoPnt(Vertex_f1_int_bis, Vertex_1_pip_int_bis)
		Line_diag_int2_bis = geompy.MakeLineTwoPnt(Vertex_f2_int_bis, Vertex_2_pip_int_bis)
		Line_diag_int3_bis = geompy.MakeLineTwoPnt(Vertex_f3_int_bis, Vertex_3_pip_int_bis)
		Line_diag_int4_bis = geompy.MakeLineTwoPnt(Vertex_f4_int_bis, Vertex_4_pip_int_bis)
		
		Line_Inlet_1 = geompy.MakeLineTwoPnt(Vertex_Inlet_1,Vertex_Inlet_2)
		Line_Inlet_2 = geompy.MakeLineTwoPnt(Vertex_Inlet_2,Vertex_Inlet_3)
		Line_Inlet_3 = geompy.MakeLineTwoPnt(Vertex_Inlet_3,Vertex_Inlet_4)
		Line_Inlet_4 = geompy.MakeLineTwoPnt(Vertex_Inlet_4,Vertex_Inlet_1)
		
		Line_Outlet_1 = geompy.MakeLineTwoPnt(Vertex_Outlet_1,Vertex_Outlet_2)
		Line_Outlet_2 = geompy.MakeLineTwoPnt(Vertex_Outlet_2,Vertex_Outlet_3)
		Line_Outlet_3 = geompy.MakeLineTwoPnt(Vertex_Outlet_3,Vertex_Outlet_4)
		Line_Outlet_4 = geompy.MakeLineTwoPnt(Vertex_Outlet_4,Vertex_Outlet_1)
		
		geompy.addToStudy(Arc_1_pip_int,"Arc_1_pip_int")
		geompy.addToStudy(Arc_2_pip_int,"Arc_2_pip_int")
		geompy.addToStudy(Arc_3_pip_int,"Arc_3_pip_int")
		geompy.addToStudy(Arc_4_pip_int,"Arc_4_pip_int")
		geompy.addToStudy(Arc_1_pip_int_bis,"Arc_1_pip_int_bis")
		geompy.addToStudy(Arc_2_pip_int_bis,"Arc_2_pip_int_bis")
		geompy.addToStudy(Arc_3_pip_int_bis,"Arc_3_pip_int_bis")
		geompy.addToStudy(Arc_4_pip_int_bis,"Arc_4_pip_int_bis")
		geompy.addToStudy(Line_f1_int,"Line_f1_int")
		geompy.addToStudy(Line_f2_int,"Line_f2_int")
		geompy.addToStudy(Line_f3_int,"Line_f3_int")
		geompy.addToStudy(Line_f4_int,"Line_f4_int")
		geompy.addToStudy(Line_f1_int_bis,"Line_f1_int_bis")
		geompy.addToStudy(Line_f2_int_bis,"Line_f2_int_bis")
		geompy.addToStudy(Line_f3_int_bis,"Line_f3_int_bis")
		geompy.addToStudy(Line_f4_int_bis,"Line_f4_int_bis")
		geompy.addToStudy(Line_diag_int1,"Line_diag_int1")
		geompy.addToStudy(Line_diag_int2,"Line_diag_int2")
		geompy.addToStudy(Line_diag_int3,"Line_diag_int3")
		geompy.addToStudy(Line_diag_int4,"Line_diag_int4")
		geompy.addToStudy(Line_diag_int1_bis,"Line_diag_int1_bis")
		geompy.addToStudy(Line_diag_int2_bis,"Line_diag_int2_bis")
		geompy.addToStudy(Line_diag_int3_bis,"Line_diag_int3_bis")
		geompy.addToStudy(Line_diag_int4_bis,"Line_diag_int4_bis")
		geompy.addToStudy(Line_Inlet_1,'Line_Inlet_1')
		geompy.addToStudy(Line_Inlet_2,'Line_Inlet_2')
		geompy.addToStudy(Line_Inlet_3,'Line_Inlet_3')
		geompy.addToStudy(Line_Inlet_4,'Line_Inlet_4')
		geompy.addToStudy(Line_Outlet_1,"Line_Outlet_1")
		geompy.addToStudy(Line_Outlet_2,"Line_Outlet_2")
		geompy.addToStudy(Line_Outlet_3,"Line_Outlet_3")
		geompy.addToStudy(Line_Outlet_4,"Line_Outlet_4")
		
		Line_1D1_int =geompy.MakeFuseList([Line_diag_int1,Line_diag_int2,Line_diag_int3,Line_diag_int4,Line_diag_int1_bis,Line_diag_int2_bis,Line_diag_int3_bis,Line_diag_int4_bis],True,False)
		geompy.addToStudy(Line_1D1_int,'Line_1D1_int')
		
		Line_1D2_int =geompy.MakeFuseList([Arc_1_pip_int,Arc_2_pip_int,Arc_3_pip_int,Arc_4_pip_int,Arc_1_pip_int_bis,Arc_2_pip_int_bis,Arc_3_pip_int_bis,Arc_4_pip_int_bis,Line_f1_int,Line_f2_int,Line_f3_int,Line_f4_int,Line_f1_int_bis,Line_f2_int_bis,Line_f3_int_bis,Line_f4_int_bis],True,False)
		geompy.addToStudy(Line_1D2_int,'Line_1D2_int')
		
		self.Line_1D1 = Line_1D1_int
		self.Line_1D2 = Line_1D2_int
		
		###Face creation 
		Face_int_c1 = geompy.MakeFaceWires([Line_f1_int,Line_f2_int,Line_f3_int,Line_f4_int],1)
		geompy.addToStudy(Face_int_c1,"Face_int_c1")
		
		Face_int1 = geompy.MakeFaceWires([Line_diag_int1,Arc_1_pip_int,Line_diag_int2,Line_f1_int],1)
		Face_int2 = geompy.MakeFaceWires([Line_diag_int2,Arc_2_pip_int,Line_diag_int3,Line_f2_int],1)
		Face_int3 = geompy.MakeFaceWires([Line_diag_int3,Arc_3_pip_int,Line_diag_int4,Line_f3_int],1)
		Face_int4 = geompy.MakeFaceWires([Line_diag_int4,Arc_4_pip_int,Line_diag_int1,Line_f4_int],1)
		
		geompy.addToStudy(Face_int1,"Face_int1")
		geompy.addToStudy(Face_int2,"Face_int2")
		geompy.addToStudy(Face_int3,"Face_int3")
		geompy.addToStudy(Face_int4,"Face_int4")
		
		#Pipe creation
		Fuse_int = geompy.MakeFuseList([Face_int1, Face_int2, Face_int3, Face_int4,Face_int_c1], True, False)
		geompy.addToStudy(Fuse_int,'Fuse_int')
		Internal_fluid = geompy.MakePipe(Fuse_int, self.Sketch)
		geompy.addToStudy(Internal_fluid,"Internal_fluid")
		
		self.Geom = Internal_fluid
		
		#Circle and pipe creation for groups
		Circle_pipe_int = geompy.MakeFuseList([Arc_1_pip_int,Arc_2_pip_int,Arc_3_pip_int,Arc_4_pip_int])
		
		Steel_int_face = geompy.MakePipe(Circle_pipe_int, self.Sketch)
		geompy.addToStudy(Steel_int_face,'Steel_int_face')
		
		Inlet_face = geompy.MakeFaceWires([Line_Inlet_1,Line_Inlet_2,Line_Inlet_3,Line_Inlet_4],1)
		geompy.addToStudy(Inlet_face,'Inlet_face')
		
		Outlet_face = geompy.MakeTranslationTwoPoints(Inlet_face,self.Vertex_Center_In,self.Vertex_Center_Out)
		geompy.addToStudy(Outlet_face,'Outlet_face')
		
		#Group creation
		
		Temp = geompy.GetInPlace(Internal_fluid,self.Line_1D1,True)
		Subshape1 = geompy.SubShapeAll(Temp,geompy.ShapeType['EDGE'])
		Group_Line_1D1 = geompy.CreateGroup(Internal_fluid, geompy.ShapeType['EDGE'])
		geompy.UnionList(Group_Line_1D1,Subshape1)
		geompy.addToStudyInFather(Internal_fluid,Group_Line_1D1, 'Line_1D1')
		self.Line_1D1 = Group_Line_1D1
		
		Temp = geompy.GetInPlace(Internal_fluid,self.Line_1D2,True)
		Subshape1 = geompy.SubShapeAll(Temp,geompy.ShapeType['EDGE'])
		Group_Line_1D2 = geompy.CreateGroup(Internal_fluid, geompy.ShapeType['EDGE'])
		geompy.UnionList(Group_Line_1D2,Subshape1)
		geompy.addToStudyInFather(Internal_fluid,Group_Line_1D2, 'Line_1D2')
		self.Line_1D2 = Group_Line_1D2
		
		self.Geom = Internal_fluid
		
		Temp = geompy.GetInPlace(Internal_fluid,Steel_int_face,True)
		Subshape1 = geompy.SubShapeAll(Temp,geompy.ShapeType['FACE'])
		Group_Steel_int_face = geompy.CreateGroup(Internal_fluid, geompy.ShapeType['FACE'])
		geompy.UnionList(Group_Steel_int_face,Subshape1)
		geompy.addToStudyInFather(Internal_fluid,Group_Steel_int_face, 'Steel_int_face')
		self.Group.append(Group(group=Group_Steel_int_face,name=self.Name+'_Steel_int_face',type="FACE"))
		self.Group.append(Group(group=Group_Steel_int_face,name='Steel_int_face',type="FACE"))
		
		Temp = geompy.GetInPlace(Internal_fluid,Inlet_face,True)
		Subshape1 = geompy.SubShapeAll(Temp,geompy.ShapeType['FACE'])
		Group_Inlet_face = geompy.CreateGroup(Internal_fluid, geompy.ShapeType['FACE'])
		geompy.UnionList(Group_Inlet_face,Subshape1)
		geompy.addToStudyInFather(Internal_fluid,Group_Inlet_face, 'Inlet_face')
		
		self.Group.append(Group(group=Group_Inlet_face,name=self.Name+'_Inlet_face',type="FACE"))
		self.Group.append(Group(group=Group_Inlet_face,name='Inlet_face',type="FACE"))
		
		Temp = geompy.GetInPlace(Internal_fluid,Outlet_face,True)
		Subshape1 = geompy.SubShapeAll(Temp,geompy.ShapeType['FACE'])
		Group_Outlet_face = geompy.CreateGroup(Internal_fluid, geompy.ShapeType['FACE'])
		geompy.UnionList(Group_Outlet_face,Subshape1)
		geompy.addToStudyInFather(Internal_fluid,Group_Outlet_face, 'Outlet_face')
		self.Group.append(Group(group=Group_Outlet_face,name=self.Name+'_Outlet_face',type="FACE"))
		self.Group.append(Group(group=Group_Outlet_face,name='Outlet_face',type="FACE"))
		
	def Generate_Mesh(self) :
		Generate_Mesh(self)
		
	def set_mesh_group_from_geom(self):        
		set_mesh_group_from_geom(self)
		
	def set_mesh_parameter(self,
							n_cells_thick,
							n_cells_larg,
							cells_size_long):
		
		self.n_cells_thick = n_cells_thick
		self.n_cells_larg = n_cells_larg
		self.cells_size_long =cells_size_long
		
	def export_Mesh(self):
		filename=os.path.join(self.dumpPath,
								self.Name+'.med')
		try:
			os.makedirs(self.dumpPath)
		except:
			pass
		try :
			self.mesh.ExportMED(filename,
								auto_groups=0,
								version=41,
								overwrite=1,
								meshPart=None,
								autoDimension=1)
			print('mesh created : %s'%(filename))
			return filename
		except:
			print('ExportMED() failed. Invalid file name?')
			return None

class Elbow_box() :
	def __init__(self,name,geompy,smesh) :
		self.Name = name
		self.Parent_object = None
		self.smesh= smesh
		self.geompy = geompy
		self.Geom = None
		self.mesh = None
		self.Group = []
		self.Inlet_normal = None
		self.Outlet_normal = None
		self.Inlet_position = None
		self.Outlet_position = None
		self.Vertex_Center_In= None
		self.Vertex_Center_Out = None
		self.Vertex_center_box = None
		self.Sketch = None
		self.RC = None
		self.Vertex_RC = None
		self.Box_size = None
		self.min_cell_size = None
		self.max_cell_size = None
		self.dumpPath = None
	
	def set_mesh_parameter(self,
						min_cell_size,
						max_cell_size) : 
		self.min_cell_size = min_cell_size
		self.max_cell_size = max_cell_size
		
	def Generate_Elbow_box(self) :
		geompy = self.geompy
		Box_dim = [None,None,None]
		Local_boxes = uCF.Boxes(geompy=geompy)
		
		Box_dim[0] = (self.Inlet_normal[0] + self.Outlet_normal[0]) * (self.RC+self.Box_size) + ((1-abs(self.Inlet_normal[0] + self.Outlet_normal[0])) * self.Box_size*2)
		Box_dim[1] = (self.Inlet_normal[1] + self.Outlet_normal[1]) * (self.RC+self.Box_size) + ((1-abs(self.Inlet_normal[1] + self.Outlet_normal[1])) * self.Box_size*2)
		Box_dim[2] = (self.Inlet_normal[2] + self.Outlet_normal[2]) * (self.RC+self.Box_size) + ((1-abs(self.Inlet_normal[2] + self.Outlet_normal[2])) * self.Box_size*2)
		
		Origin = geompy.MakeVertex(0,0,0)
		
		Box_tetra = geompy.MakeBoxDXDYDZ(Box_dim[0],Box_dim[1],Box_dim[2])
		
		Vertex_center_RC = geompy.MakeVertexOnCurve(self.Sketch, 0.5, True)
		Line_RC_center = geompy.MakeLineTwoPnt(self.Vertex_RC,Vertex_center_RC)
		Diagonal = pow(2,1/2)*(self.RC+self.Box_size)
		
		Vertex_center_box = geompy.MakeVertexOnCurveByLength(Line_RC_center,Diagonal/2,self.Vertex_RC)
		
		geompy.TranslateDXDYDZ(Box_tetra,-Box_dim[0]/2,-Box_dim[1]/2,-Box_dim[2]/2)
		geompy.addToStudy(Vertex_center_box,'vertex_center_box')
		
		Box_tetra = geompy.MakeTranslationTwoPoints(Box_tetra, Origin, Vertex_center_box)
		
		Box_cut_room = [Box_tetra]
		geompy.addToStudy(Box_cut_room[0],'Box_cut_room')
	
		for box in Box_cut_room : 
			Box1 = Local_boxes.box(name="Box_tetra")
			Box1.set_Geom(box)
			Box1.Generate_Partition_Plan()
			self.Parent_object.Cut_objects.append(Box1)
		
		Box_tetra = geompy.MakeCutList(Box_tetra,[self.Extract_pipe])
		geompy.addToStudy(Box_tetra,(self.Name))
		self.Geom = Box_tetra
		
		Box_tetra_face = geompy.CreateGroup(Box_tetra, geompy.ShapeType['FACE'])
		Subshape1 = geompy.SubShapeAll(Box_tetra,geompy.ShapeType['FACE'])
		geompy.UnionList(Box_tetra_face,Subshape1)
		geompy.addToStudyInFather(self.Geom,Box_tetra_face,self.Name+'_face')
		
		External_air_face = geompy.CreateGroup(self.Parent_object.External_air.Geom, geompy.ShapeType['FACE'])
		Subshape1 = geompy.SubShapeAll(self.Parent_object.External_air.Geom,geompy.ShapeType['FACE'])
		geompy.UnionList(External_air_face,Subshape1)
		geompy.addToStudyInFather(self.Parent_object.External_air.Geom,External_air_face,self.Parent_object.External_air.Name+'_face')
		
		Temp = geompy.GetInPlace(Box_tetra_face,External_air_face,True)
		Subshape1 = geompy.SubShapeAll(Temp,geompy.ShapeType['FACE'])
		Face_contact_Box_tetra = geompy.CreateGroup(self.Geom, geompy.ShapeType['FACE'])
		geompy.UnionList(Face_contact_Box_tetra,Subshape1)
		geompy.addToStudyInFather(self.Geom,Face_contact_Box_tetra, 'Face_contact_Box_tetra')
		self.Group.append(Group(group=Face_contact_Box_tetra,name='Face_contact_Box_tetra',type="FACE"))
		
		Temp = geompy.GetInPlace(External_air_face,Box_tetra_face,True)
		Subshape1 = geompy.SubShapeAll(Temp,geompy.ShapeType['FACE'])
		Face_contact_External_air = geompy.CreateGroup(self.Parent_object.External_air.Geom, geompy.ShapeType['FACE'])
		geompy.UnionList(Face_contact_External_air,Subshape1)
		geompy.addToStudyInFather(self.Parent_object.External_air.Geom,Face_contact_External_air, 'Face_contact_External_air')
		self.Parent_object.External_air.Group.append(Group(group=Face_contact_External_air,name='Face_contact_External_air',type="FACE"))
		geompy.addToStudy(self.Parent_object.External_air.Geom,'self.Parent_object.External_air.Geom')
				
		
	def Generate_Mesh(self):
		smesh=self.smesh
		Face_contact_External_air = get_group_by_name(self.Parent_object.External_air,'Face_contact_External_air')
		
		Face_contact_Box_tetra = get_group_by_name(self,'Face_contact_Box_tetra')
		
		Mesh_Box_tetra = smesh.Mesh(self.Geom)
		NETGEN_1D_2D_3D = Mesh_Box_tetra.Tetrahedron(algo=smeshBuilder.NETGEN_1D2D3D)
		NETGEN_3D_Parameters_1 = NETGEN_1D_2D_3D.Parameters()
		NETGEN_3D_Parameters_1.SetMaxSize(self.max_cell_size)
		NETGEN_3D_Parameters_1.SetMinSize(self.min_cell_size)
		NETGEN_3D_Parameters_1.SetSecondOrder( 0 )
		NETGEN_3D_Parameters_1.SetOptimize( 1 )
		NETGEN_3D_Parameters_1.SetFineness( 2 )
		NETGEN_3D_Parameters_1.SetChordalError( -1 )
		NETGEN_3D_Parameters_1.SetChordalErrorEnabled( 0 )
		NETGEN_3D_Parameters_1.SetUseSurfaceCurvature( 1 )
		NETGEN_3D_Parameters_1.SetFuseEdges( 1 )
		NETGEN_3D_Parameters_1.SetQuadAllowed( 0 )
		NETGEN_3D_Parameters_1.SetCheckChartBoundary
		
		Import_1D2D = Mesh_Box_tetra.UseExisting2DElements(geom=Face_contact_Box_tetra.group)
		Source_Faces_1 = Import_1D2D.SourceFaces([Face_contact_External_air.mesh],0.0)
		isDone = Mesh_Box_tetra.Compute()
		smesh.SetName(Mesh_Box_tetra.GetMesh(),str(self.Name))
		self.mesh = Mesh_Box_tetra
		
	def export_Mesh(self):
		filename=os.path.join(self.dumpPath,
								self.Name+'.med')
		try:
			os.makedirs(self.dumpPath)
		except:
			pass
		try :
			self.mesh.ExportMED(filename,
								auto_groups=0,
								version=41,
								overwrite=1,
								meshPart=None,
								autoDimension=1)
			print('mesh created : %s'%(filename))
			return filename
		except:
			print('ExportMED() failed. Invalid file name?')
			return None
	
class Straight_pipe() :
	def __init__(self,geompy,smesh,name,dumpPath = None) :
		self.__Name = name
		self.shape = ''
		self.Obj_type = 'Straight_pipe'
		self.diameter = None
		self.pipe_thick = None
		self.ins_thick = None
		self.L = None
		self.W = None
		self.Outlet_normal = None
		self.Inlet_position = None
		self.Outlet_position = None
		self.Length = None
		self.Ext_air_size = 0.2
		self.geompy = geompy
		self.smesh = smesh
		self.Cut_objects = []
		self.External_air = External_air(geompy=self.geompy,smesh=self.smesh,name=self.__Name+'_External_air')
		self.Insulation = Insulation(geompy=self.geompy,smesh=self.smesh,name=self.__Name+'_Insulation')
		self.Steel = Steel(geompy=self.geompy,smesh=self.smesh,name=self.__Name+'_Steel')
		self.Internal_fluid = Internal_fluid(geompy=self.geompy,smesh=self.smesh,name=self.__Name+'_Internal_fluid')
		self.dumpPath = dumpPath
		
		
	def set_dimension(self,
						shape,
						diameter,
						pipe_thick,
						ins_thick,
						L,
						W,
						Outlet_normal,
						Inlet_position,
						Outlet_position,
						Length,
						Ext_air_size
					) :
		self.shape = shape
		self.diameter = diameter
		self.pipe_thick = pipe_thick
		self.ins_thick = ins_thick
		self.L = L
		self.W = W
		self.Outlet_normal = Outlet_normal
		self.Inlet_position = Inlet_position
		self.Outlet_position = Outlet_position
		self.Length = Length
		self.Ext_air_size = Ext_air_size
		


	def Generate_Geom(self,
                   Compute_Internal_fluid,
                   Compute_Steel,
                   Compute_Insulation,
                   Compute_External_air) : 

        
		geompy=self.geompy
		
		pipe_int_r = self.diameter/2
		pipe_ext_r = pipe_int_r + self.pipe_thick
		ins_r = pipe_ext_r + self.ins_thick
		c_int_size = pipe_int_r/2 #parameter
		
		
		if self.Outlet_normal == None: 
			X = self.Outlet_position[0] - self.Inlet_position[0]
			Y = self.Outlet_position[1] - self.Inlet_position[1]
			Z = self.Outlet_position[2] - self.Inlet_position[2]
			
			X = X/max(abs(X),abs(Y),abs(Z))
			Y = Y/max(abs(X),abs(Y),abs(Z))
			Z = Z/max(abs(X),abs(Y),abs(Z))
			
			self.Outlet_normal = [X,Y,Z]

		else :
			
			X_Outlet = self.Inlet_position[0] + self.Length * self.Outlet_normal[0]
			Y_Outlet = self.Inlet_position[1] + self.Length * self.Outlet_normal[1]
			Z_Outlet = self.Inlet_position[2] + self.Length * self.Outlet_normal[2]
			self.Outlet_position = [X_Outlet,Y_Outlet,Z_Outlet]

		Vertex_Center_In = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1],self.Inlet_position[2])
		
		Vertex_Center_Out = geompy.MakeVertex(self.Outlet_position[0],self.Outlet_position[1],self.Outlet_position[2])
		
		sk = geompy.Sketcher3D()
		sk.addPointsAbsolute(self.Inlet_position[0], self.Inlet_position[1], self.Inlet_position[2])
		sk.addPointsAbsolute(self.Outlet_position[0],self.Outlet_position[1], self.Outlet_position[2])
		Sketch = sk.wire()
		
		geompy.addToStudy(Sketch, 'Sketch' )
		
		Vector_rotate = geompy.MakeVector(Vertex_Center_In,Vertex_Center_Out)
		geompy.addToStudy(Vector_rotate,'Vector_rotate')
		
		if X >= 0 : 
			angle_rotate = -45
		else  :
			angle_rotate = +45
			
		print(angle_rotate)
		print(self.Outlet_normal)
		
		
		
		if Compute_Internal_fluid == True :
			self.Internal_fluid.Parent_object = self
			self.Internal_fluid.diameter = self.diameter
			self.Internal_fluid.L=self.L
			self.Internal_fluid.W = self.W
			self.Internal_fluid.Outlet_normal = self.Outlet_normal
			self.Internal_fluid.Inlet_position = self.Inlet_position
			self.Internal_fluid.Outlet_position= self.Outlet_position
			self.Internal_fluid.Outlet_normal = self.Outlet_normal
			self.Internal_fluid.Length = self.Length
			self.Internal_fluid.Vertex_Center_In = Vertex_Center_In
			self.Internal_fluid.Vertex_Center_Out = Vertex_Center_Out
			self.Internal_fluid.Vector_rotate = Vector_rotate
			self.Internal_fluid.angle_rotate = angle_rotate
			self.Internal_fluid.c_int_size = c_int_size
			self.Internal_fluid.pipe_int_r = pipe_int_r
			self.Internal_fluid.Sketch = Sketch
			self.Internal_fluid.Generate_straigth_pipe()
			
		if Compute_Steel == True :
			self.Steel.Parent_object = self
			self.Steel.diameter = self.diameter
			self.Steel.L=self.L
			self.Steel.W = self.W
			self.Steel.Outlet_normal = self.Outlet_normal
			self.Steel.Inlet_position = self.Inlet_position
			self.Steel.Outlet_position= self.Outlet_position
			self.Steel.Outlet_normal = self.Outlet_normal
			self.Steel.Length = self.Length
			self.Steel.Vertex_Center_In = Vertex_Center_In
			self.Steel.Vertex_Center_Out = Vertex_Center_Out
			self.Steel.Vector_rotate = Vector_rotate
			self.Steel.angle_rotate = angle_rotate
			self.Steel.pipe_ext_r = pipe_ext_r
			self.Steel.pipe_int_r = pipe_int_r
			self.Steel.Sketch = Sketch
			self.Steel.Generate_straigth_pipe()
			
		if Compute_Insulation == True :
			self.Insulation.Parent_object = self
			self.Insulation.diameter = self.diameter
			self.Insulation.L=self.L
			self.Insulation.W = self.W
			self.Insulation.Outlet_normal = self.Outlet_normal
			self.Insulation.Inlet_position = self.Inlet_position
			self.Insulation.Outlet_position= self.Outlet_position
			self.Insulation.Outlet_normal = self.Outlet_normal;
			self.Insulation.Length = self.Length
			self.Insulation.Vertex_Center_In = Vertex_Center_In
			self.Insulation.Vertex_Center_Out = Vertex_Center_Out
			self.Insulation.Vector_rotate = Vector_rotate
			self.Insulation.angle_rotate = angle_rotate
			self.Insulation.pipe_ext_r = pipe_ext_r
			self.Insulation.ins_r= ins_r
			self.Insulation.Sketch = Sketch
			self.Insulation.Generate_straigth_pipe()
			
		if Compute_External_air == True :
			self.External_air.Parent_object=self
			self.External_air.diameter = self.diameter
			self.External_air.L=self.L
			self.External_air.W = self.W
			self.External_air.Outlet_normal = self.Outlet_normal
			self.External_air.Inlet_position = self.Inlet_position
			self.External_air.Outlet_position= self.Outlet_position
			self.External_air.Outlet_normal = self.Outlet_normal
			self.External_air.Length = self.Length
			self.External_air.Vertex_Center_In = Vertex_Center_In
			self.External_air.Vertex_Center_Out = Vertex_Center_Out
			self.External_air.Vector_rotate = Vector_rotate
			self.External_air.angle_rotate = angle_rotate
			self.External_air.Ext_air_size = self.Ext_air_size
			self.External_air.ins_r= ins_r
			self.External_air.Sketch = Sketch
			self.External_air.Generate_straigth_pipe()
			
	def Generate_Mesh(self,Compute_External_air=True,Compute_Insulation = True, Compute_Steel = True,Compute_Internal_fluid=True) :
		if Compute_External_air == True : 
			self.External_air.Generate_Mesh()
			self.External_air.set_mesh_group_from_geom()
		if Compute_Insulation == True :
			self.Insulation.Generate_Mesh()
			self.Insulation.set_mesh_group_from_geom()
		if Compute_Steel == True : 
			self.Steel.Generate_Mesh()
			self.Steel.set_mesh_group_from_geom()
		if Compute_Internal_fluid == True : 
			self.Internal_fluid.Generate_Mesh()
			self.Internal_fluid.set_mesh_group_from_geom()
			
	def export_Mesh(self,Dump_External_air=True,Dump_Insulation = True, Dump_Steel = True,Dump_Internal_fluid=True,dumpPath=None):
		list_mesh = []
		if dumpPath != None :
			self.dumpPath = dumpPath
		if Dump_External_air == True : 
			self.External_air.dumpPath=self.dumpPath
			m = self.External_air.export_Mesh()
			list_mesh.append(m)
		if Dump_Insulation == True :
			self.Insulation.dumpPath = self.dumpPath
			m =self.Insulation.export_Mesh()
			list_mesh.append(m)
		if Dump_Steel == True : 
			self.Steel.dumpPath = self.dumpPath
			m = self.Steel.export_Mesh()
			list_mesh.append(m)
		if Dump_Internal_fluid == True : 
			self.Internal_fluid.dumpPath=self.dumpPath
			m = self.Internal_fluid.export_Mesh()
			list_mesh.append(m)
		return list_mesh
		
class Elbow() : 
	def __init__(self,geompy,smesh,name,dumpPath=None) :
		self.__Name = name
		self.shape = ''
		self.Obj_type = 'Elbow'
		self.diameter = None
		self.pipe_thick = None
		self.ins_thick = None
		self.L = None
		self.W = None
		self.Inlet_normal = None
		self.Outlet_normal = None
		self.Inlet_position = None
		self.Outlet_position = None
		self.RC = None
		self.Ext_air_size = 0.2
		self.geompy = geompy
		self.smesh = smesh
		self.Cut_objects = []
		self.External_air = External_air(geompy=self.geompy,smesh=self.smesh,name=self.__Name+'_External_air')
		self.Insulation = Insulation(geompy=self.geompy,smesh=self.smesh,name=self.__Name+'_Insulation')
		self.Steel = Steel(geompy=self.geompy,smesh=self.smesh,name=self.__Name+'_Steel')
		self.Internal_fluid = Internal_fluid(geompy=self.geompy,smesh=self.smesh,name=self.__Name+'_Internal_fluid')
		self.Elbow_box = Elbow_box(geompy=self.geompy,smesh=self.smesh,name=self.__Name+'_Elbow_box')
		self.dumpPath = dumpPath
		
	def set_dimension(self,
						shape,
						diameter,
						pipe_thick,
						ins_thick,
						L,
						W,
						Inlet_normal,
						Outlet_normal,
						Inlet_position,
						Outlet_position,
						RC,
						Ext_air_size,
					) :
		self.shape = shape
		self.diameter = diameter
		self.pipe_thick = pipe_thick
		self.ins_thick = ins_thick
		self.L = L
		self.W = W
		self.Inlet_normal = Inlet_normal
		self.Outlet_normal = Outlet_normal
		self.Inlet_position = Inlet_position
		self.Outlet_position = Outlet_position
		self.RC = RC
		self.Ext_air_size = Ext_air_size
		
	def Generate_Geom(self,
                   Compute_Internal_fluid,
                   Compute_Steel,
                   Compute_Insulation,
                   Compute_External_air,
                   Compute_Elbow_box) : 
		geompy=self.geompy
		pipe_int_r = self.diameter/2
		pipe_ext_r = pipe_int_r + self.pipe_thick
		ins_r = pipe_ext_r + self.ins_thick
		c_int_size = pipe_int_r/2 #parameter
		angle_rotate=[None,None]
		Vector_rotate=[None,None]
		Box_size = ins_r + self.Ext_air_size
		
		if self.Outlet_position == None : 
			X_Outlet = self.Inlet_position[0] + self.RC*(self.Outlet_normal[0]-self.Inlet_normal[0])
			Y_Outlet = self.Inlet_position[1] + self.RC*(self.Outlet_normal[1]-self.Inlet_normal[1])
			Z_Outlet = self.Inlet_position[2] + self.RC*(self.Outlet_normal[2]-self.Inlet_normal[2])
			self.Outlet_position = [X_Outlet,Y_Outlet,Z_Outlet]
		elif self.Outlet_normal == None : 
			X_n_Out = self.Outlet_position[0]/(self.Inlet_position[0]*self.RC) + self.Inlet_normal[0]
			Y_n_Out = self.Outlet_position[1]/(self.Inlet_position[1]*self.RC) + self.Inlet_normal[1]
			Z_n_Out = self.Outlet_position[2]/(self.Inlet_position[2]*self.RC) + self.Inlet_normal[2]
			self.Outlet_normal = [X_n_Out,Y_n_Out,Z_n_Out]
		
		Vertex_Center_In = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1],self.Inlet_position[2])
		Vertex_Center_Out = geompy.MakeVertex(self.Outlet_position[0],self.Outlet_position[1],self.Outlet_position[2])
		Vertex_RC = geompy.MakeVertex(self.Inlet_position[0]+self.RC*self.Outlet_normal[0],self.Inlet_position[1]+self.RC*self.Outlet_normal[1],self.Inlet_position[2]+self.RC*self.Outlet_normal[2])
		
		Sketch = geompy.MakeArcCenter(Vertex_RC,Vertex_Center_In,Vertex_Center_Out)
		
		geompy.addToStudy(Vertex_RC, self.__Name+'Vertex_RC' )
		geompy.addToStudy(Vertex_Center_In, self.__Name+'_Vertex_Center_In' )
		geompy.addToStudy(Vertex_Center_Out, self.__Name+'_Vertex_Center_Out' )
		geompy.addToStudy(Sketch, self.__Name+'_Sketch' )
		
		O = geompy.MakeVertex(0,0,0)
		Vertex_Inlet_normal = geompy.MakeVertex(self.Inlet_normal[0]+self.Inlet_position[0],self.Inlet_normal[1]+self.Inlet_position[1],self.Inlet_normal[2]+self.Inlet_position[2])
		Vertex_Outlet_normal = geompy.MakeVertex(self.Outlet_normal[0]+self.Outlet_position[0],self.Outlet_normal[1]+self.Outlet_position[1],self.Outlet_normal[2]+self.Outlet_position[2])
		
		Vector_rotate[0] = geompy.MakeVector(Vertex_Center_In,Vertex_Inlet_normal)
		#geompy.MakeTranslationTwoPoints(Vector_rotate[0],O,Vertex_Center_In)
		Vector_rotate[1] = geompy.MakeVector(Vertex_Center_Out,Vertex_Outlet_normal)
		
		geompy.addToStudy(Vector_rotate[0],'Vector_rotate0')
		geompy.addToStudy(Vector_rotate[1],'Vector_rotate1')
		
		if (self.Inlet_normal[0]+self.Inlet_normal[1]+self.Inlet_normal[2]) >= 0 : 
			angle_rotate[0] = -45
		else  :
			angle_rotate[0]= +45
			
		if (self.Outlet_normal[0]+self.Outlet_normal[1]+self.Outlet_normal[2]) >= 0 : 
			angle_rotate[1] = -45
		else  :
			angle_rotate[1]= +45
			
		Vertex_center_box = geompy.MakeVertexOnCurve(Sketch, 0.5, True)
		geompy.addToStudy(Vertex_center_box,'vertex_center_box')
		print(angle_rotate)
		print(self.Outlet_normal)	
		
		if Compute_External_air == True :
			self.External_air.Parent_object = self
			self.External_air.diameter = self.diameter
			self.External_air.L=self.L
			self.External_air.W = self.W
			self.External_air.Inlet_position = self.Inlet_position
			self.External_air.Outlet_position= self.Outlet_position
			self.External_air.Outlet_normal = self.Outlet_normal
			self.External_air.Inlet_normal = self.Inlet_normal
			self.External_air.Vertex_RC = Vertex_RC
			self.External_air.RC = self.RC
			self.External_air.Vertex_Center_In = Vertex_Center_In
			self.External_air.Vertex_Center_Out = Vertex_Center_Out
			self.External_air.Vector_rotate = Vector_rotate
			self.External_air.angle_rotate = angle_rotate
			self.External_air.Ext_air_size = self.Ext_air_size
			self.External_air.ins_r= ins_r
			self.External_air.Sketch = Sketch
			self.External_air.Generate_elbow()
			
		if Compute_Insulation == True :
			self.Insulation.Parent_object = self
			self.Insulation.diameter = self.diameter
			self.Insulation.L=self.L
			self.Insulation.W = self.W
			self.Insulation.Inlet_position = self.Inlet_position
			self.Insulation.Outlet_position= self.Outlet_position
			self.Insulation.Outlet_normal = self.Outlet_normal
			self.Insulation.Inlet_normal = self.Inlet_normal
			self.Insulation.Vertex_RC = Vertex_RC
			self.Insulation.RC = self.RC
			self.Insulation.Vertex_Center_In = Vertex_Center_In
			self.Insulation.Vertex_Center_Out = Vertex_Center_Out
			self.Insulation.Vector_rotate = Vector_rotate
			self.Insulation.angle_rotate = angle_rotate
			self.Insulation.Ext_air_size = self.Ext_air_size
			self.Insulation.ins_r= ins_r
			self.Insulation.pipe_ext_r=pipe_ext_r
			self.Insulation.Sketch = Sketch
			self.Insulation.Generate_elbow()
			
		if Compute_Steel == True :
			self.Steel.Parent_object = self
			self.Steel.diameter = self.diameter
			self.Steel.L=self.L
			self.Steel.W = self.W
			self.Steel.Inlet_position = self.Inlet_position
			self.Steel.Outlet_position= self.Outlet_position
			self.Steel.Outlet_normal = self.Outlet_normal
			self.Steel.Inlet_normal = self.Inlet_normal
			self.Steel.Vertex_RC = Vertex_RC
			self.Steel.RC = self.RC
			self.Steel.Vertex_Center_In = Vertex_Center_In
			self.Steel.Vertex_Center_Out = Vertex_Center_Out
			self.Steel.Vector_rotate = Vector_rotate
			self.Steel.angle_rotate = angle_rotate
			self.Steel.Ext_air_size = self.Ext_air_size
			self.Steel.pipe_int_r= pipe_int_r
			self.Steel.pipe_ext_r = pipe_ext_r
			self.Steel.Sketch = Sketch
			self.Steel.Generate_elbow()
			
		if Compute_Internal_fluid == True :
			self.Internal_fluid.Parent_object = self
			self.Internal_fluid.diameter = self.diameter
			self.Internal_fluid.L=self.L
			self.Internal_fluid.W = self.W
			self.Internal_fluid.Inlet_position = self.Inlet_position
			self.Internal_fluid.Outlet_position= self.Outlet_position
			self.Internal_fluid.Outlet_normal = self.Outlet_normal
			self.Internal_fluid.Inlet_normal = self.Inlet_normal
			self.Internal_fluid.Vertex_RC = Vertex_RC
			self.Internal_fluid.RC = self.RC
			self.Internal_fluid.Vertex_Center_In = Vertex_Center_In
			self.Internal_fluid.Vertex_Center_Out = Vertex_Center_Out
			self.Internal_fluid.Vector_rotate = Vector_rotate
			self.Internal_fluid.angle_rotate = angle_rotate
			self.Internal_fluid.Ext_air_size = self.Ext_air_size
			self.Internal_fluid.pipe_int_r= pipe_int_r
			self.Internal_fluid.c_int_size = c_int_size
			self.Internal_fluid.Sketch = Sketch
			self.Internal_fluid.Generate_elbow()
			
		if Compute_Elbow_box == True :
			self.Elbow_box.Parent_object = self
			self.Elbow_box.diameter = self.diameter
			self.Elbow_box.Inlet_position = self.Inlet_position
			self.Elbow_box.Outlet_position= self.Outlet_position
			self.Elbow_box.Outlet_normal = self.Outlet_normal
			self.Elbow_box.Inlet_normal = self.Inlet_normal
			self.Elbow_box.RC = self.RC
			self.Elbow_box.Vertex_RC = Vertex_RC
			self.Elbow_box.Vertex_Center_In = Vertex_Center_In
			self.Elbow_box.Vertex_Center_Out = Vertex_Center_Out
			self.Elbow_box.Box_size = Box_size
			self.Elbow_box.Sketch = Sketch
			self.Elbow_box.Extract_pipe = self.External_air.Extract_pipe
			self.Elbow_box.Generate_Elbow_box()

	def Generate_Mesh(self,Compute_External_air=True,Compute_Insulation = True, Compute_Steel = True,Compute_Internal_fluid=True,Compute_Elbow_box=True) :
		if Compute_External_air == True : 
			self.External_air.Generate_Mesh()
			self.External_air.set_mesh_group_from_geom()
		if Compute_Insulation == True :
			self.Insulation.Generate_Mesh()
			self.Insulation.set_mesh_group_from_geom()
		if Compute_Steel == True : 
			self.Steel.Generate_Mesh()
			self.Steel.set_mesh_group_from_geom()
		if Compute_Internal_fluid == True : 
			self.Internal_fluid.Generate_Mesh()
			self.Internal_fluid.set_mesh_group_from_geom()
		if Compute_Elbow_box == True : 
			self.Elbow_box.Generate_Mesh()
			#self.Internal_fluid.set_mesh_group_from_geom()
			
	def export_Mesh(self,Dump_External_air=True,Dump_Insulation = True, Dump_Steel = True,Dump_Internal_fluid=True,dumpPath=None):
		list_mesh = []
		if dumpPath != None :
			self.dumpPath = dumpPath
		if Dump_External_air == True : 
			self.External_air.dumpPath=self.dumpPath
			m = self.External_air.export_Mesh()
			list_mesh.append(m)
		if Dump_Insulation == True :
			self.Insulation.dumpPath = self.dumpPath
			m =self.Insulation.export_Mesh()
			list_mesh.append(m)
		if Dump_Steel == True : 
			self.Steel.dumpPath = self.dumpPath
			m = self.Steel.export_Mesh()
			list_mesh.append(m)
		if Dump_Internal_fluid == True : 
			self.Internal_fluid.dumpPath=self.dumpPath
			m = self.Internal_fluid.export_Mesh()
			list_mesh.append(m)
		return list_mesh
			
	
	
class Te() : 
	def __init__(self,geompy,smesh,name) :
		self.__Name = name
		self.shape = ''
		self.Obj_type = 'Te'
		self.diameter_main = None
		self.diameter_branch = None
		self.pipe_thick = None
		self.ins_thick = None
		self.L = None
		self.W = None
		self.Inlet_normal = None
		self.Outlet_normal = None
		self.Inlet_position = None
		self.Outlet_position = None
		self.Branch_outlet_normal = None
		self.Main_Length = None
		self.Branch_Length = None
		self.Ext_air_size = 0.2
		self.geompy = geompy
		self.smesh = smesh
		self.Cut_objects = []
		self.External_air = External_air(geompy=self.geompy,smesh=self.smesh,name=self.__Name+'_External_air')
		self.Insulation = Insulation(geompy=self.geompy,smesh=self.smesh,name=self.__Name+'_Insulation')
		self.Steel = Steel(geompy=self.geompy,smesh=self.smesh,name=self.__Name+'_Steel')
		self.Internal_fluid = Internal_fluid(geompy=self.geompy,smesh=self.smesh,name=self.__Name+'_Internal_fluid')
		self.Elbow_box = Elbow_box(geompy=self.geompy,smesh=self.smesh,name=self.__Name+'_Elbow_box')
	def set_dimension(self,
						shape,
						diameter_main,
						diameter_branch,
						pipe_thick,
						ins_thick,
						L,
						W,
						Inlet_normal,
						Outlet_normal,
						Branch_outlet_normal,
						Inlet_position,
						Outlet_position,
						Branch_outlet_position,
						Main_Length,
						Branch_Length,
						Ext_air_size
									) :
			self.shape = shape
			self.diameter_main = diameter_main
			self.diameter_branch = diameter_branch
			self.pipe_thick = pipe_thick
			self.ins_thick = ins_thick
			self.L = L
			self.W = W
			self.Inlet_normal = Inlet_normal
			self.Outlet_normal = Outlet_normal
			self.Branch_outlet_normal = Branch_outlet_normal
			self.Inlet_position = Inlet_position
			self.Outlet_position = Outlet_position
			self.Branch_outlet_position = Branch_outlet_position
			self.Main_Length = Main_Length
			self.Branch_Length = Branch_Length
			self.Ext_air_size = Ext_air_size
			
	def Generate_Geom(self,
                   Compute_Internal_fluid,
                   Compute_Steel,
                   Compute_Insulation,
                   Compute_External_air,
                   Compute_Elbow_box) : 
		geompy=self.geompy
		pipe_int_r = self.diameter/2
		pipe_ext_r = pipe_int_r + self.pipe_thick
		ins_r = pipe_ext_r + self.ins_thick
		c_int_size = pipe_int_r/2 #parameter
		
		if self.Outlet_normal == None: 
			X = self.Outlet_position[0] - self.Inlet_position[0]
			Y = self.Outlet_position[1] - self.Inlet_position[1]
			Z = self.Outlet_position[2] - self.Inlet_position[2]
			
			X = X/max(abs(X),abs(Y),abs(Z))
			Y = Y/max(abs(X),abs(Y),abs(Z))
			Z = Z/max(abs(X),abs(Y),abs(Z))
			
			self.Outlet_normal = [X,Y,Z]

		else :
			
			X_Outlet = self.Inlet_position[0] + self.Length * self.Outlet_normal[0]
			Y_Outlet = self.Inlet_position[1] + self.Length * self.Outlet_normal[1]
			Z_Outlet = self.Inlet_position[2] + self.Length * self.Outlet_normal[2]
			self.Outlet_position = [X_Outlet,Y_Outlet,Z_Outlet]
		
		Vertex_Center_In = geompy.MakeVertex(self.Inlet_position[0],self.Inlet_position[1],self.Inlet_position[2])
		Vertex_Center_Out = geompy.MakeVertex(self.Outlet_position[0],self.Outlet_position[1],self.Outlet_position[2])
		Vertex_RC = geompy.MakeVertex(self.Inlet_position[0]+self.RC*self.Outlet_normal[0],self.Inlet_position[1]+self.RC*self.Outlet_normal[1],self.Inlet_position[2]+self.RC*self.Outlet_normal[2])
		
		Sketch = geompy.MakeArcCenter(Vertex_RC,Vertex_Center_In,Vertex_Center_Out)
		
		geompy.addToStudy(Vertex_RC, self.__Name+'Vertex_RC' )
		geompy.addToStudy(Vertex_Center_In, self.__Name+'_Vertex_Center_In' )
		geompy.addToStudy(Vertex_Center_Out, self.__Name+'_Vertex_Center_Out' )
		geompy.addToStudy(Sketch, self.__Name+'_Sketch' )
		
		O = geompy.MakeVertex(0,0,0)
		Vertex_Inlet_normal = geompy.MakeVertex(self.Inlet_normal[0]+self.Inlet_position[0],self.Inlet_normal[1]+self.Inlet_position[1],self.Inlet_normal[2]+self.Inlet_position[2])
		Vertex_Outlet_normal = geompy.MakeVertex(self.Outlet_normal[0]+self.Outlet_position[0],self.Outlet_normal[1]+self.Outlet_position[1],self.Outlet_normal[2]+self.Outlet_position[2])
		
		Vector_rotate[0] = geompy.MakeVector(Vertex_Center_In,Vertex_Inlet_normal)
		#geompy.MakeTranslationTwoPoints(Vector_rotate[0],O,Vertex_Center_In)
		Vector_rotate[1] = geompy.MakeVector(Vertex_Center_Out,Vertex_Outlet_normal)
		
		geompy.addToStudy(Vector_rotate[0],'Vector_rotate0')
		geompy.addToStudy(Vector_rotate[1],'Vector_rotate1')
		
		if (self.Inlet_normal[0]+self.Inlet_normal[1]+self.Inlet_normal[2]) >= 0 : 
			angle_rotate[0] = -45
		else  :
			angle_rotate[0]= +45
			
		if (self.Outlet_normal[0]+self.Outlet_normal[1]+self.Outlet_normal[2]) >= 0 : 
			angle_rotate[1] = -45
		else  :
			angle_rotate[1]= +45
			
		Vertex_center_box = geompy.MakeVertexOnCurve(Sketch, 0.5, True)
		geompy.addToStudy(Vertex_center_box,'vertex_center_box')
		print(angle_rotate)
		print(self.Outlet_normal)	
		
		if Compute_External_air == True :
			self.External_air.Parent_object = self
			self.External_air.diameter = self.diameter
			self.External_air.L=self.L
			self.External_air.W = self.W
			self.External_air.Inlet_position = self.Inlet_position
			self.External_air.Outlet_position= self.Outlet_position
			self.External_air.Outlet_normal = self.Outlet_normal
			self.External_air.Inlet_normal = self.Inlet_normal
			self.External_air.Vertex_RC = Vertex_RC
			self.External_air.RC = self.RC
			self.External_air.Vertex_Center_In = Vertex_Center_In
			self.External_air.Vertex_Center_Out = Vertex_Center_Out
			self.External_air.Vector_rotate = Vector_rotate
			self.External_air.angle_rotate = angle_rotate
			self.External_air.Ext_air_size = self.Ext_air_size
			self.External_air.ins_r= ins_r
			self.External_air.Sketch = Sketch
			self.External_air.Generate_elbow()
			
		if Compute_Insulation == True :
			self.Insulation.Parent_object = self
			self.Insulation.diameter = self.diameter
			self.Insulation.L=self.L
			self.Insulation.W = self.W
			self.Insulation.Inlet_position = self.Inlet_position
			self.Insulation.Outlet_position= self.Outlet_position
			self.Insulation.Outlet_normal = self.Outlet_normal
			self.Insulation.Inlet_normal = self.Inlet_normal
			self.Insulation.Vertex_RC = Vertex_RC
			self.Insulation.RC = self.RC
			self.Insulation.Vertex_Center_In = Vertex_Center_In
			self.Insulation.Vertex_Center_Out = Vertex_Center_Out
			self.Insulation.Vector_rotate = Vector_rotate
			self.Insulation.angle_rotate = angle_rotate
			self.Insulation.Ext_air_size = self.Ext_air_size
			self.Insulation.ins_r= ins_r
			self.Insulation.pipe_ext_r=pipe_ext_r
			self.Insulation.Sketch = Sketch
			self.Insulation.Generate_elbow()
			
		if Compute_Steel == True :
			self.Steel.Parent_object = self
			self.Steel.diameter = self.diameter
			self.Steel.L=self.L
			self.Steel.W = self.W
			self.Steel.Inlet_position = self.Inlet_position
			self.Steel.Outlet_position= self.Outlet_position
			self.Steel.Outlet_normal = self.Outlet_normal
			self.Steel.Inlet_normal = self.Inlet_normal
			self.Steel.Vertex_RC = Vertex_RC
			self.Steel.RC = self.RC
			self.Steel.Vertex_Center_In = Vertex_Center_In
			self.Steel.Vertex_Center_Out = Vertex_Center_Out
			self.Steel.Vector_rotate = Vector_rotate
			self.Steel.angle_rotate = angle_rotate
			self.Steel.Ext_air_size = self.Ext_air_size
			self.Steel.pipe_int_r= pipe_int_r
			self.Steel.pipe_ext_r = pipe_ext_r
			self.Steel.Sketch = Sketch
			self.Steel.Generate_elbow()
			
		if Compute_Internal_fluid == True :
			self.Internal_fluid.Parent_object = self
			self.Internal_fluid.diameter = self.diameter
			self.Internal_fluid.L=self.L
			self.Internal_fluid.W = self.W
			self.Internal_fluid.Inlet_position = self.Inlet_position
			self.Internal_fluid.Outlet_position= self.Outlet_position
			self.Internal_fluid.Outlet_normal = self.Outlet_normal
			self.Internal_fluid.Inlet_normal = self.Inlet_normal
			self.Internal_fluid.Vertex_RC = Vertex_RC
			self.Internal_fluid.RC = self.RC
			self.Internal_fluid.Vertex_Center_In = Vertex_Center_In
			self.Internal_fluid.Vertex_Center_Out = Vertex_Center_Out
			self.Internal_fluid.Vector_rotate = Vector_rotate
			self.Internal_fluid.angle_rotate = angle_rotate
			self.Internal_fluid.Ext_air_size = self.Ext_air_size
			self.Internal_fluid.pipe_int_r= pipe_int_r
			self.Internal_fluid.c_int_size = c_int_size
			self.Internal_fluid.Sketch = Sketch
			self.Internal_fluid.Generate_elbow()
			
		if Compute_Elbow_box == True :
			self.Elbow_box.Parent_object = self
			self.Elbow_box.diameter = self.diameter
			self.Elbow_box.Inlet_position = self.Inlet_position
			self.Elbow_box.Outlet_position= self.Outlet_position
			self.Elbow_box.Outlet_normal = self.Outlet_normal
			self.Elbow_box.Inlet_normal = self.Inlet_normal
			self.Elbow_box.RC = self.RC
			self.Elbow_box.Vertex_RC = Vertex_RC
			self.Elbow_box.Vertex_Center_In = Vertex_Center_In
			self.Elbow_box.Vertex_Center_Out = Vertex_Center_Out
			self.Elbow_box.Box_size = Box_size
			self.Elbow_box.Sketch = Sketch
			self.Elbow_box.Extract_pipe = self.External_air.Extract_pipe
			self.Elbow_box.Generate_Elbow_box()
