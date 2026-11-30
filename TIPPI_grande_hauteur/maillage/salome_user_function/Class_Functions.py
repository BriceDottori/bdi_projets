from salome.smesh import smeshBuilder
import  SMESH
import os
##### Define generic function that can be used by multiple classes)  ######

#Function to generate partition plane
def Generate_Partition_Plan(self):
    #generation with geom method
    if self.Tool == 'Geom' :
        Generate_Partition_Plan_Geom(self)
        
    #generation with shaper method
    elif self.Tool == 'Shaper' :
        print('Error, Shaper CAD is not supported yet for the partition of %s' %self.get_Name())
        
    #generation with other method not recognized : error
    else :
        print('Error, The tool specified is not recognize for the partition of %s' %self.get_Name())

#Function to generate partition plan with geom method
def Generate_Partition_Plan_Geom(self,
                                 plane_size=100 #default plane size, can be changed depending of overall mesh dimension
                                ):
    
    geompy=self.get_geompy() #Import the geom builder
    if len(self.get_Partition_Planes())<1:#Generate only one time the partition planes
        #Detect if the object is a volume
        if self.get_Shapetype() == 'SOLID' :
            #Create the plane based on the faces of the volume
            faces = geompy.ExtractShapes(self.get_Geom(), geompy.ShapeType["FACE"], True)
            for face in faces:
                plane = geompy.MakePlaneFace(face, plane_size)
                #Export the plane into the class
                self.add_Partition_Plane(plane)
                
        #Detect if the object is a face
        if self.get_Shapetype() == 'FACE' :
            
            #Create the plane based on the line of the face
            O = geompy.MakeVertex(0, 0, 0)
            OX = geompy.MakeVectorDXDYDZ(1, 0, 0)
            OY = geompy.MakeVectorDXDYDZ(0, 1, 0)
            OZ = geompy.MakeVectorDXDYDZ(0, 0, 1)
            Coord_vector = [OX,OY,OZ]
            Vertex= geompy.ExtractShapes(self.get_Geom(), geompy.ShapeType["VERTEX"], True)
            for Vert in Vertex:
                for vector in Coord_vector :
                    plane = geompy.MakePlane(Vert,vector, plane_size)
                    #Export the plane into the class
                    self.add_Partition_Plane(plane=plane)
                    
#Function to fuse the base object with an other item 
def Fuse(self,
         item, #object to fuse the room with
         partition,# True to launch a partition with stored plane of the main object after the fuse
         linked_item): # True : import the tool item into the main object class
    
    #Fuse with geom method
    if ((self.Tool == 'Geom') and (item.Tool == 'Geom')):
        self.Fuse_Geom(item,partition)
        
    #Fuse with shaper method
    elif ((self.Tool == 'Shaper') and (item.Tool == 'Shaper')):
        print('Error, Shaper CAD is not supported yet for fuse of %s' %self.get_Name())
        
    #Fuse with other method not recognized : error
    else :
        print('Error, The tool specified is not recognize for fuse of %s' %self.get_Name())
        
    # import the object used for the fuse into the main object class    
    if linked_item == True :    
        self.add_linked_object(item)
        
#Function to fuse the room with an other item with geompy method
def Fuse_Geom(self,
              item,#object to fuse the main object with
              partition):# True to launch a partition with stored plane of the main object after the fuse

    geompy=self.get_geompy() #import the geom builder    
    
    #Detect if the object to fuse with is a solid
    if item.get_Shapetype() == "SOLID" :
        self.set_Geom(geompy.MakeFuseList([self.get_Geom(),item.get_Geom()],True,True))#Fuse the main geom object with the item and actualise the main object geom
        
        
    #Detect if the object to fuse with if is a face
    elif item.get_Shapetype() == "FACE":
        self.set_Geom(geompy.MakePartition([self.get_Geom()],[item.get_Geom()]))#The fuse is done with a partition for a face. Actualse the object geom
        
    geompy.addToStudy(self.get_Geom(),self.get_Name()) #add the new fuse object into the study
    
    #import the partition plane from the item
    for plane in item.get_Partition_Planes() :
        self.add_Partition_Plane(plane)
    
    #Launch a partition
    if partition == True :
        self.Partition()    
        
#Function to cut the room with an other item with geompy method
def Cut(self,
        item, #object to cut the room with
        partition,# True to launch a partition with stored plane of the main object after the cut
        linked_item): # True : import the tool item into the main object class
    
    #Cut with geom method
    if ((self.Tool == 'Geom') and (item.Tool == 'Geom')):
        self.Cut_Geom(item,partition)
        
    #Cut with shaper method
    elif ((self.Tool == 'Shaper') and (item.Tool == 'Shaper')):
        print('Error, Shaper CAD is not supported yet for cut of %s' %self.get_Name())
        
    #Cut with other method not recognized : error
    else :
        print('Error, The tool specified is not recognize for cut of %s' %self.get_Name())
        
    # import the object used for the cut into the room class     
    if linked_item == True :    
        self.add_linked_object(item)
        
#Function to fuse the room with an other item with geompy method
def Cut_Geom(self,
                item,#object to Cut the room with
                partition):#True to launch a partition with stored plane of the main object after the cut

    geompy=self.get_geompy() #import the geom builder 
    
     #Detect if the tool object to fuse with is a solid
    if item.get_Shapetype() == "SOLID" :
        self.set_Geom(geompy.MakeCutList(self.get_Geom(),[item.get_Geom()],True))#Cut the main object with the item and actualise the main object geom
        
    #add the cutted object into the study
    geompy.addToStudy(self.get_Geom(),self.get_Name()) #add the Cut object into the study

    #import the partition plane from the item and add it to the main object
    for plane in item.get_Partition_Planes() :
        self.add_Partition_Plane(plane)
    
    #Partition the main object with stored plane
    if partition == True :
        self.Partition()   

#Function to Partition the object with stored partition plane
def Partition(self):
    #Partition with geom method
    if self.Tool == 'Geom' :
        self.Partition_Geom()
        
    #Partition with shaper method
    elif self.Tool == 'Shaper' :
        print('Error, Shaper CAD is not supported yet for the partition of %s' %self.get_Name())
        
    #Partition with other method not recognized : error
    else :
        print('Error, The tool specified is not recognize for the partition of %s' %self.get_Name())
    
#Function to Partition the room with geom method with stored partition plane
def Partition_Geom(self):
    
    geompy=self.get_geompy() #import the geom builder 
    
    for plane in self.get_Partition_Planes(): #Loop for all plane stored in the class object
        self.set_Geom(geompy.MakePartition([self.get_Geom()],[plane]))#partition the main object with the plane and actualise the geom
        
    geompy.addToStudy(self.get_Geom(),self.get_Name()) #add the partitioned object to study

#Class to manage Groups
class Group():
    def __init__(self,group,name,type):
        self.group = group #Group object
        self.name = name #Name of the group
        self.type = type #Type of the shape
        
#Class to manage all the rooms objects
class Rooms():    
    def __init__(self,geompy,smesh):
        self.__Names=[] #list of name of created Rooms
        self.__Rooms = [] # list of Room object
        self.__n_Rooms=0 # Number of room
        
        #geom and mesh builder
        self.__geompy=geompy
        self.__smesh=smesh
        
    #Function to select a room, the room is created if not already created
    def room(self,name):
        room_index=0
        if name not in self.__Names:
            self.__Rooms.append(Room(geompy=self.__geompy,smesh=self.__smesh,name=name))
            self.__Names.append(name)
            self.__n_Rooms += 1
    
        room_index=self.__Names.index(name)
        
        return self.__Rooms[room_index] #Return the room object
    
    #Function to get the list of all room objects
    def get_room(self):
        return self.__Rooms
    
    #Function to get the list of all room names
    def get_room_name(self) :
        return self.__Names    
    
#Class to manage Room creation 
class Room():
    def __init__(self,geompy,smesh,name,dumpPath=None):
           #each properties is stored by an array, all array share the same index
        self.__Name = name #Room name
        self.L= 0.0 #Room Length
        self.W= 0.0 #Room Width
        self.H= 0.0 #Room Height
        self.DL=0.0 #Room X translation (Origin translation)
        self.DW=0.0 #Room Y translation (Origin translation)
        self.DH=0.0 #Room Z translation (Origin translation)
        self.Tool = 'Geom' #Tool used to create CAD, default : geom
        self.__Shaper = None #Room Shaper Object
        self.__Geom = None #Room Geom Object
        self.__Group=[] #Geom group
        self.__Partition_Planes=[] #Array of partition planes to be used when wall used to cut another geometry
        self.__linked_object=[]
        self.dumpPath=dumpPath
        
        
        #mesh
        self.__mesh=Mesh(geompy=geompy,smesh=smesh,name=name,dumpPath=dumpPath) #create a mesh structure assiociated to the room
        
        #geompy object for consruction
        self.__geompy=geompy
        self.__smesh=smesh
    
    def setDumpPath(self,dumpPath):
        self.dumpPath=dumpPath
        self.__mesh.dumpPath=dumpPath
    
    #Function to assign the room dimension
    def set_dimension(self, 
                           L, #Length of the room : X direction
                           W, #Width of the room : Y direction
                           H, #Height of the room : Z direction
                           DL,#room X translation
                           DW,#room Y translation
                           DH,#room Z translation
                           ):
        self.L=L
        self.W=W
        self.H=H
        self.DL=DL
        self.DW=DW
        self.DH=DH
    
    #Function to generate the room object. To be used after setting the dimension.
    def Generate(self,Tool='Geom'):
        #Generation with geom method
        self.Tool = Tool
        
        if self.Tool == 'Geom' :
            self.Generate_Geom()
            
        #Generation with shaper method
        elif self.Tool == 'Shaper' :
            print('Error, Shaper CAD is not supported yet for creation of %s' %self.__Name)
            
        #Generation with other method not recognized : error
        else :
            print('Error, The tool specified is not recognize for creation of %s' %self.__Name)
    
    #Function to generate the room with geom method
    def Generate_Geom(self):
        if self.__Geom == None: #Generate the room if not already generated
            geompy=self.__geompy
            Room=geompy.MakeBoxDXDYDZ(self.L, self.W, self.H) #Create global room 
            geompy.TranslateDXDYDZ(Room,self.DL,self.DW,self.DH) #translate it to desire position
            geompy.addToStudy(Room,self.__Name) #add the room in the study
            
            #Create Volume group
            Volume_Group = geompy.CreateGroup(Room,geompy.ShapeType["SOLID"])
            Room_subshape_vol=geompy.SubShapeAll(Room,geompy.ShapeType["SOLID"])
            volume=[] #list of elementary volume
            for vol in Room_subshape_vol:
                volume.append(vol)
            
            geompy.UnionList(Volume_Group,volume)
            geompy.addToStudyInFather(Room,Volume_Group,self.__Name+'_volume')
            
            
            #Create face group
            Ceiling = geompy.CreateGroup(Room, geompy.ShapeType["FACE"])
            geompy.UnionIDs(Ceiling, [33])
            Floor = geompy.CreateGroup(Room, geompy.ShapeType["FACE"])
            geompy.UnionIDs(Floor, [31])
            All_Walls = geompy.CreateGroup(Room, geompy.ShapeType["FACE"])
            geompy.UnionIDs(All_Walls, [33,31,23,27,3,13])
            Vertical_Walls = geompy.CreateGroup(Room, geompy.ShapeType["FACE"])
            geompy.UnionIDs(Vertical_Walls, [23, 27, 3, 13])
            Wall_1_1 = geompy.CreateGroup(Room,geompy.ShapeType["FACE"])
            geompy.UnionIDs(Wall_1_1, [23])
            Wall_1_2 = geompy.CreateGroup(Room,geompy.ShapeType["FACE"])
            geompy.UnionIDs(Wall_1_2, [27])
            Wall_2_1 = geompy.CreateGroup(Room,geompy.ShapeType["FACE"])
            geompy.UnionIDs(Wall_2_1, [3])
            Wall_2_2 = geompy.CreateGroup(Room,geompy.ShapeType["FACE"])
            geompy.UnionIDs(Wall_2_2, [13])
            
            geompy.addToStudyInFather(Room, Ceiling, 'Ceiling' )
            geompy.addToStudyInFather(Room, All_Walls, 'All_Walls' )
            geompy.addToStudyInFather(Room, Vertical_Walls, 'Vertical_Walls' )
            geompy.addToStudyInFather(Room, Vertical_Walls, 'Vertical_Walls' )
            geompy.addToStudyInFather(Room, Wall_1_1, 'Wall_1_1')
            geompy.addToStudyInFather(Room, Wall_1_2, 'Wall_1_2')
            geompy.addToStudyInFather(Room, Wall_2_1, 'Wall_2_1')
            geompy.addToStudyInFather(Room, Wall_2_1, 'Wall_2_2')
            
            #store room geom object in class
            self.__Geom=Room 
            
            #Store room volume group in the room class
            self.__Group.append(Group(group=Volume_Group,name=self.__Name+"_volume",type="SOLID"))

            
            #Store group in the room class
            self.__Group.append(Group(group=Ceiling,name=self.__Name+"_Ceiling_face",type="FACE"))
            self.__Group.append(Group(group=Floor,name=self.__Name+"_Floor_face",type="FACE"))           
            self.__Group.append(Group(group=Vertical_Walls,name=self.__Name+"_Vertical_Walls",type="FACE")) 
            self.__Group.append(Group(group=All_Walls,name=self.__Name+"_All_Walls",type="FACE")) 
            self.__Group.append(Group(group=Wall_1_1,name=self.__Name+"_Wall_1_1",type="FACE"))                 
            self.__Group.append(Group(group=Wall_1_2,name=self.__Name+"_Wall_1_2",type="FACE"))     
            self.__Group.append(Group(group=Wall_2_1,name=self.__Name+"_Wall_2_1",type="FACE"))
            self.__Group.append(Group(group=Wall_2_2,name=self.__Name+"_Wall_2_2",type="FACE"))     
            
            
            #store geom group in the associated mesh class
            self.__mesh.add_group(Group(group=Volume_Group,name=self.__Name+"_volume",type="SOLID"))
            self.__mesh.add_group(Group(group=Ceiling,name=self.__Name+"_Ceiling_face",type="FACE"))
            self.__mesh.add_group(Group(group=Floor,name=self.__Name+"_Floor_face",type="FACE"))
            self.__mesh.add_group(Group(group=All_Walls,name=self.__Name+"_All_Walls",type="FACE"))
            self.__mesh.add_group(Group(group=Vertical_Walls,name=self.__Name+"_Vertical_Walls",type="FACE"))
            self.__mesh.add_group(Group(group=Wall_1_1,name=self.__Name+"_Wall_1_1",type="FACE"))
            self.__mesh.add_group(Group(group=Wall_1_2,name=self.__Name+"_Wall_1_2",type="FACE"))
            self.__mesh.add_group(Group(group=Wall_2_1,name=self.__Name+"_Wall_2_1",type="FACE"))
            self.__mesh.add_group(Group(group=Wall_2_2,name=self.__Name+"_Wall_2_2",type="FACE"))

   # set room mesh parameter, only Hexa with local length supported for now
    def set_mesh_parameter(self,
                           type,
                           HexMeshLength):
        self.__mesh.MeshType=type
        self.__mesh.HexMeshLength=HexMeshLength
    
    def compute_mesh(self):
        self.__mesh.Geom_Solid = self.__Geom #set geometry to be meshed
        self.__mesh.linked_object = self.__linked_object
        self.__mesh.generate_mesh() #compute mesh
        self.__mesh.set_mesh_group_from_geom() #Generate mesh group from geom

    
    def export_mesh(self):
        mesh=self.__mesh.export_Mesh()
        return mesh
    
    def getSmeshObject(self):
        m=self.__mesh.mesh
        return m
    
    #Function to fuse the room with an other item 
    #Use Generic function for fuse
    def Fuse(self,
                  item, #object to fuse the room with
                  partition=False,
                  linked_item=True): # True partition with the item
        
        Fuse(self,item,partition,linked_item)
            
    #Function to fuse the room with an other item with geompy method
    #Use Generic function for fuse
    def Fuse_Geom(self,
                  item,#object to fuse the room with
                  partition):# True to partition with the item
        Fuse_Geom(self,item,partition)
        
            
    #Function to cut the room with an other item with geompy method
    #Use Generic function for cut
    def Cut(self,
                  item, #object to fuse the room with
                  partition=False,
                  linked_item=True): # True to partition with the item
        Cut(self,item,partition,linked_item)
        
            
    #Function to fuse the room with an other item with geompy method
    #Use Generic function for cut
    def Cut_Geom(self,
                  item,#object to Cut the room with
                  partition):# True to partition with the item
        Cut_Geom(self,item,partition)
    
    #Function to Partition the room with stored partition plane with geompy method
    #Use Generic function for partition
    def Partition(self):
        #Partition with geom method
        Partition(self)
        
    #Function to Partition the room with geom method with stored partition plane with geompy method
    #Use Generic function for partition
    def Partition_Geom(self):
       Partition_Geom(self)
            

    #Function to get and set class information :            
    def get_Geom(self):
        return self.__Geom
    
    def get_geompy(self) :
        return self.__geompy
    
    def get_Partition_Planes(self):
        return self.__Partition_Planes
    
    def get__Group(self) :
        return self.__Group
    
    def get_Name(self):
        return self.__Name
    
    def get_Shapetype(self):
        return self.__Shapetype
    
    def set_Geom(self,geom):
        self.__Geom = geom
        
    def add_linked_object(self,item) :
        self.__linked_object.append(item)
    
    def add_Partition_Plane(self,plane):
        self.__Partition_Planes.append(plane)        
        
#class to store all the Inlets
class Inlets():
    
    def __init__(self,geompy):
        self.__Names=[] #list of name of created Ilets
        self.__Inlets=[] #list of inlet object
        self.__n_inlets=0# Number of inlets
        
        #geom and mesh builder
        self.__geompy=geompy
    
    #Function to select an inlet with the name, inlet is created if not already exist
    def inlet(self,name):
        inlet_index=0
        if name not in self.__Names:
            self.__Inlets.append(Inlet(geompy=self.__geompy,name=name))
            self.__Names.append(name)
            self.__n_inlets += 1
        inlet_index=self.__Names.index(name)
        return self.__Inlets[inlet_index] #Return the Inlet object
    
    #Get inlet array 
    def get_inlet_name(self):
        return self.__Names
    
    #Get the list of all inlet
    def get_inlet(self):
        return self.__Inlets
    
#class to manage inlet creation                
class Inlet() :
    
    def __init__(self,geompy,name):
           #each properties is stored by an array, all array share the same index (i th box)
        self.__Name = name #Inlet name
        self.Orientation = None
        self.L= 0.0 #Inlet length
        self.W= 0.0 #Inlet width
        self.H= 0.0 #Inlet Height
        self.DL=0.0 #Inlet X translation (Origin translation)
        self.DW=0.0 #Inlet Y translation (Origin translation)
        self.DH=0.0 #Inlet Z translation (Origin translation)
        self.DuctL=0.0 #lenght of the duct
        self.Tool = 'Geom' #Tool to be used for CAD
        self.__Shaper=None #Shaper object 
        self.__Geom=None #Geom geom object
        self.__Shapetype=None #type : FACE or SOLID etc

        self.__Group=[] #Geom Face group
        self.__Partition_Planes=[] #Array of partition planes 
        
        #geompy object for consruction
        self.__geompy=geompy
        
    #Function to define the dimensions of the inlet    
    def set_dimension(self, 
                           Orientation,#normal vector of the inlet face
                           L, #Length of the inlet : X direction
                           W, #with of inlet : Y direction
                           H, #Height of the inlet Z direction
                           DL,#inlet X translation
                           DW,#inlet Y translation
                           DH,#inlet Z translation
                           DuctL#inlet duct size
                           ):
        self.Orientation = Orientation
        self.L=L
        self.W=W
        self.H=H
        self.DL=DL
        self.DW=DW
        self.DH=DH
        self.DuctL=DuctL
     
    def Generate(self,Tool='Geom') :
        #Inlet generation with geom method
        self.Tool = Tool
        if self.Tool == 'Geom' :
            self.Generate_Geom()
            
        #Inlet generation with shaper method
        elif self.Tool == 'Shaper' :
            print('Error, Shaper CAD is not supported yet for the inlet generation of %s' %self.__Name)
            
        #generation with other method not recognized : error
        else :
            print('Error, The tool specified is not recognize for the inlet generation of %s' %self.__Name)
        
    def Generate_Geom(self):
        if self.__Geom == None: #Generate the inlet if not already generated
            geompy=self.__geompy #Import the geom builder
            
            #Detect if the inlet is a volume
            if self.DuctL>0.0 :
                
                #generate the inlet boxes and create the associated ids for group
                if self.Orientation == [0,0,1] :
                    Inlet_obj = geompy.MakeBoxDXDYDZ(self.L,self.W,self.DuctL)
                    inlet_id = [33]
                    adiab_id = [3,13,23,27]
                    
                if self.Orientation == [0,0,-1] :
                    Inlet_obj = geompy.MakeBoxDXDYDZ(self.L,self.W,-self.DuctL)
                    inlet_id = [31]
                    adiab_id = [3,13,23,27]
                    
                elif self.Orientation == [1,0,0] :
                    Inlet_obj = geompy.MakeBoxDXDYDZ(self.DuctL,self.W,self.H)
                    inlet_id = [13]
                    adiab_id = [23,27,31,33]
                    
                elif self.Orientation == [-1,0,0] :
                    Inlet_obj = geompy.MakeBoxDXDYDZ(-self.DuctL,self.W,self.H)
                    inlet_id = [3]
                    adiab_id = [23,27,31,33]
                    
                elif self.Orientation == [0,1,0] :
                    Inlet_obj = geompy.MakeBoxDXDYDZ(self.L,self.DuctL,self.H)
                    inlet_id = [27]
                    adiab_id = [3,13,31,33]
                    
                elif self.Orientation == [0,-1,0] : 
                    Inlet_obj = geompy.MakeBoxDXDYDZ(self.L,-self.DuctL,self.H)
                    inlet_id = [23]
                    adiab_id = [3,13,31,33]
                    
                geompy.TranslateDXDYDZ(Inlet_obj,self.DL,self.DW,self.DH) # Translate the Inlet into the desire position
                
                ###Create group 
                Inlet_face = geompy.CreateGroup(Inlet_obj, geompy.ShapeType["FACE"])
                geompy.UnionIDs(Inlet_face,inlet_id)
                geompy.addToStudyInFather(Inlet_obj,Inlet_face,self.__Name+"_face")
                Adiab_duct = geompy.CreateGroup(Inlet_obj,geompy.ShapeType["FACE"])
                geompy.UnionIDs(Adiab_duct,adiab_id)
                geompy.addToStudyInFather(Inlet_obj,Adiab_duct,self.__Name+"_adiab_face")
                Inlet_volume = geompy.CreateGroup(Inlet_obj, geompy.ShapeType["SOLID"])
                geompy.UnionIDs(Inlet_volume,[1])
                geompy.addToStudyInFather(Inlet_obj,Inlet_volume,self.__Name+"_volume")
                geompy.addToStudy(Inlet_obj,self.__Name)
                
                
                #export the inlet information into the class
                self.__Shapetype = "SOLID"
                self.__Geom = Inlet_obj
                self.__Group.append(Group(group=Inlet_face,name=self.__Name+"_face",type="FACE")) #Geom Face group
                self.__Group.append(Group(group=Adiab_duct,name=self.__Name+"_adiab_face",type="FACE"))
                self.__Group.append(Group(group=Inlet_volume,name=self.__Name+"_volume",type="SOLID"))
                
                
            #Detect if the inlet is a face
            elif self.DuctL==0.0 : 
                
                #generate the inlet face
                if self.Orientation == [0,0,1] or self.Orientation == [0,0,-1]:
                    Inlet_obj = geompy.MakeFaceHW(self.L, self.W, 1)

                elif self.Orientation == [0,1,0] or self.Orientation == [0,-1,0] :
                    Inlet_obj = geompy.MakeFaceHW(self.H, self.L, 3)
                
                elif self.Orientation == [1,0,0] or self.Orientation == [-1,0,0] :
                    Inlet_obj = geompy.MakeFaceHW(self.H, self.W, 2)
                    
                #Create inlet group
                inlet_id=[1]
                Inlet_face = geompy.CreateGroup(Inlet_obj, geompy.ShapeType["FACE"])
                geompy.UnionIDs(Inlet_face,inlet_id)
                geompy.addToStudyInFather(Inlet_obj,Inlet_face,self.__Name+"_face") 
                geompy.TranslateDXDYDZ(Inlet_obj,self.DL,self.DW,self.DH)
                
                #export the inlet information into the class
                self.__Shapetype = "FACE"
                self.__Geom = Inlet_obj
                self.__Group.append(Group(group=Inlet_face,name=self.__Name+"_face",type="FACE")) #Geom Face group
            
            #generate the partiton plane based on the inlet geom
            self.Generate_Partition_Plan()    
            
    #Use generic function to Generate Partition plane
    def Generate_Partition_Plan(self):
        Generate_Partition_Plan(self)  
                        
    #Function to get class information :            
    def get_Geom(self):
        return self.__Geom
    
    def get_geompy(self) :
        return self.__geompy
    
    def get_Partition_Planes(self):
        return self.__Partition_Planes
    
    def get__Group(self) :
        return self.__Group
    
    def get_Name(self):
        return self.__Name
    
    def get_Shapetype(self):
        return self.__Shapetype
    
    def set_Geom(self,geom):
        self.__Geom = geom
        
    def add_linked_object(self,item) :
        self.__linked_object.append(item)
    
    def add_Partition_Plane(self,plane):
        self.__Partition_Planes.append(plane)

#class to store all the Boxes
class Boxes():
    def __init__(self,geompy):
        self.__Names=[] #list of name of created Boxes
        self.__Boxes=[] #list of boxe object
        self.__n_boxes=0# Number of boxes
        
        #geom and mesh builder
        self.__geompy=geompy
    
    #Function to select a box with the name, box is created if not already exist
    def box(self,name):
        box_index=0
        if name not in self.__Names:
            self.__Boxes.append(Box(geompy=self.__geompy,name=name))
            self.__Names.append(name)
            self.__n_boxes += 1
        box_index=self.__Names.index(name)
        return self.__Boxes[box_index] #Return the box object
    
    #Get box names array
    def get_box_name(self):
        return self.__Names
    
    #Get boxes array
    def get_box(self):
        return self.__Boxes

#Class to manage box creation
class Box() :
    def __init__(self,geompy,name):
           #each properties is stored by an array, all array share the same index (i th box)
        self.__Name = name #Box name
        self.L= 0.0 #Box length
        self.W= 0.0 #Box width
        self.H= 0.0 #Box Height
        self.DL=0.0 #Box X translation (Origin translation)
        self.DW=0.0 #Box Y translation (Origin translation)
        self.DH=0.0 #Box Z translation (Origin translation)
        self.Tool = 'Geom' #Tool to be used for CAD
        self.__Shaper=None #Shaper object 
        self.__Geom=None #Geom geom object
        self.__Shapetype='SOLID' #type : FACE or SOLID etc
        self.__Cut = False #True if the object is used to cut another volume
        
        #array of Salome object (geom, mesh, etc ...)
        self.__Group=[] #Geom Face group
        self.__Partition_Planes=[] #Array of partition planes 
        #geompy object for consruction
        
        self.__geompy=geompy

    def set_dimension(self, 
                           L, #Length of the Box : X direction
                           W, #with of Box : Y direction
                           H, #Height of the Box Z direction
                           DL,#Box X translation
                           DW,#Box Y translation
                           DH,#Box Z translation
                           Cut#True if the object is used to cut another volume
                           ):
        self.L=L
        self.W=W
        self.H=H
        self.DL=DL
        self.DW=DW
        self.DH=DH
        self.__Cut = Cut

    #Function to generate the box object. To be used after setting the dimension.
    def Generate(self,Tool='Geom'):
        #Generation with geom method
        self.Tool = Tool
    
        if self.Tool == 'Geom' :
            self.Generate_Geom()
            
        #Generation with shaper method
        elif self.Tool == 'Shaper' :
            print('Error, Shaper CAD is not supported yet for creation of %s' %self.__Name)
            
        #Generation with other method not recognized : error
        else :
            print('Error, The tool specified is not recognize for creation of %s' %self.__Name)
        
    def Generate_Geom(self):
        geompy = self.__geompy
        
        Box = geompy.MakeBoxDXDYDZ(self.L, self.W, self.H)
        geompy.TranslateDXDYDZ(Box,
                            self.DL,
                            self.DW,
                            self.DH) #translate the box to the desired bosition
        #Create face group
        Box_face = geompy.CreateGroup(Box,geompy.ShapeType["FACE"]) #Create a new geom group
        geompy.UnionIDs(Box_face, [33,31,23, 27, 3, 13]) #Number are the default number for a basic geom box (each number is linked to a face)
        geompy.addToStudy(Box,self.__Name)
        geompy.addToStudyInFather(Box,Box_face, self.__Name+'_faces')
        
        #Create Volume group
        Box_volume = geompy.CreateGroup(Box,geompy.ShapeType["SOLID"])
        Subshape_box=geompy.SubShapeAll(Box,geompy.ShapeType["SOLID"])
        volume=[] #list of elementary volume
        for vol in Subshape_box:
            volume.append(vol)
        geompy.UnionList(Box_volume,volume)
        geompy.addToStudyInFather(Box,Box_volume,self.__Name+'_volume')

        #store Box geom object in class
        self.__Geom=Box
        
        #Store Box volume group in the Box class
        self.__Group.append(Group(group=Box_volume,name=self.__Name+"_volume",type="SOLID"))
        
        #Store Box volume group in the Box class
        self.__Group.append(Group(group=Box_volume,name=self.__Name+"_faces",type="FACE"))
        
        self.Generate_Partition_Plan()
        
    #Use generic function to Generate Partition plane
    def Generate_Partition_Plan(self):
        Generate_Partition_Plan(self)  
        
    #Function to get and set class information :            
    def get_Geom(self):
        return self.__Geom
    
    def get_geompy(self) :
        return self.__geompy
    
    def get_Partition_Planes(self):
        return self.__Partition_Planes
    
    def get__Group(self) :
        return self.__Group
    
    def get_Name(self):
        return self.__Name
    
    def get_Shapetype(self):
        return self.__Shapetype
    
    def get_cut_bool(self):
        return self.__Cut
    
    def set_Geom(self,geom) :
        self.__Geom = geom
    
    def add_Partition_Plane(self,plane):
        self.__Partition_Planes.append(plane)        

#Class to manage all the walls objects
class Walls():    
    def __init__(self,geompy,smesh):
        self.__Names=[] #list of name of created Walls
        self.__Walls = [] # list of Wall object
        self.__n_Walls=0 # Number of wall
        
        #geom and mesh builder
        self.__geompy=geompy
        self.__smesh=smesh
        
    #Function to select a wall, the wall is created if not already created
    def wall(self,name):
        wall_index=0
        if name not in self.__Names:
            self.__Walls.append(Wall(geompy=self.__geompy,smesh=self.__smesh,name=name))
            self.__Names.append(name)
            self.__n_Walls += 1
    
        wall_index=self.__Names.index(name)
        
        return self.__Walls[wall_index] #Return the wall object
    
    #Function to get the list of all wall objects
    def get_wall(self):
        return self.__Walls
    
    #Function to get the list of all wall names
    def get_wall_name(self) :
        return self.__Names    
    
#Class to manage wall creation 
class Wall():
    def __init__(self,geompy,smesh,name,dumpPath=None):
           #each properties is stored by an array, all array share the same index
        self.__Name = name #Wall name
        self.L= 0.0 #Wall Length
        self.W= 0.0 #Wall Width
        self.H= 0.0 #Wall Height
        self.DL=0.0 #Wall X translation (Origin translation)
        self.DW=0.0 #Wall Y translation (Origin translation)
        self.DH=0.0 #Wall Z translation (Origin translation)
        self.Location='Internal'
        self.Tool = 'Geom' #Tool used to create CAD, default : geom
        self.__Shaper = None #Wall Shaper Object
        self.__Geom = None #Wall Geom Object
        self.__Group=[] #Geom group
        self.__GenericGroup=[]#list of generic group set by the user
        self.__Partition_Planes=[] #Array of partition planes to be used when wall used to cut another geometry
        self.__linked_object=[] #Array of linked object
        self.__cut_boxes=[] #Array of cut inside the wall
        self.__Shapetype='SOLID' #type : FACE or SOLID etc
        self.dumpPath=dumpPath
 
                
        #mesh
        self.__mesh=Mesh(geompy=geompy,smesh=smesh,name=name,dumpPath=dumpPath) #create a mesh structure assiociated to the Wall
        
        #geompy object for consruction
        self.__geompy=geompy
        self.__smesh=smesh
        
    def setDumpPath(self,dumpPath):
        self.dumpPath=dumpPath
        self.__mesh.dumpPath=dumpPath

    def addGlobalGenericVolumeGroupName(self,group):
        """
            Define a group name for the wall volume
        """
        self.__GenericGroup.append(group)
    
    #Function to assign the Wall dimension
    def set_dimension(self, 
                           L, #Length of the Wall : X direction
                           W, #Width of the Wall : Y direction
                           H, #Height of the Wall : Z direction
                           DL,#Wall X translation
                           DW,#Wall Y translation
                           DH,#Wall Z translation
                           Location = 'Internal'
                           ):
        self.L=L
        self.W=W
        self.H=H
        self.DL=DL
        self.DW=DW
        self.DH=DH
        self.Location = Location
    
    #Function to generate the Wall object. To be used after setting the dimension.
    def Generate(self,Tool='Geom'):
        #Generation with geom method
        self.Tool = Tool
        
        if self.Tool == 'Geom' :
            self.Generate_Geom()
            
        #Generation with shaper method
        elif self.Tool == 'Shaper' :
            print('Error, Shaper CAD is not supported yet for creation of %s' %self.__Name)
            
        #Generation with other method not recognized : error
        else :
            print('Error, The tool specified is not recognize for creation of %s' %self.__Name)
    
    #Function to generate the Wall with geom method
    def Generate_Geom(self):
        if self.__Geom == None: #Generate the Wall if not already generated
            geompy=self.__geompy
            Wall=geompy.MakeBoxDXDYDZ(self.L, self.W, self.H) #Create global Wall 
            geompy.TranslateDXDYDZ(Wall,self.DL,self.DW,self.DH) #translate it to desire position
            geompy.addToStudy(Wall,self.__Name) #add the Wall in the study
            
            #Create face group
            Face_1_1 = geompy.CreateGroup(Wall,geompy.ShapeType["FACE"])
            geompy.UnionIDs(Face_1_1, [23])
            Face_1_2 = geompy.CreateGroup(Wall,geompy.ShapeType["FACE"])
            geompy.UnionIDs(Face_1_2, [27])
            Face_2_1 = geompy.CreateGroup(Wall,geompy.ShapeType["FACE"])
            geompy.UnionIDs(Face_2_1, [3])
            Face_2_2 = geompy.CreateGroup(Wall,geompy.ShapeType["FACE"])
            geompy.UnionIDs(Face_2_2, [13])
            Face_3_2 = geompy.CreateGroup(Wall, geompy.ShapeType["FACE"])
            geompy.UnionIDs(Face_3_2, [33])
            Face_3_1 = geompy.CreateGroup(Wall, geompy.ShapeType["FACE"])
            geompy.UnionIDs(Face_3_1, [31])
            All_faces = geompy.CreateGroup(Wall, geompy.ShapeType["FACE"])
            geompy.UnionIDs(All_faces, [33,31,23,27,3,13])
            
            geompy.addToStudyInFather(Wall, Face_1_1, 'face_1_1')
            geompy.addToStudyInFather(Wall, Face_1_2, 'face_1_2')
            geompy.addToStudyInFather(Wall, Face_2_1, 'face_2_1')
            geompy.addToStudyInFather(Wall, Face_2_2, 'face_2_2')
            geompy.addToStudyInFather(Wall, Face_3_1, 'face_3_1')
            geompy.addToStudyInFather(Wall, Face_3_2, 'face_3_2')
            geompy.addToStudyInFather(Wall, All_faces, 'all_faces')
      
            #store Wall geom object in class
            self.__Geom=Wall 
    
            #store geom group FACE in the wall class
            self.__Group.append(Group(group=Face_1_1,name=self.__Name+"_face_1_1",type="FACE"))     
            self.__Group.append(Group(group=Face_1_2,name=self.__Name+"_face_1_2",type="FACE"))     
            self.__Group.append(Group(group=Face_2_1,name=self.__Name+"_face_2_1",type="FACE"))     
            self.__Group.append(Group(group=Face_2_2,name=self.__Name+"_face_2_2",type="FACE"))     
            self.__Group.append(Group(group=Face_3_1,name=self.__Name+"_face_3_1",type="FACE"))     
            self.__Group.append(Group(group=Face_3_2,name=self.__Name+"_face_3_2",type="FACE"))     
            self.__Group.append(Group(group=All_faces,name=self.__Name+"_all_faces",type="FACE"))     
            
            #store geom group FACE in the associated mesh class
            self.__mesh.add_group(Group(group=Face_1_1,name=self.__Name+"_face_1_1",type="FACE"))     
            self.__mesh.add_group(Group(group=Face_1_2,name=self.__Name+"_face_1_2",type="FACE"))     
            self.__mesh.add_group(Group(group=Face_2_1,name=self.__Name+"_face_2_1",type="FACE"))     
            self.__mesh.add_group(Group(group=Face_2_2,name=self.__Name+"_face_2_2",type="FACE"))     
            self.__mesh.add_group(Group(group=Face_3_1,name=self.__Name+"_face_3_1",type="FACE"))     
            self.__mesh.add_group(Group(group=Face_3_2,name=self.__Name+"_face_3_2",type="FACE"))     
            self.__mesh.add_group(Group(group=All_faces,name=self.__Name+"_all_faces",type="FACE"))  
            
            #Generate the partition plane of the wall
            self.Generate_Partition_Plan()
            
            #Cut the wall with stored boxes
            for item in self.get_cut_boxes():
                self.Cut(item,partition=False)
                
            #Create Volume group
            Volume_Group = geompy.CreateGroup(self.__Geom,geompy.ShapeType["SOLID"])
            Wall_subshape_vol=geompy.SubShapeAll(self.__Geom,geompy.ShapeType["SOLID"])
            volume=[] #list of elementary volume
            for vol in Wall_subshape_vol:
                volume.append(vol)
            geompy.UnionList(Volume_Group,volume)
            geompy.addToStudyInFather(self.__Geom,Volume_Group,self.__Name+'_volume')
            
            #store geom group VOLUME in the wall class
            self.__Group.append(Group(group=Volume_Group,name=self.__Name+"_volume",type="SOLID"))
            #store geom group VOLUME in the associated mesh class
            self.__mesh.add_group(Group(group=Volume_Group,name=self.__Name+"_volume",type="SOLID"))
            for name in self.__GenericGroup:
                geompy.addToStudyInFather(self.__Geom,Volume_Group,name)
                self.__Group.append(Group(group=Volume_Group,name=name,type="SOLID"))
                self.__mesh.add_group(Group(group=Volume_Group,name=name,type="SOLID"))
 
            #Partition the wall with stored plane
            self.Partition()
            
    #Function to add a cut box in the wall
    def add_cut_box(self,
                        Name,
                        L, #Length of the Box : X direction
                        W, #with of Box : Y direction
                        H, #Height of the Box Z direction
                        DL,#Box X translation
                        DW,#Box Y translation
                        DH,#Box Z translation
                        other_boxes,#Name of the class object that store all the boxes
                        other_boxes_cut#True to use the created boxe to cut the main volume (eg the room)
                        ):
        
        geompy=self.__geompy#import the geomBuilder
        
        #Define a box to be stored with the general class that store all the boxes but dont generate it to avoid double boxes
        Box1 = other_boxes.box(name=Name)
        Box1.set_dimension(L=L,W=W,H=H,DL=DL,DW=DW,DH=DH,Cut=other_boxes_cut)
        
        #Create a local box for the wall which is not store with all boxes but store only inside the wall class
        Local_boxes= Boxes(geompy=geompy)
        local_box=Local_boxes.box(name=Name)
        local_box.set_dimension(L=L,W=W,H=H,DL=DL,DW=DW,DH=DH,Cut=other_boxes_cut)
        local_box.Generate()
        self.__cut_boxes.append(local_box)#store the box into the wall class     
    
    ################################
    #
    #  Purpose of the function is to add a box already specified
    #   (box cut room for instance)
    #   
    #     box <-- Input parameter
    #     
    #       Modifield self parameter
    #       
    #
    #       __cut_boxes : append the provided box
    #
    #
    #
    #
    ################################
    
    def add_cut_box_object(self,
                           box):
        self.__cut_boxes.append(box)#store the box into the wall class
    
   # set wall mesh parameter, only Hexa with local length supported for now
    def set_mesh_parameter(self,
                           type,
                           HexMeshLength):
        self.__mesh.MeshType=type
        self.__mesh.HexMeshLength=HexMeshLength
        
    # function to compute the wall mesh 
    def set_thickness_layers(self, layers):
        """Resolve conduction normally to the thin wall, keeping tangential spacing."""
        dimensions = [self.L, self.W, self.H]
        axis = min(range(3), key=dimensions.__getitem__)
        if abs(sum(layers) - dimensions[axis]) > 1.e-8 or min(layers) <= 0:
            raise ValueError("Invalid wall thickness layers")
        self.__mesh.normal_axis = axis
        self.__mesh.normal_layers = list(layers)

    def compute_mesh(self):
        self.__mesh.Geom_Solid = self.__Geom #set geometry to be meshed
        self.__mesh.linked_object = self.__linked_object
        self.__mesh.generate_mesh() #compute mesh
        self.__mesh.set_mesh_group_from_geom() #Generate mesh group from geom
        
    def export_mesh(self):
        m=self.__mesh.export_Mesh()
        return m
    
    def getSmeshObject(self):
        m=self.__mesh.mesh
        return m
    
    #Function to cut the room with an other item with geompy method
    #Generic function is used for cut
    def Cut(self,
                  item, #object to fuse the room with
                  partition=False,
                  linked_item=True): # True to partition with the item
        Cut(self,item,partition,linked_item)
        
            
    #Function to fuse the wall with an other item with geompy method
    #Generic function is used for cut
    def Cut_Geom(self,
                  item,#object to Cut the room with
                  partition):# True to partition with the item
        Cut_Geom(self,item,partition)
    
    #Function to Partition the wall with stored partition
    #Generic function is used for partition
    def Partition(self):
        Partition(self)
        
    #Function to Partition the wall with stored partition plane with geompy method
    #Generic function is used for Partition
    def Partition_Geom(self):
       Partition_Geom(self)
        
    #Function to generate partition plane
    #Use generic function to Generate Partition plane
    def Generate_Partition_Plan(self):
        Generate_Partition_Plan(self)  

    #Function to get and set class information :            
    def get_Geom(self):
        return self.__Geom
    
    def get_geompy(self) :
        return self.__geompy
    
    def get_Partition_Planes(self):
        return self.__Partition_Planes
    
    def get__Group(self) :
        return self.__Group
    
    def get_Name(self):
        return self.__Name
    
    def get_Shapetype(self):
        return self.__Shapetype
    
    def get_cut_boxes(self):
        return self.__cut_boxes
    
    def set_Geom(self,geom):
        self.__Geom = geom
        
    def add_linked_object(self,item) :
        self.__linked_object.append(item)
    
    def add_Partition_Plane(self,plane):
        self.__Partition_Planes.append(plane)        

#Class to store data required to generate mesh and associated properties
class Mesh():
    
    def __init__(self,geompy,smesh,name,dumpPath=None):
        self.Name=name #mesh name
        self.Geom_Solid=None #Geom solid from which mesh is generated
        self.linked_object=[]
        self.__Group=[] #list of geom group generated from geometry
        
        self.mesh=None #mesh object
        #properties for generate mesh (local length etc ...)
        
        self.__geompy=geompy #Geom geomBuilder
        self.__smesh=smesh #Mesh Builder
        
        self.HexMeshLength=None #Local length to be defined by user
        self.MeshType ="HEXA" #Mesh type
        self.dumpPath=dumpPath
        self.normal_axis = None
        self.normal_layers = None
    
    ##Generic function to set group properties
    def add_group(self,
                  Group,
                  ):
        self.__Group.append(Group)
     
    def set_mesh_group_from_geom(self):        
        smesh=self.__smesh #import the mesh builder
        
        #create the groups associated to the base object group
        for group in self.__Group :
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
                
                #remove from the group object stored in linked object
                for linked_obj in self.linked_object:
                    aCriterion = smesh.GetCriterion(SMESH.FACE, # type is face
                                    SMESH.FT_BelongToGeom, #Any Geom object can be 
                                    SMESH.FT_Undefined,
                                    linked_obj.get_Geom(),
                                    SMESH.FT_LogicalNOT, 
                                    SMESH.FT_LogicalAND # And condition for selection
                                    )
                    aCriteria.append(aCriterion)
                aFilter = smesh.GetFilterFromCriteria(aCriteria)
                aFilter.SetMesh(self.mesh.GetMesh())
                self.mesh.GroupOnFilter(SMESH.FACE, group.name, aFilter)
            
            
            if group.type=="SOLID" : #Detect if the group is face
                aCriterion = smesh.GetCriterion(SMESH.VOLUME, # type is face
                                                SMESH.FT_BelongToGeom, #Any Geom object can be used
                                                SMESH.FT_Undefined, # ? to be explained
                                                group.group,
                                                SMESH.FT_Undefined,
                                                SMESH.FT_LogicalAND # And condition for selection
                                                );
                aCriteria.append(aCriterion)
                
                #remove from the group object stored in linked object
                for linked_obj in self.linked_object:
                    aCriterion = smesh.GetCriterion(SMESH.VOLUME, # type is face
                                        SMESH.FT_BelongToGeom, #Any Geom object can be 
                                        SMESH.FT_Undefined,
                                        linked_obj.get_Geom(),
                                        SMESH.FT_LogicalNOT, # ? to be explained
                                        SMESH.FT_LogicalAND # And condition for selection
                                        )
                    aCriteria.append(aCriterion)
                
                aFilter = smesh.GetFilterFromCriteria(aCriteria)
                aFilter.SetMesh(self.mesh.GetMesh())
                self.mesh.GroupOnFilter(SMESH.VOLUME, group.name, aFilter)
                
        #create the groups for linked object associated to the main object       
        for linked_obj in self.linked_object:
            for group in linked_obj.get__Group():
                aCriteria=[]
                if group.type == 'SOLID' :
                    aCriterion = smesh.GetCriterion(SMESH.VOLUME, # type is face
                                        SMESH.FT_BelongToGeom, #Any Geom object can be 
                                        SMESH.FT_Undefined,
                                        group.group,
                                        SMESH.FT_Undefined, # ? to be explained
                                        SMESH.FT_LogicalAND # And condition for selection
                                        )
                    aCriteria.append(aCriterion)
                    aFilter = smesh.GetFilterFromCriteria(aCriteria)
                    aFilter.SetMesh(self.mesh.GetMesh())
                    self.mesh.GroupOnFilter(SMESH.VOLUME, group.name, aFilter) 
                elif group.type == 'FACE' :
                    aCriterion = smesh.GetCriterion(SMESH.FACE, # type is face
                                        SMESH.FT_BelongToGeom, #Any Geom object can be 
                                        SMESH.FT_Undefined,
                                        group.group,
                                        SMESH.FT_Undefined, # ? to be explained
                                        SMESH.FT_LogicalAND # And condition for selection
                                        )
                    aCriteria.append(aCriterion)
                    aFilter = smesh.GetFilterFromCriteria(aCriteria)
                    aFilter.SetMesh(self.mesh.GetMesh())
                    self.mesh.GroupOnFilter(SMESH.FACE, group.name, aFilter) 
        
        #Create a group composed by all the volume
        Volume_all = self.mesh.CreateEmptyGroup( SMESH.VOLUME, self.Name + '_volume_all')
        Volume_all.AddFrom(self.mesh.GetMesh())
        

    #funtion to generate a mesh from a given geometry
    def generate_mesh(self):
        smesh = self.__smesh
        if self.MeshType == "HEXA" and self.HexMeshLength != None:
            mesh = smesh.Mesh(self.Geom_Solid) #select geometry to mesh
            Regular_1D = mesh.Segment()
            #Set Hex mesh parameters
            Local_Length_1 = Regular_1D.LocalLength(self.HexMeshLength,None,1e-007)
            if self.normal_layers is not None:
                geompy = self.__geompy
                total = sum(self.normal_layers)
                points = []
                current = 0.0
                for layer in self.normal_layers[:-1]:
                    current += layer
                    points.append(current / total)
                count = 0
                for edge in geompy.ExtractShapes(self.Geom_Solid, geompy.ShapeType["EDGE"], True):
                    vertices = geompy.ExtractShapes(edge, geompy.ShapeType["VERTEX"], True)
                    if len(vertices) != 2:
                        continue
                    a, b = [geompy.PointCoordinates(v) for v in vertices]
                    delta = [abs(x-y) for x, y in zip(a, b)]
                    if (abs(delta[self.normal_axis] - total) < 1.e-8
                            and all(delta[k] < 1.e-8 for k in range(3) if k != self.normal_axis)):
                        mesh.Segment(geom=edge).FixedPoints1D(points, [1] * len(self.normal_layers))
                        count += 1
                if count == 0:
                    raise RuntimeError("No wall-normal edges found for " + self.Name)
            Quadrangle_2D = mesh.Quadrangle(algo=smeshBuilder.QUADRANGLE)
            Hexa_3D = mesh.Hexahedron(algo=smeshBuilder.Hexa)
            
            #compute mesh and display it in gui
            isDone = mesh.Compute()
            if not isDone:
                raise RuntimeError("SALOME mesh.Compute failed for " + self.Name)
            smesh.SetName(mesh.GetMesh(), self.Name)
            self.mesh = mesh #update mesh object in class
            

            
    def export_Mesh(self):
        filename=os.path.join(self.dumpPath,
                              self.Name+'.med')
        filename=os.path.abspath(filename)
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
            
    
