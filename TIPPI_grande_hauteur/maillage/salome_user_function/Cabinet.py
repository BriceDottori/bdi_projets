import time
import math
import os

class Cabinets_model() :
    def __init__(self,geompy,smesh):
        self.__Names=[] #list of name of created cabinet models
        self.__Cabinets_model = [] # list of Cabinet model object
        self.__n_Cabinets_model=0 # Number of cabinet model
        
        #geom and mesh builder
        self.__geompy=geompy
        self.__smesh=smesh
        
    #Function to select a Cabinet_model, the model is created if not already existed
    def cabinet_model(self,name):
        cabinet_model_index=0
        if name not in self.__Names:
            self.__Cabinets_model.append(Cabinet_model(geompy=self.__geompy,smesh=self.__smesh,name=name))
            self.__Names.append(name)
            self.__n_Cabinets_model= 1
    
        cabinet_model_index=self.__Names.index(name)
        
        return self.__Cabinets_model[cabinet_model_index] #Return the cabinet model object
    
    #Function to get the list of all Cabinet model objects
    def get_Cabinets_model(self):
        return self.__Cabinets_model
    
    #Function to get the list of all Cabinet names
    def get_Cabinets_model_names(self) :
        return self.__Names   

class Cabinet_model() :
    def __init__(self,geompy,smesh,name):
        self.__Name = name #Cabinet model name
        self.Cabinet_created = [] #Store all the cabinet created with this model
        self.n_Cabinet_created = 0 # Number of cabinet created with this model 
        self.L= 0.0 #Cabinet Length
        self.W= 0.0 #Cabinet Width
        self.H= 0.0 #Cabinet Height
        self.Thickness = 0.06 #Thickness of the casing
        self.Emitter_decal_casing_l = 0.1 #Distance between the casing and the emitter along x 
        self.Emitter_decal_casing_w = 0.1 # Distance between the casing and the emitter along y 
        self.Emitter_decal_casing_h = 0.1 # Distance between the casing and the emitter along z
        self.Emitter_i =1 #Number of elementary emitter along x
        self.Emitter_j =1 #Number of elementary emitter along y 
        self.Emitter_k =1 #Number of elementary emitter along z
        self.Emitter_cut = False # True to had a hole inside the emitter
        self.Cable_column_l = 0.0 # if > 0, create a cable column at the left side of the cabinet
        self.grid_i = 0 # if > 0 , create drawers, grid_i is the nmber of grid between drawer along x
        self.grid_j = 0 # if > 0 , create drawers, grid_j is the nmber of grid between drawer along y
        self.grid_l = 0.0 #length of elementary grid along x
        self.grid_w = 0.0 #length of elementary grid along y 
        self.Inlet_pct_l = 0.0 # Inlet of the cabinet dimension in % of th total length of the cabinet
        self.Inlet_pct_h = 0.0 # Inlet of the cabinet dimension in % of the total length of the cabinet
        self.Inlet_position = 1 # 0 : front , 1 : bot
        self.Outlet_pct_l = 0.0 # Outlet of the cabinet dimension in % of the total length of the cabinet
        self.Outlet_pct_w = 0.0 # Outlet of the cabinet dimension in % of the total length of the cabinet
        self.Outlet_position = 1  # 0:top , 1:front , 2:right , 3:left, 4:behind
        
        #Store model element inside the model class
        self.Inlet = None 
        self.Outlet = None
        self.Emitter = None
        self.Cabinet_external = None
        self.Enveloppe = None
        self.Enveloppe_partition = None
        self.Air_domain_inside_partition = None
        self.Cabinet_internal = None
        self.Cable_column = None
        self.Drawer_list = []
        self.Grid_cable_column_list = []
        self.Grid_drawer_list = []
        self.Plate_partition = None
        self.Exchange_grid = None
        self.external_L = None
        self.external_W = None
        self.external_H = None
        
        self.Tool = 'Geom' #Tool used to create CAD, default : geom
        self.__Shaper = None #Wall Shaper Object
        self.__Geom = None #Wall Geom Object
        self.__Group=[] #Geom group
        self.__Partition_Planes=[] #Array of partition planes to be used when wall used to cut another geometry
        self.__linked_object=[] #Array of linked object
        self.__cut_boxes=[] #Array of cut inside the wall
        self.__Shapetype='SOLID' #type : FACE or SOLID etc
                
        #geompy object for consruction
        self.__geompy=geompy
        self.__smesh=smesh
        
        #array of created meshes
        self.__meshes=Meshes()
        self.__dumpPath=''
        
    def setDumpPath(self,dumpPath):
        dumpPath=os.path.join(dumpPath,
                              self.__Name)
        try:
            os.makedirs(dumpPath)
        except:
            pass
        self.__dumpPath=dumpPath
        
    def export_meshes(self):
        m_l=self.__meshes.dumpMeshes()
        
        return m_l

    def getMeshes(self):
        return self.__meshes
        
    def set_dimension(self,
                       L, # Cabinet Length
                       W, # Cabinet Width
                       H, # Cabinet Height
                       Thickness, # Thickness of the casing
                       Emitter_decal_casing_l, # Distance between the casing and the emitter along x
                       Emitter_decal_casing_w, # Distance between the casing and the emitter along y 
                       Emitter_decal_casing_h, # Distance between the casing and the emitter along z
                       Emitter_i,#Number of elementary emitter along x 
                       Emitter_j,#Number of elementary emitter along y
                       Emitter_k,#Number of elementary emitter along z 
                       Emitter_cut,# True to have ahole inside the emitter 
                       Cable_column_l,# if > 0, create a cable column at the left 
                       grid_i, # if > 0 create drawers, grid_i is the number of grid between drawer along x
                       grid_j, # > 0 create drawers, grid_j is the number of grid between drawer along y
                       grid_l, #Length of elementary grid along x
                       grid_w, #Length of elementary grid along y
                       Inlet_pct_l, # Inlet of the cabinet dimension in % of the total length of the cabinet
                       Inlet_pct_h, # Inlet of the cabinet dimensio in % of the total length of the cabinet
                       Inlet_position, # 0 : front , 1 : bot
                       Outlet_pct_l,# Outlet of the cabinet dimension in % of the total length of the cabinet
                       Outlet_pct_w,# Outlet of the cabinet dimension in % of the total length of the cabinet
                       Outlet_position):# 0:top , 1:front , 2:right , 3:left, 4:behind 
        
        self.L= L #Cabinet Length
        self.W= W #Cabinet Width
        self.H= H #Cabinet Height
        self.Thickness = Thickness #Thickness of the casing 
        self.Emitter_decal_casing_l = Emitter_decal_casing_l #DIstance between the casing and the emitter along x 
        self.Emitter_decal_casing_w = Emitter_decal_casing_w # Distance between the casing and the emitter along y
        self.Emitter_decal_casing_h = Emitter_decal_casing_h # Distance between the casing and the emitter along z
        self.Emitter_i = Emitter_i # Number of elementary emitter along x
        self.Emitter_j = Emitter_j # Number of elementary emitter along y
        self.Emitter_k = Emitter_k # Number of elementary emitter along z
        self.Emitter_cut = Emitter_cut # True to have a hole inside the emitter
        self.Cable_column_l = Cable_column_l # if >0, create a cable colum at the left side of the cabinet
        self.grid_i = grid_i # if > 0 create drawers, grid_i is the number of grid between drawer along x
        self.grid_j = grid_j # if >0 create drawers, grid_j is the number of grid between drawer along y 
        self.grid_l = grid_l # length of elementary grid along x
        self.grid_w = grid_w # length of elementary dgrid along y 
        self.Inlet_pct_l = Inlet_pct_l #Inlet of the cabinet dimension in % of the total length of the cabinet
        self.Inlet_pct_h = Inlet_pct_h #Inlet of the cabinet dimension in % of the total length of the cabinet 
        self.Inlet_position = Inlet_position # 0 : front, 1 : bot
        self.Outlet_pct_l = Outlet_pct_l # Outlet of the cabinet dimension in % of the total length of the cabinet
        self.Outlet_pct_w = Outlet_pct_w # Outlet of the cabinet dimension in % of the total length
        self.Outlet_position = Outlet_position # # 0:top , 1:front , 2:right , 3:left, 4:behind

    def Create_model(self) :
        #Generation with geom method
        if self.Tool == 'Geom' :
            self.Create_model_geom()
            
        #Generation with shaper method
        elif self.Tool == 'Shaper' :
            print('Error, Shaper CAD is not supported yet for creation of %s' %self.__Name)
            
        #Generation with other method not recognized : error
        else :
            print('Error, The tool specified is not recognize for creation of %s' %self.__Name)
    
    def Create_model_geom(self) :
        
        geompy=self.__geompy
        
        #Creation of the internal cabinet
        Cabinet_DL = self.Thickness 
        Cabinet_DW = self.Thickness 
        Cabinet_DH = self.Thickness
        Cabinet_internal = geompy.MakeBoxDXDYDZ(self.L,self.W,self.H)
        geompy.TranslateDXDYDZ(Cabinet_internal,Cabinet_DL,Cabinet_DW,Cabinet_DH)
        geompy.addToStudy(Cabinet_internal, self.__Name + '_Cabinet_internal_base')
        
        #Creation of the Cabinet_external
        Cabinet_external_L=self.L+2*self.Thickness
        Cabinet_external_W=self.W+2*self.Thickness
        Cabinet_external_H=self.H+2*self.Thickness
        Cabinet_external_DL = 0
        Cabinet_external_DW = 0
        Cabinet_external_DH = 0
        
        Cabinet_external = geompy.MakeBoxDXDYDZ(Cabinet_external_L,Cabinet_external_W,Cabinet_external_H )
        geompy.TranslateDXDYDZ(Cabinet_external,Cabinet_external_DL,Cabinet_external_DW,Cabinet_external_DH)
        geompy.addToStudy(Cabinet_external, self.__Name + '_Cabinet_external_base')

        ###Emitter
        Emitter_dl = []
        Emitter_dw = []
        Emitter_dh = []
        Emitter2 = []
        
        Emitter_ni = self.Emitter_i*2-1
        Emitter_nj = self.Emitter_j*2-1
        Emitter_nk = self.Emitter_k*2-1
        
        Emitter_W = self.W-self.Emitter_decal_casing_w*2
        if self.Cable_column_l > 0.001 : 
            Emitter_L = self.L-(self.Cable_column_l+self.self.Thickness)-self.Emitter_decal_casing_l*2
        else : 
            Emitter_L = self.L-self.Emitter_decal_casing_l*2
            
        Emitter_H = self.H-self.Emitter_decal_casing_h*2
        Emitter_l = Emitter_L/(self.Emitter_i*2-1)
        Emitter_w = Emitter_W/(self.Emitter_j*2-1)
        Emitter_h = Emitter_H/(self.Emitter_k*2-1)
        
        Volume_drawer = []
        Drawer_list = []
        
        if self.Cable_column_l > 0 : 
            Drawer_l = self.L-self.Cable_column_l-self.Thickness
        else : 
            Drawer_l = self.L
        Drawer_w = self.W 
        Drawer_h = (self.H - ((self.Emitter_k-1)*self.Thickness))/self.Emitter_k
        
        Drawer_DL = self.Thickness * 2 + self.Cable_column_l
        Drawer_DW = self.Thickness
        Drawer_DH = self.Thickness
        Drawer_dh = Drawer_h + self.Thickness
        
        for p in range (0,Emitter_ni) :
            if self.Cable_column_l > 0.001 :
                Emitter_dl.append(self.Cable_column_l+(self.L-(self.Cable_column_l + self.Thickness) - Emitter_L)/2 + Emitter_l*p*2 + self.Thickness*2)
            else : 
                Emitter_dl.append((self.L- Emitter_L)/2 + Emitter_l*p*2 + self.Thickness)
            p = p + 2
        
        for p in range (0,Emitter_nj) :
            Emitter_dw.append((self.W-Emitter_W)/2 +self.Thickness + Emitter_w*p*2)
            p = p + 2
        
        for p in range (0,Emitter_nk) : 
            Emitter_dh.append(self.Thickness + (Drawer_h-Emitter_h)/2 + (Drawer_h + self.Thickness)*p)
            
        a1=0
        b1=0
        c1=0
        
        Emitter_plane_k = []
        Exchange_grid1 = []
        Exchange_grid_plane = []
        Plate = []
        Grid_cable_column_list = []
        Grid_drawer_list = []
        
        
        for i in range (0,self.Emitter_k):
            Drawer1 = geompy.MakeBoxDXDYDZ(Drawer_l,Drawer_w,Drawer_h)
            geompy.TranslateDXDYDZ(Drawer1,Drawer_DL, Drawer_DW, Drawer_DH + Drawer_dh*i)
            Drawer_list.append(Drawer1)
        
        if self.Cable_column_l > 0 :
            Cable_column = geompy.MakeBoxDXDYDZ(self.Cable_column_l,self.W,self.H)
            geompy.TranslateDXDYDZ(Cable_column,self.Thickness,self.Thickness,self.Thickness)
            geompy.addToStudy(Cable_column,self.__Name + '_Cable_column')
            Plate0 = geompy.MakeBoxDXDYDZ(self.Thickness,self.W,self.H)
            geompy.TranslateDXDYDZ(Plate0,Cabinet_DL+self.Cable_column_l,Cabinet_DW,self.Thickness)
            for p3 in range (0,self.Emitter_k) :
                Plate_hole1 = geompy.MakeBoxDXDYDZ(self.Thickness,self.W-2*self.Thickness,Emitter_h/3)
                geompy.TranslateDXDYDZ(Plate_hole1,Cabinet_DL+self.Cable_column_l,Cabinet_DW+self.Thickness,self.Thickness+ Drawer_h/2 -Emitter_h/6 + Drawer_dh * p3)
                Exchange_grid1.append(Plate_hole1)
                Plate0 = geompy.MakeCutList(Plate0,[Plate_hole1])
                Grid_cable_column_list.append(Plate_hole1)
            geompy.addToStudy(Plate0,self.__Name + '_Plate_0_base')
            Plate.append(Plate0)
        else :
            Cable_column = 0
            
        for p1 in range (0,self.Emitter_i) :
            a1=a1+1
            b1=0
            for p2 in range (0, self.Emitter_j):
                b1=b1+1
                c1=0
                for p3 in range (0,self.Emitter_k) :
                    c1=c1+1
                    Emitter1 = geompy.MakeBoxDXDYDZ(Emitter_l,Emitter_w, Emitter_h)
                    if self.Emitter_cut == 1 :
                        Cut_Emitter1 = geompy.MakeBoxDXDYDZ(Emitter_l*2/3,Emitter_w*2/3,Emitter_h)
                        geompy.TranslateDXDYDZ(Cut_Emitter1,Emitter_l/6,Emitter_w/6,0)
                        Fuse_Emitter1 = geompy.MakeBoxDXDYDZ(Emitter_l/3,Emitter_w/3,Emitter_h)
                        geompy.TranslateDXDYDZ(Fuse_Emitter1,Emitter_l*1/3,Emitter_w*1/3,0)
                        Emitter1 = geompy.MakeCutList(Emitter1,[Cut_Emitter1])
                        Emitter1 = geompy.MakeFuseList([Emitter1,Fuse_Emitter1])
                    geompy.TranslateDXDYDZ(Emitter1,Emitter_dl[p1],Emitter_dw[p2],Emitter_dh[p3])
                    Emitter2.append(Emitter1)
                    if ((a1 == b1) and (b1 == c1)) or (((a1 > self.Emitter_j) or (a1 > self.Emitter_k)) and ((b1 == 1) and (c1 == 1))) or (((b1 > self.Emitter_i) or (b1 > self.Emitter_k)) and ((a1 == 1) and (c1 == 1))) or (((c1 > self.Emitter_i) or (c1 > self.Emitter_j)) and ((a1 == 1) and (b1 == 1))):
                        Emitter_plane = geompy.ExtractShapes(Emitter1, geompy.ShapeType["FACE"], True)
                        for face in Emitter_plane :
                            Emitter_plane_k.append(geompy.MakeFaceObjHW(face, 10, 10))
        
        grid_dl =[]
        grid_dw = []

        grid_ni = self.grid_i * 2 - 1
        grid_nj = self.grid_j * 2 - 1
        
        for p in range (0,self.grid_i) : 
            grid_dl.append((self.Cable_column_l+self.Thickness) + ((self.L-self.Cable_column_l-self.Thickness-self.grid_l*self.grid_i)/(self.grid_i+1)*(p+1)) + self.grid_l*p)
        for p in range (0,self.grid_j) : 
            grid_dw.append(((self.W-self.grid_w*self.grid_j)/(self.grid_j+1)*(p+1)) + self.grid_w*p)
                                
        for p3 in range (0,self.Emitter_k-1) :
            Plane1=geompy.MakeBoxDXDYDZ(self.L-self.Cable_column_l,self.W,self.Thickness)
            geompy.TranslateDXDYDZ(Plane1,Cabinet_DL+self.Cable_column_l,Cabinet_DW, Drawer_dh*(p3+1))
            for p1 in range (0,self.grid_i) :
                for p2 in range(0,self.grid_j) : 
                    Plane2=geompy.MakeBoxDXDYDZ(self.grid_l,self.grid_w,self.Thickness)
                    geompy.TranslateDXDYDZ(Plane2,Cabinet_DL+grid_dl[p1],Cabinet_DW+grid_dw[p2], Drawer_dh*(p3+1))
                    Plane1 = geompy.MakeCutList(Plane1,[Plane2])
                    Exchange_grid1.append(Plane2)
                    Grid_drawer_list.append(Plane2)
            Plate.append(Plane1)
            
        Emitter = geompy.MakeFuseList(Emitter2)
        del Emitter2
        Exchange_grid = geompy.MakeFuseList(Exchange_grid1)
        geompy.addToStudy(Exchange_grid,self.__Name + '_Exchange_grid_base')
        geompy.addToStudy(Emitter,self.__Name + '_Emitter_base')
        
        try :
            Exchange_grid_plane1 = geompy.ExtractShapes(Exchange_grid, geompy.ShapeType["FACE"], True)
            for face2 in Exchange_grid_plane1 :
                Exchange_grid_plane.append(geompy.MakeFaceObjHW(face2, 5, 5))
        except:
            pass
        ##Inlet
        
        if self.Inlet_position == 0 :
            Inlet_L = self.Inlet_pct_l * self.L
            Inlet_W = self.Thickness
            Inlet_H = self.Inlet_pct_h * self.H
            Inlet_DL = self.Thickness + (self.L - Inlet_L)/2
            Inlet_DW = 0
            Inlet_DH = self.Thickness * 2
            
        elif self.Inlet_position == 1 : 
            Inlet_L = self.Inlet_pct_l * self.L
            Inlet_W = self.Inlet_pct_h * self.W
            Inlet_H = self.Thickness
            Inlet_DL = self.Thickness + (self.L - Inlet_L)/2 
            Inlet_DW = self.Thickness + (self.W - Inlet_W)/2 
            Inlet_DH = 0 

        Inlet = geompy.MakeBoxDXDYDZ(Inlet_L,Inlet_W,Inlet_H)
        geompy.TranslateDXDYDZ(Inlet,Inlet_DL,Inlet_DW,Inlet_DH)
        geompy.addToStudy(Inlet, self.__Name + '_Inlet_base')
        
        Inlet_cabinet = geompy.CreateGroup(Inlet, geompy.ShapeType["FACE"])
        geompy.UnionIDs(Inlet_cabinet, [23])
        geompy.addToStudyInFather(Inlet,Inlet_cabinet,self.__Name + '_Inlet_cabinet_base')
        
        Inlet_Face = geompy.ExtractShapes(Inlet, geompy.ShapeType["FACE"], True)
        Inlet_Face_k = Inlet_Face
        k = 0
        
        Plane_Inlet = []
        for face in Inlet_Face_k :
            Inlet_Face_k[k] = face
            Plane_Inlet1 = geompy.MakePlaneFace(Inlet_Face_k[k], 10)
            Plane_Inlet.append(Plane_Inlet1)
            k = k+1
        
        ##Outlet
        
        if self.Outlet_position == 0 :
        
            Outlet_L = self.L * self.Outlet_pct_l
            Outlet_W = self.W * self.Outlet_pct_w
            Outlet_H = self.Thickness

            Outlet_DL = self.Thickness + (self.L - Outlet_L)/2 
            Outlet_DW = self.Thickness + (self.W - Outlet_W)/2 
            Outlet_DH = self.H + self.Thickness 
            
        elif self.Outlet_position == 1 :
        
            Outlet_L = self.L * self.Outlet_pct_l
            Outlet_W = self.Thickness
            Outlet_H = self.H * self.Outlet_pct_w
        
            Outlet_DL = self.Thickness + (self.L - Outlet_L)/2 
            Outlet_DW = 0
            Outlet_DH =  self.H - Outlet_H

        elif self.Outlet_position == 2 :
        
            Outlet_L = self.Thickness
            Outlet_W = self.W * self.Outlet_pct_l
            Outlet_H = self.H * self.Outlet_pct_w
        
            Outlet_DL = self.Thickness + self.L 
            Outlet_DW = self.Thickness + (self.W - Outlet_W)/2 
            Outlet_DH = self.H - Outlet_H
            
        elif self.Outlet_position == 3 :
        
            Outlet_L = self.Thickness
            Outlet_W = self.W * self.Outlet_pct_l
            Outlet_H = self.H * self.Outlet_pct_w
        
            Outlet_DL = 0 
            Outlet_DW = self.Thickness + (self.W - Outlet_W)/2 
            Outlet_DH = self.H - Outlet_H
            
        elif self.Outlet_position == 4 :
            
            Outlet_L = self.L * self.Outlet_pct_l
            Outlet_W = self.Thickness
            Outlet_H = self.H * self.Outlet_pct_w
        
            Outlet_DL = self.Thickness + (self.L - Outlet_L)/2 
            Outlet_DW = self.W + self.Thickness 
            Outlet_DH =  self.H - Outlet_H

        Outlet = geompy.MakeBoxDXDYDZ(Outlet_L,Outlet_W, Outlet_H)
        geompy.TranslateDXDYDZ(Outlet,Outlet_DL,Outlet_DW,Outlet_DH)
        geompy.addToStudy(Outlet, self.__Name + '_Outlet_base')

        Outlet_cabinet = geompy.CreateGroup(Outlet, geompy.ShapeType["FACE"])
        geompy.UnionIDs(Outlet_cabinet, [33])
        geompy.addToStudyInFather(Outlet,Outlet_cabinet,self.__Name + '_Outlet_cabinet_base')
        
        Plane_Outlet = []
        Outlet_Face = geompy.ExtractShapes(Outlet, geompy.ShapeType["FACE"], True)
        Outlet_Face_k = Outlet_Face
        k = 0
        for face in Outlet_Face_k :
            Outlet_Face_k[k] = face
            Plane_Outlet1 = geompy.MakePlaneFace(Outlet_Face_k[k], 10)
            Plane_Outlet.append(Plane_Outlet1)
            k = k+1
            
        ## Creation of the solid_inside ( plate )
        
        Plate_partition = geompy.MakeFuseList(Plate)
        for l in Exchange_grid_plane :
            Plate_partition = geompy.MakePartition([Plate_partition],[l])
        
        ## Creation of the enveloppe of the cabinet
        Enveloppe = geompy.MakeCutList(Cabinet_external, [Cabinet_internal,Inlet,Outlet], True)
        geompy.addToStudy(Enveloppe, self.__Name + '_Enveloppe_base')

        ## Creation of the air Domain inside the cabinet
        Air_domain_inside = geompy.MakeFuseList([Cabinet_internal, Inlet, Outlet], True, True)
        geompy.addToStudy(Air_domain_inside, self.__Name + '_Air_domain_inside_base')
        
        #Air_inside_partition
        Air_inside_Face = geompy.ExtractShapes(Air_domain_inside, geompy.ShapeType["FACE"], True)
        Air_inside_Face_k = []
        k = 0
        for face in Air_inside_Face :
            Air_inside_Face_k.append(geompy.MakeFaceObjHW(face, 10, 10))
            k = k+1
            
        Air_domain_inside_partition = Air_domain_inside
        
        tmps1 = time.time()
        if Plate != [] :
            Air_domain_inside_partition = geompy.MakeCutList(Air_domain_inside_partition, [Emitter]+Plate, True)
        else :
            Air_domain_inside_partition = geompy.MakeCutList(Air_domain_inside_partition, [Emitter], True)
        tmps2=time.time()-tmps1
        print('air_plate =%f s' %tmps2)	
        
        tmps1 = time.time()
        for l in Air_inside_Face_k :
            Air_domain_inside_partition = geompy.MakePartitionNonSelfIntersectedShape([Air_domain_inside_partition],[l])
        tmps2=time.time()-tmps1
        print('air_air =%f s' %tmps2)	
        
        tmps1 = time.time()
        for l in Emitter_plane_k :
            Air_domain_inside_partition = geompy.MakePartitionNonSelfIntersectedShape([Air_domain_inside_partition],[l])
        tmps2=time.time()-tmps1
        print('air_emitter =%f s' %tmps2)	
        
        tmps1 = time.time()	
        for l in Exchange_grid_plane :
            Air_domain_inside_partition = geompy.MakePartitionNonSelfIntersectedShape([Air_domain_inside_partition],[l])
        geompy.addToStudy(Air_domain_inside_partition,self.__Name + '_Air_domain_inside_partition_base')
        tmps2=time.time()-tmps1
        print('air_exchange_grid =%f s' %tmps2)	
        
        tmps1 = time.time()	
        #Emitter_partition
        for l in Emitter_plane_k :
            Emitter = geompy.MakePartitionNonSelfIntersectedShape([Emitter],[l])
        geompy.addToStudy(Emitter, self.__Name + '_Emitter_base')
        tmps2=time.time()-tmps1
        print('emitter_emitter =%f s' %tmps2)	
        
        tmps1 = time.time()	
        #Enveloppe_partition
        Plane_enveloppe1=[]
        Enveloppe_Face = geompy.ExtractShapes(Enveloppe, geompy.ShapeType["FACE"], True)
        Enveloppe_Face_k = Enveloppe_Face
        k = 0
        for face in Enveloppe_Face_k :
            Enveloppe_Face_k[k] = face
            Plane_enveloppe = geompy.MakePlaneFace(Enveloppe_Face_k[k], 50)
            Plane_enveloppe1.append(Plane_enveloppe)
            k = k+1
        Enveloppe_partition = geompy.MakePartitionNonSelfIntersectedShape([Enveloppe], Plane_enveloppe1)
        geompy.addToStudy(Enveloppe_partition,self.__Name + '_Enveloppe_partition_base')
        
        tmps2=time.time()-tmps1
        print('enveloppe =%f s' %tmps2)	
        
        self.Inlet = Inlet
        self.Outlet = Outlet
        self.Emitter = Emitter
        self.Cabinet_external = Cabinet_external
        self.Enveloppe = Enveloppe
        self.Enveloppe_partition = Enveloppe_partition
        self.Air_domain_inside_partition = Air_domain_inside_partition
        self.Cabinet_internal = Cabinet_internal
        self.Cable_column = Cable_column
        self.Drawer_list = Drawer_list
        self.Grid_cable_column_list = Grid_cable_column_list
        self.Grid_drawer_list = Grid_drawer_list

        try :
            self.Plate_partition = Plate_partition
        except : 
            pass
        try : 
            self.Exchange_grid = Exchange_grid
        except :
            pass
        self.Cabinet_external_L = Cabinet_external_L
        self.Cabinet_external_W = Cabinet_external_W
        self.Cabinet_external_H = Cabinet_external_H

    def Generate_cabinet(self,
                    DL_room,
                    DW_room,
                    DH_room,
                    n_cabinet,
                    Distance_var,
                    btb,
                    angle,
                    Solid_mesh,
                    n_cells_inside,
                    n_cells_outside,
                    Outside_mesh,
                    H_air_out,
                    other_boxes) :
        geompy=self.__geompy
        
        i=0
        istart = self.n_Cabinet_created
        self.n_Cabinet_created = self.n_Cabinet_created + n_cabinet
        
        Plane_Cabinet_external1 = []
        Plane_enveloppe_room = []
        Plane_external_air = []
        Inlet = self.Inlet
        Outlet = self.Outlet
        Emitter = self.Emitter 
        Cabinet_external = self.Cabinet_external
        Enveloppe = self.Enveloppe
        Enveloppe_partition = self.Enveloppe_partition
        Air_domain_inside_partition = self.Air_domain_inside_partition
        try :
            Plate_partition = self.Plate_partition
        except : 
            pass
        try : 
            Exchange_grid = self.Exchange_grid
        except :
            pass

        Cabinet_L = self.L
        Cabinet_W = self.W
        Cabinet_H = self.H
        Cabinet_Thickness = self.Thickness
        Cabinet_external_L = self.Cabinet_external_L
        Cabinet_external_W = self.Cabinet_external_W
        Cabinet_external_H = self.Cabinet_external_H
        Cabinet_internal = self.Cabinet_internal
        Cable_column = self.Cable_column
        Drawer_list = self.Drawer_list
        Grid_cable_column_list = self.Grid_cable_column_list
        Grid_drawer_list = self.Grid_drawer_list

        O = geompy.MakeVertex(0, 0, 0)
        OX = geompy.MakeVectorDXDYDZ(1, 0, 0)
        OY = geompy.MakeVectorDXDYDZ(0, 1, 0)
        OZ = geompy.MakeVectorDXDYDZ(0, 0, 1)

        ###Geometry info
        n=n_cabinet # nombre of cabinet to create
        angle_rotate = angle*math.pi/180.0
        d=(Cabinet_L+2*Cabinet_Thickness) + Distance_var #distance to moove the cabinet from the previous one
        #Inside_Mesh=(Cabinet_W/2)/(n_cells_inside) ### size of the mesh inside the cabinet
        Inside_Mesh=min([self.Emitter_decal_casing_l,self.Emitter_decal_casing_w,self.Emitter_decal_casing_h])/n_cells_inside ### size of the mesh inside the cabine

        if Outside_mesh == '' :
            Outside_mesh1 = Inside_Mesh
        else :
            Outside_mesh1 = Outside_mesh
            
        outside_size = n_cells_outside*Outside_mesh1 #size of the outside air to mesh around the cabinet

        if H_air_out == '' :
            H_air_out1 = 2*n_cells_outside*Outside_mesh1
        else :
            H_air_out1 = H_air_out

        if (Solid_mesh < 0.000001) or (Solid_mesh == '') :
            Mesh_solid = False
        else : 
            Mesh_solid = True
            
            ### Calculation of the distance to moove the cabinet to have the right insertion in the room model. 
            ### The distance to moove the cabinets (DL,DW) depends on the rotation and if the option back to back is activate 

        DH = DH_room
        if angle == 0 :  
            DL = DL_room
            DW = DW_room
        elif angle ==180 :
            DL = -DL_room
            DW = -DW_room
        elif angle == 90 :
            DL = DW_room
            DW = -DL_room
        elif (angle == 270)\
        or (angle == -90) :
            DL = -DW_room
            DW = DL_room
            
        if btb == True :
            if angle == 90 :										
                DL1 = Cabinet_W*2+Cabinet_Thickness*4
                DW1 = 0
            elif angle == 180 :
                DL1 = n*(Cabinet_L+Cabinet_Thickness*2)+(n-1)*Distance_var
                DW1 = Cabinet_W*2+Cabinet_Thickness*4
            elif (angle == 270)\
            or (angle == -90) :
                DL1 = 0
                DW1 = n*(Cabinet_L+Cabinet_Thickness*2)+(n-1)*Distance_var
            elif angle == 0 :
                DL1 = 0
                DW1= 0
        else :
            
            if angle == 90 :										
                DL1 = Cabinet_W+Cabinet_Thickness*2
                DW1 = 0
            elif angle == 180 :
                DL1 = n*(Cabinet_L+Cabinet_Thickness*2)+(n-1)*Distance_var
                DW1 = Cabinet_W+Cabinet_Thickness*2
            elif (angle == 270)\
            or (angle == -90) :
                DL1 = 0
                DW1 = n*(Cabinet_L+Cabinet_Thickness*2)+(n-1)*Distance_var
            elif angle == 0 :
                DL1 = 0
                DW1= 0
                
        Axes_rotate= geompy.TranslateDXDYDZ(OZ,0,0,0)
        geompy.addToStudy(Axes_rotate,self.__Name + '_Axes_rotate')


        ###Geom translate


        Inlet = geompy.MakeTranslation(Inlet,DL,DW,DH)
        geompy.Rotate(Inlet,Axes_rotate,angle_rotate)
        geompy.TranslateDXDYDZ(Inlet,DL1,DW1,0)
        geompy.addToStudy(Inlet, self.__Name + '_Inlet'+str(i+istart))

        Outlet = geompy.MakeTranslation(Outlet,DL,DW,DH)
        geompy.Rotate(Outlet,Axes_rotate,angle_rotate)
        geompy.TranslateDXDYDZ(Outlet,DL1,DW1,0)
        geompy.addToStudy(Outlet, self.__Name + '_Outlet'+str(i+istart))

        Emitter = geompy.MakeTranslation(Emitter,DL,DW,DH)
        geompy.Rotate(Emitter,Axes_rotate,angle_rotate)
        geompy.TranslateDXDYDZ(Emitter,DL1,DW1,0)
        geompy.addToStudy(Emitter, self.__Name + '_Emitter'+str(i+istart))

        Cabinet_external = geompy.MakeTranslation(Cabinet_external,DL,DW,DH)
        geompy.Rotate(Cabinet_external,Axes_rotate,angle_rotate)
        geompy.TranslateDXDYDZ(Cabinet_external,DL1,DW1,0)
        geompy.addToStudy(Cabinet_external, self.__Name + '_Cabinet_external'+str(i+istart))
        Cabinet_external_face = geompy.ExtractShapes(Cabinet_external, geompy.ShapeType["FACE"], True)
        for face in Cabinet_external_face :
            Plane_enveloppe_room.append(geompy.MakePlaneFace(face, 50))

        Cabinet_internal = geompy.MakeTranslation(Cabinet_internal,DL,DW,DH)
        geompy.Rotate(Cabinet_internal,Axes_rotate,angle_rotate)
        geompy.TranslateDXDYDZ(Cabinet_internal,DL1,DW1,0)
        geompy.addToStudy(Cabinet_internal, self.__Name + '_Cabinet_internal'+str(i+istart))
        Cabinet_internal_face = geompy.ExtractShapes(Cabinet_internal, geompy.ShapeType["FACE"], True)
        for face in Cabinet_internal_face :
            Plane_enveloppe_room.append(geompy.MakePlaneFace(face, 50))

        Enveloppe = geompy.MakeTranslation(Enveloppe,DL,DW,DH)
        geompy.Rotate(Enveloppe,Axes_rotate,angle_rotate)
        geompy.TranslateDXDYDZ(Enveloppe,DL1,DW1,0)
        geompy.addToStudy(Enveloppe, self.__Name + '_Enveloppe'+str(i+istart))

        Enveloppe_Face = geompy.ExtractShapes(Enveloppe, geompy.ShapeType["FACE"], True)
        Enveloppe_Face_k = Enveloppe_Face
        k = 0
        Plane_outside_partition = []
        for face in Enveloppe_Face_k :
            Plane_enveloppe = geompy.MakePlaneFace(face, 50)
            geompy.addToStudy(Plane_enveloppe,self.__Name + '_Plane_enveloppe')
            k = k+1
            Plane_outside_partition.append(Plane_enveloppe)

        Enveloppe_partition = geompy.MakeTranslation(Enveloppe_partition,DL,DW,DH)
        geompy.Rotate(Enveloppe_partition,Axes_rotate,angle_rotate)
        geompy.TranslateDXDYDZ(Enveloppe_partition,DL1,DW1,0)
        geompy.addToStudy(Enveloppe_partition, self.__Name + '_Enveloppe_partition'+str(i+istart))

        Air_domain_inside_partition = geompy.MakeTranslation(Air_domain_inside_partition,DL,DW,DH)
        geompy.Rotate(Air_domain_inside_partition,Axes_rotate,angle_rotate)
        geompy.TranslateDXDYDZ(Air_domain_inside_partition,DL1,DW1,0)
        geompy.addToStudy(Air_domain_inside_partition, self.__Name + '_Air_domain_inside_partition'+str(i+istart))

        try :
            Plate_partition = geompy.MakeTranslation(Plate_partition,DL,DW,DH)
            geompy.Rotate(Plate_partition,Axes_rotate,angle_rotate)
            geompy.TranslateDXDYDZ(Plate_partition,DL1,DW1,0)
            geompy.addToStudy(Plate_partition, self.__Name + '_Plate_partition'+str(i+istart))
        except : 
            pass

        Grid_drawer_mooved = []
        try :
            Exchange_grid = geompy.MakeTranslation(Exchange_grid,DL,DW,DH)
            geompy.Rotate(Exchange_grid,Axes_rotate,angle_rotate)
            geompy.TranslateDXDYDZ(Exchange_grid,DL1,DW1,0)
            geompy.addToStudy(Exchange_grid, self.__Name + '_Exchange_grid'+str(i+istart))
            
            for s,Grid_drawer in enumerate(Grid_drawer_list,0) : 
                Grid_drawer = geompy.MakeTranslation(Grid_drawer,DL,DW,DH)
                geompy.Rotate(Grid_drawer,Axes_rotate,angle_rotate)
                geompy.TranslateDXDYDZ(Grid_drawer,DL1,DW1,0)
                geompy.addToStudy(Grid_drawer, self.__Name + '_Grid_drawer'+str(i+istart) + '_' + str(s))
                Grid_drawer_mooved.append(Grid_drawer)
                
        except : 
            pass

        Grid_cable_column_mooved = []
        try :
            Cable_column = geompy.MakeTranslation(Cable_column,DL,DW,DH)
            geompy.Rotate(Cable_column,Axes_rotate,angle_rotate)
            geompy.TranslateDXDYDZ(Cable_column,DL1,DW1,0)
            geompy.addToStudy(Cable_column, self.__Name + '_Cable_column'+str(i+istart)) 
            
            for s,Grid_cable_column in enumerate(Grid_cable_column_list,0) : 
                Grid_cable_column = geompy.MakeTranslation(Grid_cable_column,DL,DW,DH)
                geompy.Rotate(Grid_cable_column,Axes_rotate,angle_rotate)
                geompy.TranslateDXDYDZ(Grid_cable_column,DL1,DW1,0)
                geompy.addToStudy(Grid_cable_column, self.__Name + '_Grid_cable_column'+str(i+istart) + '_' + str(s))
                Grid_cable_column_mooved.append(Grid_cable_column)
            
        except : 
            pass
            
        Drawer_mooved = []
        for s, Drawer in enumerate(Drawer_list,0) : 
            Drawer1 = geompy.MakeTranslation(Drawer,DL,DW,DH)
            geompy.Rotate(Drawer1,Axes_rotate,angle_rotate)
            geompy.TranslateDXDYDZ(Drawer1,DL1,DW1,0)
            Drawer_mooved.append(Drawer1)
            geompy.addToStudy(Drawer1, self.__Name + '_Drawer'+ str(i+istart) + '_' + str(s))

        # Group create
        Enveloppe_solid = geompy.CreateGroup(Enveloppe, geompy.ShapeType["SOLID"])
        geompy.UnionIDs(Enveloppe_solid, [1])
        geompy.addToStudyInFather( Enveloppe, Enveloppe_solid, self.__Name + '_Enveloppe_solid'+str(i+istart) )

        Enveloppe_external_faces = geompy.CreateGroup(Enveloppe, geompy.ShapeType["FACE"])
        geompy.UnionIDs(Enveloppe_external_faces, [13, 51, 43, 29, 3])
        geompy.addToStudyInFather( Enveloppe, Enveloppe_external_faces, self.__Name + '_Enveloppe_external_faces'+str(i+istart))

        Enveloppe_external_face_ground = geompy.CreateGroup(Enveloppe, geompy.ShapeType["FACE"])
        geompy.UnionIDs(Enveloppe_external_face_ground, [48])
        geompy.addToStudyInFather( Enveloppe, Enveloppe_external_face_ground, self.__Name + '_Enveloppe_external_face_ground'+str(i+istart))


        ###Miror if btb = True

        if btb == True:
            Vertex_m = geompy.MakeVertex(0,Cabinet_W+Cabinet_Thickness*2, 0)
            Plane_m = geompy.MakePlane(Vertex_m, OY, 500)
            geompy.TranslateDXDYDZ(Plane_m,DL,DW,0)
            Plane_m= geompy.Rotate(Plane_m,Axes_rotate,angle_rotate)
            geompy.TranslateDXDYDZ(Plane_m,DL1,DW1,0)
            geompy.addToStudy(Plane_m, self.__Name + '_Plane_m'+str(istart))	
            
            Inlet_m = geompy.MakeMirrorByPlane(Inlet, Plane_m)
            geompy.addToStudy(Inlet_m, self.__Name + '_Inlet_m'+str(i+istart))

            Outlet_m = geompy.MakeMirrorByPlane(Outlet, Plane_m)
            geompy.addToStudy(Outlet_m, self.__Name + '_Outlet_m'+str(i+istart))
            
            Emitter_m = geompy.MakeMirrorByPlane(Emitter, Plane_m)
            geompy.addToStudy(Emitter_m, self.__Name + '_Emitter_m'+str(i+istart))
            
            Cabinet_external_m = geompy.MakeMirrorByPlane(Cabinet_external, Plane_m)
            geompy.addToStudy(Cabinet_external_m, self.__Name + '_Cabinet_external_m'+str(i+istart))
            Cabinet_external_face = geompy.ExtractShapes(Cabinet_external_m, geompy.ShapeType["FACE"], True)
            for face in Cabinet_external_face :
                Plane_enveloppe_room.append(geompy.MakePlaneFace(face, 50))
                
            Cabinet_internal_m = geompy.MakeMirrorByPlane(Cabinet_internal, Plane_m)
            geompy.addToStudy(Cabinet_internal_m, self.__Name + '_Cabinet_internal_m'+str(i+istart))
            Cabinet_internal_face = geompy.ExtractShapes(Cabinet_internal_m, geompy.ShapeType["FACE"], True)
            for face in Cabinet_internal_face :
                Plane_enveloppe_room.append(geompy.MakePlaneFace(face, 50))

            Enveloppe_m = geompy.MakeMirrorByPlane(Enveloppe, Plane_m)
            geompy.addToStudy(Enveloppe_m, self.__Name + '_Enveloppe_m'+str(i+istart))				
            Enveloppe_Face = geompy.ExtractShapes(Enveloppe_m, geompy.ShapeType["FACE"], True)
            Enveloppe_Face_k = Enveloppe_Face
            k = 0
            for face in Enveloppe_Face_k :
                Plane_enveloppe = geompy.MakePlaneFace(face, 50)
                geompy.addToStudy(Plane_enveloppe,self.__Name + '_Plane_enveloppe')
                k = k+1
                Plane_outside_partition.append(Plane_enveloppe)
            
            Enveloppe_partition_m = geompy.MakeMirrorByPlane(Enveloppe_partition, Plane_m)
            geompy.addToStudy(Enveloppe_partition_m, self.__Name + '_Enveloppe_partition_m'+str(i+istart))
                
            Air_domain_inside_partition_m = geompy.MakeMirrorByPlane(Air_domain_inside_partition, Plane_m)
            geompy.addToStudy(Air_domain_inside_partition_m, self.__Name + '_Air_domain_inside_partition_m'+str(i+istart))
            
            try :
                Plate_partition_m = geompy.MakeMirrorByPlane(Plate_partition, Plane_m)
                geompy.addToStudy(Plate_partition_m,self.__Name + '_Plate_partition_m'+str(i+istart))
            except:
                pass
            
            Grid_drawer_mooved_m = []
            try : 
                Exchange_grid_m = geompy.MakeMirrorByPlane(Exchange_grid, Plane_m)
                geompy.addToStudy(Exchange_grid_m,self.__Name + '_Exchange_grid_m'+str(i+istart))
                for s,Grid_drawer in enumerate(Grid_drawer_mooved,0) : 
                    Grid_drawer_m = geompy.MakeMirrorByPlane(Grid_drawer, Plane_m)
                    geompy.addToStudy(Grid_drawer_m,self.__Name + '_Grid_Drawer_m' + str(i+istart) + '_' + str(s))
                    Grid_drawer_mooved_m.append(Grid_drawer_m)
            except:
                pass
            
            Grid_cable_column_mooved_m = []
            try : 
                Cable_column_m = geompy.MakeMirrorByPlane(Cable_column, Plane_m)
                geompy.addToStudy(Cable_column_m,self.__Name + '_Cable_column_m'+str(i+istart))
                for s,Grid_cable_column in enumerate(Grid_cable_column_list,0) : 
                    Grid_cable_column_m = geompy.MakeMirrorByPlane(Grid_cable_column, Plane_m)
                    geompy.addToStudy(Grid_cable_column_m,self.__Name + '_Grid_cable_column_m' + str(i+istart) + '_' + str(s))
                    Grid_cable_column_mooved_m.append(Grid_cable_column_m)
            except:
                pass
            
            Drawer_mooved_m = []
            for s, Drawer in enumerate(Drawer_mooved,0) : 
                Drawer1_m = geompy.MakeMirrorByPlane(Drawer, Plane_m)
                geompy.addToStudy(Drawer1_m,self.__Name + '_Drawer_m'+ str(i+istart) + '_' + str(s))
                Drawer_mooved_m.append(Drawer1_m)
                
            #Group of faces and volumes of the mirrors
            
            Enveloppe_solid_m = geompy.CreateGroup(Enveloppe_m,geompy.ShapeType["SOLID"])
            geompy.UnionIDs(Enveloppe_solid_m,[1])
            geompy.addToStudyInFather(Enveloppe_m,Enveloppe_solid_m,self.__Name + '_Enveloppe_solid_m'+str(i+istart))
            
            Enveloppe_external_faces_m = geompy.CreateGroup(Enveloppe_m, geompy.ShapeType["FACE"])
            geompy.UnionIDs(Enveloppe_external_faces_m, [13, 51, 43, 29, 3])
            geompy.addToStudyInFather( Enveloppe_m, Enveloppe_external_faces_m, self.__Name + '_Enveloppe_external_faces_m'+str(i+istart) )
            
            Enveloppe_external_face_ground_m = geompy.CreateGroup(Enveloppe_m, geompy.ShapeType["FACE"])
            geompy.UnionIDs(Enveloppe_external_face_ground_m, [48])
            geompy.addToStudyInFather( Enveloppe_m, Enveloppe_external_face_ground_m, self.__Name + '_Enveloppe_external_face_ground_m'+str(i+istart) )
            
            ###Loop to create all the cabinet and mesh
            
        for i in range(0,n) :
            if i > 0:
                if ((angle == 0) or (angle == -180) or (angle == 180)) :

                    Inlet = geompy.MakeTranslation(Inlet,d,0,0)
                    geompy.addToStudy(Inlet, self.__Name + '_Inlet'+str(i+istart))
                    
                    Outlet = geompy.MakeTranslation(Outlet,d,0,0)
                    geompy.addToStudy(Outlet, self.__Name + '_Outlet'+str(i+istart))
                    
                    Emitter = geompy.MakeTranslation(Emitter,d,0,0)
                    geompy.addToStudy(Emitter, self.__Name + '_Emitter'+str(i+istart))
                    
                    Cabinet_external = geompy.MakeTranslation(Cabinet_external,d,0,0)
                    geompy.addToStudy(Cabinet_external, self.__Name + '_Cabinet_external'+str(i+istart))
                    Cabinet_external_face = geompy.ExtractShapes(Cabinet_external, geompy.ShapeType["FACE"], True)
                    for face in Cabinet_external_face :
                        Plane_enveloppe_room.append(geompy.MakePlaneFace(face, 50))
                        
                    Cabinet_internal = geompy.MakeTranslation(Cabinet_internal,d,0,0)
                    geompy.addToStudy(Cabinet_internal, self.__Name + '_Cabinet_internal'+str(i+istart))
                    Cabinet_internal_face = geompy.ExtractShapes(Cabinet_internal, geompy.ShapeType["FACE"], True)
                    for face in Cabinet_internal_face :
                        Plane_enveloppe_room.append(geompy.MakePlaneFace(face, 50))	
                    
                    Enveloppe = geompy.MakeTranslation(Enveloppe,d,0,0)
                    geompy.addToStudy(Enveloppe, self.__Name + '_Enveloppe'+str(i+istart))
                    
                    Enveloppe_Face = geompy.ExtractShapes(Enveloppe, geompy.ShapeType["FACE"], True)
                    Enveloppe_Face_k = Enveloppe_Face
                    k = 0
                    for face in Enveloppe_Face_k :
                        Plane_enveloppe = geompy.MakePlaneFace(face, 50)
                        geompy.addToStudy(Plane_enveloppe,self.__Name + '_Plane_enveloppe')
                        k = k+1
                    
                    Enveloppe_partition = geompy.MakeTranslation(Enveloppe_partition,d,0,0)
                    geompy.addToStudy(Enveloppe_partition, self.__Name + '_Enveloppe_partition'+str(i+istart))
                    
                    Air_domain_inside_partition = geompy.MakeTranslation(Air_domain_inside_partition,d,0,0)
                    geompy.addToStudy(Air_domain_inside_partition, self.__Name + '_Air_domain_inside_partition'+str(i+istart))
                    
                    try :
                        Plate_partition = geompy.MakeTranslation(Plate_partition,d,0,0)
                        geompy.addToStudy(Plate_partition, self.__Name + '_Plate_partition'+str(i+istart))
                    except :
                        pass
                    
                    try :
                        Exchange_grid = geompy.MakeTranslation(Exchange_grid,d,0,0)
                        geompy.addToStudy(Exchange_grid, self.__Name + '_Exchange_grid'+str(i+istart))
                        
                        for s, Grid_drawer in enumerate(Grid_drawer_mooved,0) : 
                            Grid_drawer1 = geompy.MakeTranslation(Grid_drawer,d,0,0)
                            geompy.addToStudy(Grid_drawer1,self.__Name + '_Grid_drawer'+ str(i+istart) + '_' + str(s))
                            Grid_drawer_mooved[s] = Grid_drawer1
                            
                    except :
                        pass
                    
                    try : 
                        Cable_column = geompy.MakeTranslation(Cable_column,d,0,0)
                        geompy.addToStudy(Cable_column,self.__Name + '_Cable_column'+str(i+istart))
                        for s, Grid_cable_column in enumerate(Grid_cable_column_mooved,0) : 
                            Grid_cable_column1 = geompy.MakeTranslation(Grid_cable_column,d,0,0)
                            geompy.addToStudy(Grid_cable_column1,self.__Name + '_Grid_cable_column'+ str(i+istart) + '_' + str(s))
                            Grid_cable_column_mooved[s] = Grid_cable_column1
                    except:
                        pass
                    
                    for s, Drawer in enumerate(Drawer_mooved,0) : 
                        Drawer1 = geompy.MakeTranslation(Drawer,d,0,0)
                        geompy.addToStudy(Drawer1,self.__Name + '_Drawer'+ str(i+istart) + '_' + str(s))
                        Drawer_mooved[s] = Drawer1
                
                elif ((angle == 90) or (angle == -90) or (angle == 270) or (angle == -270)) :

                    Inlet = geompy.MakeTranslation(Inlet,0,d,0)
                    geompy.addToStudy(Inlet, self.__Name + '_Inlet'+str(i+istart))
                    
                    Outlet = geompy.MakeTranslation(Outlet,0,d,0)
                    geompy.addToStudy(Outlet, self.__Name + '_Outlet'+str(i+istart))
                    
                    Emitter = geompy.MakeTranslation(Emitter,0,d,0)
                    geompy.addToStudy(Emitter, self.__Name + '_Emitter'+str(i+istart))
                    
                    Cabinet_external = geompy.MakeTranslation(Cabinet_external,0,d,0)
                    geompy.addToStudy(Cabinet_external, self.__Name + '_Cabinet_external'+str(i+istart))
                    Cabinet_external_face = geompy.ExtractShapes(Cabinet_external, geompy.ShapeType["FACE"], True)
                    for face in Cabinet_external_face :
                        Plane_enveloppe_room.append(geompy.MakePlaneFace(face, 50))
                        
                    Cabinet_internal = geompy.MakeTranslation(Cabinet_internal,0,d,0)
                    geompy.addToStudy(Cabinet_internal, self.__Name + '_Cabinet_internal'+str(i+istart))
                    Cabinet_internal_face = geompy.ExtractShapes(Cabinet_internal, geompy.ShapeType["FACE"], True)
                    for face in Cabinet_internal_face :
                        Plane_enveloppe_room.append(geompy.MakePlaneFace(face, 50))		
                        
                    Enveloppe = geompy.MakeTranslation(Enveloppe,0,d,0)
                    geompy.addToStudy(Enveloppe, self.__Name + '_Enveloppe'+str(i+istart))
                    
                    Enveloppe_Face = geompy.ExtractShapes(Enveloppe, geompy.ShapeType["FACE"], True)
                    Enveloppe_Face_k = Enveloppe_Face
                    Plane_outside_partition=[]
                    k = 0
                    for face in Enveloppe_Face_k :
                        Plane_enveloppe = geompy.MakePlaneFace(face, 50)
                        geompy.addToStudy(Plane_enveloppe,self.__Name + '_Plane_enveloppe')
                        k = k+1
                        Plane_outside_partition.append(Plane_enveloppe)
                    
                    Enveloppe_partition = geompy.MakeTranslation(Enveloppe_partition,0,d,0)
                    geompy.addToStudy(Enveloppe_partition, self.__Name + '_Enveloppe_partition'+str(i+istart))
                    
                    Air_domain_inside_partition = geompy.MakeTranslation(Air_domain_inside_partition,0,d,0)
                    geompy.addToStudy(Air_domain_inside_partition, self.__Name + '_Air_domain_inside_partition'+str(i+istart))
                    
                    try :
                        Plate_partition = geompy.MakeTranslation(Plate_partition,0,d,0)
                        geompy.addToStudy(Plate_partition, self.__Name + '_Plate_partition'+str(i+istart))
                    except :
                        pass
                    
                    try :
                        Exchange_grid = geompy.MakeTranslation(Exchange_grid,0,d,0)
                        geompy.addToStudy(Exchange_grid, self.__Name + '_Exchange_grid'+str(i+istart))
                        
                        for s, Grid_drawer in enumerate(Grid_drawer_mooved,0) : 
                            Grid_drawer1 = geompy.MakeTranslation(Grid_drawer,0,d,0)
                            geompy.addToStudy(Grid_drawer1,self.__Name + '_Grid_drawer'+ str(i+istart) + '_' + str(s))
                            Grid_drawer_mooved[s] = Grid_drawer1
                    except :
                        pass
                    
                    try : 
                        Cable_column = geompy.MakeTranslation(Cable_column,0,d,0)
                        geompy.addToStudy(Cable_column,self.__Name + '_Cable_column'+str(i+istart))
                    except:
                        pass
                    
                    for s, Drawer in enumerate(Drawer_mooved,0) : 
                        Drawer1 = geompy.MakeTranslation(Drawer,0,d,0)
                        geompy.addToStudy(Drawer1,self.__Name + '_Drawer'+ str(i+istart) + '_' + str(s))
                        Drawer_mooved[s] = Drawer1
                
                #Group of faces and volumes
                                
                Enveloppe_solid = geompy.CreateGroup(Enveloppe,geompy.ShapeType["SOLID"])
                geompy.UnionIDs(Enveloppe_solid,[1])
                geompy.addToStudyInFather(Enveloppe,Enveloppe_solid,self.__Name + '_Enveloppe_solid'+str(i+istart))
                
                Enveloppe_external_faces = geompy.CreateGroup(Enveloppe, geompy.ShapeType["FACE"])
                geompy.UnionIDs(Enveloppe_external_faces, [13, 51, 43, 29, 3])
                geompy.addToStudyInFather( Enveloppe, Enveloppe_external_faces, self.__Name + '_Enveloppe_external_faces'+str(i+istart) )
                
                Enveloppe_external_face_ground = geompy.CreateGroup(Enveloppe, geompy.ShapeType["FACE"])
                geompy.UnionIDs(Enveloppe_external_face_ground, [48])
                geompy.addToStudyInFather( Enveloppe, Enveloppe_external_face_ground, self.__Name + '_Enveloppe_external_face_ground'+str(i+istart) )
                
                if btb == True :
                
                    Inlet_m = geompy.MakeMirrorByPlane(Inlet, Plane_m)
                    geompy.addToStudy(Inlet_m, self.__Name + '_Inlet_m'+str(i+istart))
                
                    Outlet_m = geompy.MakeMirrorByPlane(Outlet, Plane_m)
                    geompy.addToStudy(Outlet_m, self.__Name + '_Outlet_m'+str(i+istart))
                    
                    Emitter_m = geompy.MakeMirrorByPlane(Emitter, Plane_m)
                    geompy.addToStudy(Emitter_m, self.__Name + '_Emitter_m'+str(i+istart))
                    
                    Cabinet_external_m = geompy.MakeMirrorByPlane(Cabinet_external, Plane_m)
                    geompy.addToStudy(Cabinet_external_m, self.__Name + '_Cabinet_external_m'+str(i+istart))
                    Cabinet_external_face = geompy.ExtractShapes(Cabinet_external_m, geompy.ShapeType["FACE"], True)
                    for face in Cabinet_external_face :
                        Plane_enveloppe_room.append(geompy.MakePlaneFace(face, 50))
                        
                    Cabinet_internal_m = geompy.MakeMirrorByPlane(Cabinet_internal, Plane_m)
                    geompy.addToStudy(Cabinet_internal_m, self.__Name + '_Cabinet_internal_m'+str(i+istart))
                    Cabinet_internal_face = geompy.ExtractShapes(Cabinet_internal_m, geompy.ShapeType["FACE"], True)
                    for face in Cabinet_internal_face :
                        Plane_enveloppe_room.append(geompy.MakePlaneFace(face, 50))
                    
                    Enveloppe_m = geompy.MakeMirrorByPlane(Enveloppe, Plane_m)
                    geompy.addToStudy(Enveloppe_m, self.__Name + '_Enveloppe_m'+str(i+istart))				
                    Enveloppe_Face = geompy.ExtractShapes(Enveloppe_m, geompy.ShapeType["FACE"], True)
                    Enveloppe_Face_k = Enveloppe_Face
                    k = 0
                    for face in Enveloppe_Face_k :
                        Plane_enveloppe = geompy.MakePlaneFace(face, 50)
                        geompy.addToStudy(Plane_enveloppe,self.__Name + '_Plane_enveloppe')
                        k = k+1
                        Plane_outside_partition.append(Plane_enveloppe)
                    
                    Enveloppe_partition_m = geompy.MakeMirrorByPlane(Enveloppe_partition, Plane_m)
                    geompy.addToStudy(Enveloppe_partition_m, self.__Name + '_Enveloppe_partition_m'+str(i+istart))
                        
                    Air_domain_inside_partition_m = geompy.MakeMirrorByPlane(Air_domain_inside_partition, Plane_m)
                    geompy.addToStudy(Air_domain_inside_partition_m,self.__Name + '_Air_domain_inside_partition_m'+str(i+istart))
                    
                    try :
                        Plate_partition_m = geompy.MakeMirrorByPlane(Plate_partition, Plane_m)
                        geompy.addToStudy(Plate_partition_m,self.__Name + '_Plate_partition_m'+str(i+istart))
                    except :
                        pass
                    
                    try :
                        Exchange_grid_m = geompy.MakeMirrorByPlane(Exchange_grid, Plane_m)
                        geompy.addToStudy(Exchange_grid_m,self.__Name + '_Exchange_grid_m'+str(i+istart))
                        for s, Grid_drawer in enumerate(Grid_drawer_mooved,0) : 
                            Grid_drawer_m = geompy.MakeMirrorByPlane(Grid_drawer, Plane_m)
                            geompy.addToStudy(Grid_drawer_m,self.__Name + '_Grid_drawer_m'+ str(i+istart) + '_' + str(s))
                            Grid_drawer_mooved_m[s] = Grid_drawer_m
                            
                    except :
                        pass
                    
                    try : 
                        Cable_column_m = geompy.MakeMirrorByPlane(Cable_column, Plane_m)
                        geompy.addToStudy(Cable_column_m,self.__Name + '_Cable_column_m'+str(i+istart))
                        for s, Grid_cable_column in enumerate(Grid_cable_column_mooved,0) : 
                            Grid_cable_column_m = geompy.MakeMirrorByPlane(Grid_cable_column, Plane_m)
                            geompy.addToStudy(Grid_cable_column_m,self.__Name + '_Grid_cable_column_m'+ str(i+istart) + '_' + str(s))
                            Grid_cable_column_mooved_m[s] = Grid_cable_column_m
                    except:
                        pass
                    
                    for s, Drawer in enumerate(Drawer_mooved,0) : 
                        Drawer1_m = geompy.MakeMirrorByPlane(Drawer, Plane_m)
                        geompy.addToStudy(Drawer1_m,self.__Name + '_Drawer_m'+ str(i+istart) + '_' + str(s))
                        Drawer_mooved_m[s] = Drawer1_m
                    
                    #Group of faces and volumes of the mirrors
                                
                    Enveloppe_solid_m = geompy.CreateGroup(Enveloppe_m,geompy.ShapeType["SOLID"])
                    geompy.UnionIDs(Enveloppe_solid_m,[1])
                    geompy.addToStudyInFather(Enveloppe_m,Enveloppe_solid_m,self.__Name + '_Enveloppe_solid_m'+str(i+istart))
                    
                    Enveloppe_external_faces_m = geompy.CreateGroup(Enveloppe_m, geompy.ShapeType["FACE"])
                    geompy.UnionIDs(Enveloppe_external_faces_m, [13, 51, 43, 29, 3])
                    geompy.addToStudyInFather( Enveloppe_m, Enveloppe_external_faces_m, self.__Name + '_Enveloppe_external_faces_m'+str(i+istart) )
                    
                    Enveloppe_external_face_ground_m = geompy.CreateGroup(Enveloppe_m, geompy.ShapeType["FACE"])
                    geompy.UnionIDs(Enveloppe_external_face_ground_m, [48])
                    geompy.addToStudyInFather( Enveloppe_m, Enveloppe_external_face_ground_m, self.__Name + '_Enveloppe_external_face_ground_m'+str(i+istart) )
            
        ## Creation of the air Domain outside the cabinet
            Plane_ground = geompy.MakePlane(O, OZ, 200)
            geompy.TranslateDXDYDZ(Plane_ground,0,0,DH)

            if btb == True :
                if n ==1 :
                    External_air_L = Cabinet_L+2*Cabinet_Thickness + 2*n_cells_outside*Outside_mesh1
                    External_air_W = (Cabinet_W+2*Cabinet_Thickness)*2 + 2*n_cells_outside*Outside_mesh1
                    External_air_H = Cabinet_H+2*Cabinet_Thickness + H_air_out1 

                    External_air_DL = -outside_size + DL
                    External_air_DW = -outside_size + DW 
                    External_air_DH = DH
                
                else :
            
                    if i == 0 : 
            
                        External_air_L = (Cabinet_L+2*Cabinet_Thickness) + (n_cells_outside*Outside_mesh1) + Distance_var/2
                        External_air_W = (Cabinet_W+2*Cabinet_Thickness)*2 + 2*n_cells_outside*Outside_mesh1
                        External_air_H = Cabinet_H+2*Cabinet_Thickness + H_air_out1 

                        External_air_DL = -outside_size + DL
                        External_air_DW = -outside_size + DW 
                        External_air_DH = DH
                
                    elif i == n-1 :
            
                        External_air_L = (Cabinet_L+2*Cabinet_Thickness) + (n_cells_outside*Outside_mesh1) + Distance_var/2
                        External_air_W = (Cabinet_W+2*Cabinet_Thickness)*2 + 2*n_cells_outside*Outside_mesh1
                        External_air_H = Cabinet_H+2*Cabinet_Thickness + H_air_out1

                        External_air_DL = i*d + DL - Distance_var/2
                        External_air_DW = -outside_size + DW
                        External_air_DH = DH
                
                    else :
            
                        External_air_L = (Cabinet_L+2*Cabinet_Thickness) + Distance_var
                        External_air_W = (Cabinet_W+2*Cabinet_Thickness)*2 + 2*n_cells_outside*Outside_mesh1
                        External_air_H = Cabinet_H+2*Cabinet_Thickness + H_air_out1 


                        External_air_DL = i*d + DL -Distance_var/2
                        External_air_DW = -outside_size + DW 
                        External_air_DH = DH
                    
            else:	
                    
                if n ==1 :
                    External_air_L = Cabinet_L+2*Cabinet_Thickness + 2*n_cells_outside*Outside_mesh1
                    External_air_W = Cabinet_W+2*Cabinet_Thickness + 2*n_cells_outside*Outside_mesh1
                    External_air_H = Cabinet_H+2*Cabinet_Thickness + H_air_out1 

                    External_air_DL = -outside_size + DL 
                    External_air_DW = -outside_size + DW 
                    External_air_DH = DH
                
                else :
            
                    if i == 0 : 
            
                        External_air_L = (Cabinet_L+2*Cabinet_Thickness) + (n_cells_outside*Outside_mesh1) + Distance_var/2
                        External_air_W = (Cabinet_W+2*Cabinet_Thickness) + 2*n_cells_outside*Outside_mesh1
                        External_air_H = Cabinet_H+2*Cabinet_Thickness + H_air_out1

                        External_air_DL = -outside_size + DL 
                        External_air_DW = -outside_size + DW 
                        External_air_DH = DH
                
                    elif i == n-1 :
            
                        External_air_L = (Cabinet_L+2*Cabinet_Thickness) + (n_cells_outside*Outside_mesh1) + Distance_var/2
                        External_air_W = (Cabinet_W+2*Cabinet_Thickness) + 2*n_cells_outside*Outside_mesh1
                        External_air_H = Cabinet_H+2*Cabinet_Thickness + H_air_out1 

                        External_air_DL = i*d + DL - Distance_var/2
                        External_air_DW = -outside_size + DW 
                        External_air_DH = DH
                
                    else :
            
                        External_air_L = (Cabinet_L+2*Cabinet_Thickness) + Distance_var
                        External_air_W = (Cabinet_W+2*Cabinet_Thickness) + 2*n_cells_outside*Outside_mesh1
                        External_air_H = Cabinet_H+2*Cabinet_Thickness + H_air_out1 

                        External_air_DL = i*d + DL - Distance_var/2
                        External_air_DW = -outside_size + DW 
                        External_air_DH = DH

            External_air = geompy.MakeBoxDXDYDZ(External_air_L,External_air_W, External_air_H)
            geompy.TranslateDXDYDZ(External_air,External_air_DL,External_air_DW,External_air_DH)
            geompy.Rotate(External_air,Axes_rotate,angle_rotate)
            geompy.TranslateDXDYDZ(External_air,DL1,DW1,0)
            geompy.addToStudy(External_air, self.__Name + '_External_air'+str(i+istart))

            if btb == True :
                Air_domain_outside = geompy.MakeCutList(External_air, [Cabinet_external,Cabinet_external_m], True)
                Air_domain_outside_extractblock = geompy.SubShapeAllIDs(Air_domain_outside, geompy.ShapeType["FACE"])
                geompy.addToStudy(Air_domain_outside, self.__Name + '_Air_domain_outside'+str(i+istart))
                
            else:
                Air_domain_outside = geompy.MakeCutList(External_air, [Cabinet_external], True)
                Air_domain_outside_extractblock = geompy.SubShapeAllIDs(Air_domain_outside, geompy.ShapeType["FACE"])
                geompy.addToStudy(Air_domain_outside, self.__Name + '_Air_domain_outside'+str(i+istart))
            
            
            #Air_outside_partition
            List_face_outside = []
            Air_outside_Face = geompy.ExtractShapes(Air_domain_outside, geompy.ShapeType["FACE"], True)
            Air_outside_Face2=geompy.CreateGroup(Air_domain_outside, geompy.ShapeType["FACE"])
            for face in Air_outside_Face :
                List_face_outside.append(face)
            geompy.UnionList(Air_outside_Face2,List_face_outside)
            geompy.addToStudyInFather(Air_domain_outside,Air_outside_Face2,self.__Name + '_Air_outside_face'+str(i+istart))
            geompy.addToStudyInFather(Air_domain_outside,Air_outside_Face2,self.__Name + '_Air_outside_face')

            Air_outside_Face_m = Air_outside_Face
            m = 0
            for face in Air_outside_Face :
                Air_outside_Face_m[m] = geompy.MakeFaceObjHW(face, 30, 30)
                Plane_external_air.append(Air_outside_Face_m[m])
                m = m+1
                
            p_planes_loc=Air_outside_Face_m
            p_planes_loc.extend(Plane_outside_partition)
            Air_domain_outside_partition=Air_domain_outside
            for p in p_planes_loc:
                Air_domain_outside_partition=geompy.MakePartition([Air_domain_outside_partition],[p])

            #Air_domain_outside_partition = geompy.MakePartition([Air_domain_outside], Air_outside_Face_m + Plane_outside_partition)
            geompy.addToStudy(Air_domain_outside_partition,self.__Name + '_Air_domain_outside_partition' +str(i+istart))
            
            if btb == True :
                Temp = geompy.GetInPlace(Air_domain_outside_partition,Enveloppe_external_faces_m,True)
                Partition_Air_outside_enveloppe_faces_m = geompy.SubShapeAll(Temp,geompy.ShapeType["FACE"])
                Air_outside_enveloppe_faces_m = geompy.CreateGroup(Air_domain_outside_partition, geompy.ShapeType["FACE"])
                geompy.UnionList(Air_outside_enveloppe_faces_m,Partition_Air_outside_enveloppe_faces_m)
                geompy.addToStudyInFather(Air_domain_outside_partition,Air_outside_enveloppe_faces_m, self.__Name + '_Air_outside_enveloppe_faces_m'+str(i+istart))
            

            ###
            ### SMESH component
            ###

            import  SMESH, SALOMEDS
            from salome.smesh import smeshBuilder
            smesh = smeshBuilder.New()

            ###Mesh outside the cabinet
            
            Mesh_Outside = smesh.Mesh(Air_domain_outside_partition)
            Regular_1D = Mesh_Outside.Segment()
            Local_Length_1 = Regular_1D.LocalLength(Outside_mesh1,None,1e-007)
            Quadrangle_2D = Mesh_Outside.Quadrangle(algo=smeshBuilder.QUADRANGLE)
            Hexa_3D = Mesh_Outside.Hexahedron(algo=smeshBuilder.Hexa) 
            isDone = Mesh_Outside.Compute()


            ###Mesh inside the cabinet
            Mesh_Inside = smesh.Mesh(Air_domain_inside_partition)
            Regular_1D = Mesh_Inside.Segment()
            Local_Length_1 = Regular_1D.LocalLength(Inside_Mesh,None,1e-007)
            Quadrangle_2D = Mesh_Inside.Quadrangle(algo=smeshBuilder.QUADRANGLE)
            Hexa_3D = Mesh_Inside.Hexahedron(algo=smeshBuilder.Hexa)
            isDone = Mesh_Inside.Compute()
            if btb == True :
                Mesh_Inside_m = smesh.Mesh(Air_domain_inside_partition_m)
                Regular_1D = Mesh_Inside_m.Segment()
                Local_Length_1 = Regular_1D.LocalLength(Inside_Mesh,None,1e-007)
                Quadrangle_2D = Mesh_Inside_m.Quadrangle(algo=smeshBuilder.QUADRANGLE)
                Hexa_3D = Mesh_Inside_m.Hexahedron(algo=smeshBuilder.Hexa)
                isDone = Mesh_Inside_m.Compute()
            
            ###Mesh solid (Enveloppe and Emitter)
            if Mesh_solid == True :
                Emitter_mesh = smesh.Mesh(Emitter)
                Regular_1D = Emitter_mesh.Segment()
                Local_Length_1 = Regular_1D.LocalLength(Solid_mesh,None,1e-007)
                Quadrangle_2D = Emitter_mesh.Quadrangle(algo=smeshBuilder.QUADRANGLE)
                Hexa_3D = Emitter_mesh.Hexahedron(algo=smeshBuilder.Hexa)
                isDone = Emitter_mesh.Compute()
                if btb == True :
                    Emitter_mesh_m = smesh.Mesh(Emitter_m)
                    Regular_1D = Emitter_mesh_m.Segment()
                    Local_Length_1 = Regular_1D.LocalLength(Solid_mesh,None,1e-007)
                    Quadrangle_2D = Emitter_mesh_m.Quadrangle(algo=smeshBuilder.QUADRANGLE)
                    Hexa_3D = Emitter_mesh_m.Hexahedron(algo=smeshBuilder.Hexa)
                    isDone = Emitter_mesh_m.Compute()
            
                Enveloppe_mesh = smesh.Mesh(Enveloppe_partition)
                Regular_1D = Enveloppe_mesh.Segment()
                Local_Length_1 = Regular_1D.LocalLength(Solid_mesh,None,1e-007)
                Quadrangle_2D = Enveloppe_mesh.Quadrangle(algo=smeshBuilder.QUADRANGLE)
                Hexa_3D = Enveloppe_mesh.Hexahedron(algo=smeshBuilder.Hexa)
                isDone = Enveloppe_mesh.Compute()
                
                if btb == True :
                    Enveloppe_mesh_m = smesh.Mesh(Enveloppe_partition_m)
                    Regular_1D = Enveloppe_mesh_m.Segment()
                    Local_Length_1 = Regular_1D.LocalLength(Solid_mesh,None,1e-007)
                    Quadrangle_2D = Enveloppe_mesh_m.Quadrangle(algo=smeshBuilder.QUADRANGLE)
                    Hexa_3D = Enveloppe_mesh_m.Hexahedron(algo=smeshBuilder.Hexa)
                    isDone = Enveloppe_mesh_m.Compute()
                    
                if not(self.grid_i==0 and self.grid_j==0):
                    Plate_inside_mesh = smesh.Mesh(Plate_partition)
                    Regular_1D = Plate_inside_mesh.Segment()
                    Local_Length_1 = Regular_1D.LocalLength(Solid_mesh,None,1e-007)
                    Quadrangle_2D = Plate_inside_mesh.Quadrangle(algo=smeshBuilder.QUADRANGLE)
                    Hexa_3D = Plate_inside_mesh.Hexahedron(algo=smeshBuilder.Hexa)
                    isDone = Plate_inside_mesh.Compute()	
                
                if btb == True :
                    try:
                        Plate_inside_mesh_m = smesh.Mesh(Plate_partition_m)
                        Regular_1D = Plate_inside_mesh_m.Segment()
                        Local_Length_1 = Regular_1D.LocalLength(Solid_mesh,None,1e-007)
                        Quadrangle_2D = Plate_inside_mesh_m.Quadrangle(algo=smeshBuilder.QUADRANGLE)
                        Hexa_3D = Plate_inside_mesh_m.Hexahedron(algo=smeshBuilder.Hexa)
                        isDone = Plate_inside_mesh_m.Compute()	
                    except:
                        pass
            ## Set names of Mesh objects
            
            smesh.SetName(Mesh_Outside.GetMesh(), self.__Name + '_Outside_mesh'+str(i+istart))
            self.__meshes.addMesh(Mesh_Outside, self.__Name +'_Outside_mesh'+str(i+istart), self.__dumpPath)
            smesh.SetName(Mesh_Inside.GetMesh(), self.__Name + '_Inside_mesh'+str(i+istart))
            self.__meshes.addMesh(Mesh_Inside, self.__Name +'_Inside_mesh'+str(i+istart), self.__dumpPath)
            if Mesh_solid == True :
                smesh.SetName(Emitter_mesh.GetMesh(), self.__Name + '_Emitter_mesh'+str(i+istart))
                self.__meshes.addMesh(Emitter_mesh, self.__Name + '_Emitter_mesh'+str(i+istart), self.__dumpPath)
                smesh.SetName(Enveloppe_mesh.GetMesh(), self.__Name + '_Enveloppe_mesh'+str(i+istart))
                self.__meshes.addMesh(Enveloppe_mesh, self.__Name + '_Enveloppe_mesh'+str(i+istart), self.__dumpPath)
                if not(self.grid_i==0 and self.grid_j==0):
                    smesh.SetName(Plate_inside_mesh.GetMesh(), self.__Name + '_Plate_inside_mesh'+str(i+istart))
                    self.__meshes.addMesh(Plate_inside_mesh, self.__Name + '_Plate_inside_mesh'+str(i+istart), self.__dumpPath)
            
            if btb == True:
                smesh.SetName(Mesh_Inside_m.GetMesh(), self.__Name + '_Inside_mesh_m'+str(i+istart))
                self.__meshes.addMesh(Mesh_Inside_m, self.__Name +'_Inside_mesh_m'+str(i+istart), self.__dumpPath)
                if Mesh_solid == True :
                    smesh.SetName(Emitter_mesh_m.GetMesh(), self.__Name + '_Emitter_mesh_m'+str(i+istart))
                    self.__meshes.addMesh(Emitter_mesh_m, self.__Name + '_Emitter_mesh_m'+str(i+istart), self.__dumpPath)
                    smesh.SetName(Enveloppe_mesh_m.GetMesh(), self.__Name + '_Enveloppe_mesh_m'+str(i+istart))
                    self.__meshes.addMesh(Enveloppe_mesh_m, self.__Name + '_Enveloppe_mesh_m'+str(i+istart), self.__dumpPath)
                    try :
                        smesh.SetName(Plate_inside_mesh_m.GetMesh(), self.__Name + '_Plate_inside_mesh_m'+str(i+istart))
                        self.__meshes.addMesh(Plate_inside_mesh_m, self.__Name + '_Plate_inside_mesh_m'+str(i+istart), self.__dumpPath)
                    except :
                        pass
                    
            ###Creation of groupe of faces from Geometry

            Air_outside_volume_1=Mesh_Outside.GroupOnGeom(Air_domain_outside_partition,self.__Name + '_Air_outside_volume'+str(i+istart),SMESH.VOLUME)
            Air_outside_volume_2=Mesh_Outside.GroupOnGeom(Air_domain_outside_partition,self.__Name + '_Air_outside_volume',SMESH.VOLUME)
            Air_outside_volume_3=Mesh_Outside.GroupOnGeom(Air_domain_outside_partition,'Air_outside_volume',SMESH.VOLUME)
            Air_inside_volume_1 = Mesh_Inside.GroupOnGeom(Air_domain_inside_partition,self.__Name + '_Air_inside_volume'+str(i+istart),SMESH.VOLUME)
            Air_inside_volume_2 = Mesh_Inside.GroupOnGeom(Air_domain_inside_partition,self.__Name + '_Air_inside_volume',SMESH.VOLUME)
            Air_inside_volume_3 = Mesh_Inside.GroupOnGeom(Air_domain_inside_partition,'Air_inside_volume',SMESH.VOLUME)
            if not(self.grid_i==0 and self.grid_j==0):
                Plate_volume1 = Plate_inside_mesh.GroupOnGeom(Plate_partition,self.__Name + '_Plate_volume',SMESH.VOLUME)
                Plate_volume2 = Plate_inside_mesh.GroupOnGeom(Plate_partition,self.__Name + '_Plate_volume'+str(i+istart),SMESH.VOLUME)
                Plate_volume3 = Plate_inside_mesh.GroupOnGeom(Plate_partition,'Plate_volume',SMESH.VOLUME)

            ###Air inside enveloppe_ faces
            aCriteria = []
            aCriterion = smesh.GetCriterion(SMESH.FACE,SMESH.FT_BelongToGeom,Enveloppe,SMESH.FT_Undefined,SMESH.FT_Undefined)	
            aCriteria.append(aCriterion)
            aFilter = smesh.GetFilterFromCriteria(aCriteria)
            aFilter.SetMesh(Mesh_Inside.GetMesh())
            Enveloppe_face1 = Mesh_Inside.GroupOnFilter ( SMESH.FACE, self.__Name + '_Air_inside_enveloppe_faces'+str(i+istart), aFilter)
            Enveloppe_face2 = Mesh_Inside.GroupOnFilter ( SMESH.FACE, self.__Name + '_Air_inside_enveloppe_faces', aFilter)
            Enveloppe_face3 = Mesh_Inside.GroupOnFilter ( SMESH.FACE, 'Air_inside_enveloppe_faces', aFilter)
            
            ###Air inside Volumes
            try :
                aCriteria = []
                aCriterion = smesh.GetCriterion(SMESH.VOLUME,SMESH.FT_BelongToGeom,SMESH.FT_Undefined,Cable_column)
                aCriteria.append(aCriterion)
                aFilter = smesh.GetFilterFromCriteria(aCriteria)
                aFilter.SetMesh(Mesh_Inside.GetMesh())
                Cable_column_volume1 = Mesh_Inside.GroupOnFilter( SMESH.VOLUME, self.__Name + '_Cable_column'+str(i+istart), aFilter)
                Cable_column_voulme_2 = Mesh_Inside.GroupOnFilter( SMESH.VOLUME, self.__Name + '_Cable_column', aFilter)	
                Cable_column_voulme_3 = Mesh_Inside.GroupOnFilter( SMESH.VOLUME, 'Cable_column', aFilter)
            except : 
                pass
            
            for s, Drawer in enumerate(Drawer_mooved,0) : 
                aCriteria = []
                aCriterion = smesh.GetCriterion(SMESH.VOLUME,SMESH.FT_BelongToGeom,SMESH.FT_Undefined,Drawer)
                aCriteria.append(aCriterion)
                aFilter = smesh.GetFilterFromCriteria(aCriteria)
                aFilter.SetMesh(Mesh_Inside.GetMesh())
                Drawer1 = Mesh_Inside.GroupOnFilter( SMESH.VOLUME, self.__Name + '_Drawer'+str(i+istart)+'_'+str(s), aFilter)
                Drawer2 = Mesh_Inside.GroupOnFilter( SMESH.VOLUME, self.__Name + '_Drawer', aFilter)	
                Drawer3 = Mesh_Inside.GroupOnFilter( SMESH.VOLUME, 'Drawer', aFilter)
                
            for s, Grid_drawer in enumerate(Grid_drawer_mooved, 0):
                aCriteria = []
                aCriterion = smesh.GetCriterion(SMESH.VOLUME,SMESH.FT_BelongToGeom,SMESH.FT_Undefined,Grid_drawer)
                aCriteria.append(aCriterion)
                aFilter = smesh.GetFilterFromCriteria(aCriteria)
                aFilter.SetMesh(Mesh_Inside.GetMesh())
                Grid_drawer1 = Mesh_Inside.GroupOnFilter( SMESH.VOLUME, self.__Name + '_Grid_drawer'+str(i+istart)+'_'+str(s), aFilter)
                Grid_drawer2 = Mesh_Inside.GroupOnFilter( SMESH.VOLUME, self.__Name + '_Grid_drawer', aFilter)	
                Grid_drawer3 = Mesh_Inside.GroupOnFilter( SMESH.VOLUME, 'Grid_drawer', aFilter)	
                
            for s, Grid_cable_column in enumerate(Grid_cable_column_mooved, 0):
                aCriteria = []
                aCriterion = smesh.GetCriterion(SMESH.VOLUME,SMESH.FT_BelongToGeom,SMESH.FT_Undefined,Grid_cable_column)
                aCriteria.append(aCriterion)
                aFilter = smesh.GetFilterFromCriteria(aCriteria)
                aFilter.SetMesh(Mesh_Inside.GetMesh())
                Grid_drawer1 = Mesh_Inside.GroupOnFilter( SMESH.VOLUME, self.__Name + '_Grid_cable_column'+str(i+istart)+'_'+str(s), aFilter)
                Grid_drawer2 = Mesh_Inside.GroupOnFilter( SMESH.VOLUME, self.__Name + '_Grid_cable_column', aFilter)	
                Grid_drawer3 = Mesh_Inside.GroupOnFilter( SMESH.VOLUME, 'Grid_cable_column', aFilter)
            
            ###Air outside enveloppe_ faces
            aCriteria = []
            aCriterion = smesh.GetCriterion(SMESH.FACE,SMESH.FT_BelongToGeom,Enveloppe,SMESH.FT_Undefined,SMESH.FT_Undefined)	
            aCriteria.append(aCriterion)
            aFilter = smesh.GetFilterFromCriteria(aCriteria)
            aFilter.SetMesh(Mesh_Outside.GetMesh())
            Enveloppe_face1 = Mesh_Outside.GroupOnFilter ( SMESH.FACE, self.__Name + '_Air_outside_enveloppe_faces'+str(i+istart), aFilter)
            Enveloppe_face2 = Mesh_Outside.GroupOnFilter ( SMESH.FACE, self.__Name + '_Air_outside_enveloppe_faces', aFilter)
            Enveloppe_face3 = Mesh_Outside.GroupOnFilter ( SMESH.FACE, 'Air_outside_enveloppe_faces', aFilter)
            
             ###Air outside ground_ faces
            aCriteria = []
            aCriterion = smesh.GetCriterion(SMESH.FACE,SMESH.FT_BelongToGeom,Plane_ground,SMESH.FT_Undefined,SMESH.FT_Undefined)	
            aCriteria.append(aCriterion)
            aFilter = smesh.GetFilterFromCriteria(aCriteria)
            aFilter.SetMesh(Mesh_Outside.GetMesh())
            Air_outside_ground_face1 = Mesh_Outside.GroupOnFilter ( SMESH.FACE, self.__Name + '_Air_outside_ground_face'+str(i+istart), aFilter)
            Air_outside_ground_face2 = Mesh_Outside.GroupOnFilter ( SMESH.FACE, self.__Name + '_Air_outside_ground_face', aFilter)
            Air_outside_ground_face3 = Mesh_Outside.GroupOnFilter ( SMESH.FACE, 'Air_outside_ground_face', aFilter)
            
            
            
            
            ###Air outside inlet_outlet_face
            aCriteria = []
            aCriterion = smesh.GetCriterion(SMESH.FACE,SMESH.FT_FreeFaces,0,SMESH.FT_Undefined,SMESH.FT_LogicalAND)	
            aCriteria.append(aCriterion)
            aCriterion = smesh.GetCriterion(SMESH.FACE,SMESH.FT_LyingOnGeom,Air_domain_inside_partition,SMESH.FT_Undefined,SMESH.FT_Undefined)	
            aCriteria.append(aCriterion)
            aFilter = smesh.GetFilterFromCriteria(aCriteria)
            aFilter.SetMesh(Mesh_Outside.GetMesh())
            Enveloppe_face1 = Mesh_Outside.GroupOnFilter ( SMESH.FACE, self.__Name + '_Air outside inlet_outlet_faces'+str(i+istart), aFilter)
            Enveloppe_face2 = Mesh_Outside.GroupOnFilter ( SMESH.FACE, self.__Name + '_Air outside inlet_outlet_faces', aFilter)
            Enveloppe_face3 = Mesh_Outside.GroupOnFilter ( SMESH.FACE, 'Air outside inlet_outlet_faces', aFilter)
            
            # Air_inside_Emitter_face
            aCriteria = []
            aCriterion = smesh.GetCriterion(SMESH.FACE,SMESH.FT_BelongToGeom,Emitter,SMESH.FT_Undefined,SMESH.FT_Undefined)
            aCriteria.append(aCriterion)
            aFilter = smesh.GetFilterFromCriteria(aCriteria)
            aFilter.SetMesh(Mesh_Inside.GetMesh())
            Emitter_face1 = Mesh_Inside.GroupOnFilter ( SMESH.FACE, self.__Name + '_Air_inside_emitter_faces'+str(i+istart), aFilter)
            Emitter_face2 = Mesh_Inside.GroupOnFilter ( SMESH.FACE, self.__Name + '_Air_inside_emitter_faces', aFilter)
            Emitter_face3 = Mesh_Inside.GroupOnFilter ( SMESH.FACE, 'Air_inside_emitter_faces', aFilter)
            
            # Emitter_face
            aCriteria = []
            aCriterion = smesh.GetCriterion(SMESH.FACE,SMESH.FT_FreeFaces,0,SMESH.FT_Undefined,SMESH.FT_Undefined)
            aCriteria.append(aCriterion)
            aFilter = smesh.GetFilterFromCriteria(aCriteria)
            aFilter.SetMesh(Emitter_mesh.GetMesh())
            Emitter_face1 = Emitter_mesh.GroupOnFilter ( SMESH.FACE, self.__Name + '_Emitter_faces'+str(i+istart), aFilter)
            Emitter_face2 = Emitter_mesh.GroupOnFilter ( SMESH.FACE, self.__Name + '_Emitter_faces', aFilter)
            Emitter_face3 = Emitter_mesh.GroupOnFilter ( SMESH.FACE, 'Emitter_faces', aFilter)
            
            #Air_inside_Plate_faces
            aCriteria = []
            aCriterion = smesh.GetCriterion(SMESH.FACE,SMESH.FT_BelongToGeom,Plate_partition,SMESH.FT_Undefined,SMESH.FT_Undefined)
            aCriteria.append(aCriterion)
            aFilter = smesh.GetFilterFromCriteria(aCriteria)
            aFilter.SetMesh(Mesh_Inside.GetMesh())
            Emitter_face1 = Mesh_Inside.GroupOnFilter ( SMESH.FACE, self.__Name + '_Air_inside_plate_faces'+str(i+istart), aFilter)
            Emitter_face2 = Mesh_Inside.GroupOnFilter ( SMESH.FACE, self.__Name + '_Air_inside_plate_faces', aFilter)
            Emitter_face3 = Mesh_Inside.GroupOnFilter ( SMESH.FACE, 'Air_inside_plate_faces', aFilter)
            
            #Plate_faces
            aCriteria = []
            aCriterion = smesh.GetCriterion(SMESH.FACE,SMESH.FT_FreeFaces,0,SMESH.FT_Undefined,SMESH.FT_Undefined)
            aCriteria.append(aCriterion)
            aFilter = smesh.GetFilterFromCriteria(aCriteria)
            if not(self.grid_i==0 and self.grid_j==0):
                aFilter.SetMesh(Plate_inside_mesh.GetMesh())
                Emitter_face1 = Plate_inside_mesh.GroupOnFilter ( SMESH.FACE, self.__Name + '_Plate_faces'+str(i+istart), aFilter)
                Emitter_face2 = Plate_inside_mesh.GroupOnFilter ( SMESH.FACE, self.__Name + '_Plate_faces', aFilter)
                Emitter_face3 = Plate_inside_mesh.GroupOnFilter ( SMESH.FACE,'Plate_faces', aFilter)
            
            ### Exchange_grid_inside
            aCriteria = []
            aCriterion = smesh.GetCriterion(SMESH.VOLUME,SMESH.FT_BelongToGeom,SMESH.FT_Undefined,Exchange_grid,SMESH.FT_Undefined)
            aCriteria.append(aCriterion)
            aFilter = smesh.GetFilterFromCriteria(aCriteria)
            aFilter.SetMesh(Mesh_Inside.GetMesh())
            Exchange_grid_volume1 = Mesh_Inside.GroupOnFilter(SMESH.VOLUME, self.__Name + '_Exchange_grid_volume'+str(i+istart), aFilter)
            Exchange_grid_volume2 = Mesh_Inside.GroupOnFilter(SMESH.VOLUME, self.__Name + '_Exchange_grid_volume', aFilter)
            Exchange_grid_volume3 = Mesh_Inside.GroupOnFilter(SMESH.VOLUME,'Exchange_grid_volume', aFilter)
            
            ### Cabinet_Inlet_face
            aCriteria = []
            aCriterion = smesh.GetCriterion(SMESH.FACE,SMESH.FT_BelongToGeom,SMESH.FT_Undefined,Inlet)
            aCriteria.append(aCriterion)
            aFilter = smesh.GetFilterFromCriteria(aCriteria)
            aFilter.SetMesh(Mesh_Inside.GetMesh())
            Inlet_face = Mesh_Inside.GroupOnFilter( SMESH.FACE, self.__Name + '_Inlet_face'+str(i+istart), aFilter)
            Inlet_face2 = Mesh_Inside.GroupOnFilter( SMESH.FACE, self.__Name + '_Inlet_face', aFilter)
            Inlet_face3 = Mesh_Inside.GroupOnFilter( SMESH.FACE, 'Inlet_face', aFilter)
            
            ###Cabinet_inlet_volume
            aCriteria = []
            aCriterion = smesh.GetCriterion(SMESH.VOLUME,SMESH.FT_BelongToGeom,SMESH.FT_Undefined,Inlet)
            aCriteria.append(aCriterion)
            aFilter = smesh.GetFilterFromCriteria(aCriteria)
            aFilter.SetMesh(Mesh_Inside.GetMesh())
            Inlet_volume = Mesh_Inside.GroupOnFilter( SMESH.VOLUME, self.__Name + '_Inlet_volume'+str(i+istart), aFilter)
            Inlet_volume2 = Mesh_Inside.GroupOnFilter( SMESH.VOLUME, self.__Name + '_Inlet_volume', aFilter)
            Inlet_volume3 = Mesh_Inside.GroupOnFilter( SMESH.VOLUME, 'Inlet_volume', aFilter)

            ###Cabinet_outlet_volume
            aCriteria = []
            aCriterion = smesh.GetCriterion(SMESH.VOLUME,SMESH.FT_BelongToGeom,SMESH.FT_Undefined,Outlet)
            aCriteria.append(aCriterion)
            aFilter = smesh.GetFilterFromCriteria(aCriteria)
            aFilter.SetMesh(Mesh_Inside.GetMesh())
            Outlet_volume = Mesh_Inside.GroupOnFilter( SMESH.VOLUME, self.__Name + '_Outlet_volume'+str(i+istart), aFilter)
            Outlet_volume2 = Mesh_Inside.GroupOnFilter( SMESH.VOLUME, self.__Name + '_Outlet_volume', aFilter)
            Outlet_volume3 = Mesh_Inside.GroupOnFilter( SMESH.VOLUME, 'Outlet_volume', aFilter)
            
            ###Cabinet_Outlet_face
            aCriteria = []
            aCriterion = smesh.GetCriterion(SMESH.FACE,SMESH.FT_BelongToGeom,SMESH.FT_Undefined,Outlet)
            aCriteria.append(aCriterion)
            aFilter = smesh.GetFilterFromCriteria(aCriteria)
            aFilter.SetMesh(Mesh_Inside.GetMesh())
            Outlet_face = Mesh_Inside.GroupOnFilter( SMESH.FACE, self.__Name + '_Outlet_face'+str(i+istart), aFilter)
            Outlet_face2 = Mesh_Inside.GroupOnFilter( SMESH.FACE, self.__Name + '_Outlet_face', aFilter)
            Outlet_face3 = Mesh_Inside.GroupOnFilter( SMESH.FACE, 'Outlet_face', aFilter)
            
            ###Air_outside_faces
            aCriteria = []
            aCriterion = smesh.GetCriterion(SMESH.FACE,SMESH.FT_BelongToGeom,SMESH.FT_Undefined,Air_outside_Face2,SMESH.FT_LogicalAND)
            aCriteria.append(aCriterion)
            aFilter = smesh.GetFilterFromCriteria(aCriteria)
            aFilter.SetMesh(Mesh_Outside.GetMesh())
            Outlet_face = Mesh_Outside.GroupOnFilter( SMESH.FACE, self.__Name + '_Air_outside_faces'+str(i+istart), aFilter)
            Outlet_face2 = Mesh_Outside.GroupOnFilter( SMESH.FACE, self.__Name + '_Air_outside_faces', aFilter)
            Outlet_face3 = Mesh_Outside.GroupOnFilter( SMESH.FACE, 'Air_outside_faces', aFilter)
            
            ##Enveloppe_internal_faces
            aCriteria = []
            aCriterion = smesh.GetCriterion(SMESH.FACE,SMESH.FT_BelongToGeom,SMESH.FT_Undefined,Enveloppe,SMESH.FT_Undefined)
            aCriteria.append(aCriterion)
            aFilter = smesh.GetFilterFromCriteria(aCriteria)
            aFilter.SetMesh(Mesh_Inside.GetMesh())
            Enveloppe_face_1 = Mesh_Inside.GroupOnFilter( SMESH.FACE, self.__Name + '_Enveloppe_internal_faces'+str(i+istart), aFilter)
            Enveloppe_face_2 = Mesh_Inside.GroupOnFilter( SMESH.FACE, self.__Name + '_Enveloppe_internal_faces', aFilter)
            Enveloppe_face_3 = Mesh_Inside.GroupOnFilter( SMESH.FACE, 'Enveloppe_internal_faces', aFilter)
            
            ##Enveloppe_external_faces
            if H_air_out1 > 0 :
                aCriteria = []
                aCriterion = smesh.GetCriterion(SMESH.FACE,SMESH.FT_BelongToGeom,SMESH.FT_Undefined,Enveloppe,SMESH.FT_LogicalOR)
                aCriteria.append(aCriterion)
                if btb == True :
                    aCriterion = smesh.GetCriterion(SMESH.FACE,SMESH.FT_BelongToGeom,SMESH.FT_Undefined,Enveloppe_m,SMESH.FT_Undefined)
                    aCriteria.append(aCriterion)
                aFilter = smesh.GetFilterFromCriteria(aCriteria)
                aFilter.SetMesh(Mesh_Outside.GetMesh())
                Enveloppe_face_4 = Mesh_Outside.GroupOnFilter( SMESH.FACE, self.__Name + '_Enveloppe_external_faces'+str(i+istart), aFilter)
                Enveloppe_face_5 = Mesh_Outside.GroupOnFilter( SMESH.FACE, self.__Name + '_Enveloppe_external_faces', aFilter)
                Enveloppe_face_6 = Mesh_Outside.GroupOnFilter( SMESH.FACE, 'Enveloppe_external_faces', aFilter)
            else :
                aCriteria = []
                aCriterion = smesh.GetCriterion(SMESH.FACE,SMESH.FT_BelongToGeom,SMESH.FT_Undefined,Enveloppe_external_faces,SMESH.FT_LogicalAND)
                aCriteria.append(aCriterion)
                aFilter = smesh.GetFilterFromCriteria(aCriteria)
                aFilter.SetMesh(Enveloppe_mesh.GetMesh())
                Enveloppe_face_4 = Enveloppe_mesh.GroupOnFilter( SMESH.FACE, self.__Name + '_Enveloppe_external_faces'+str(i+istart), aFilter)
                Enveloppe_face_5 = Enveloppe_mesh.GroupOnFilter( SMESH.FACE, self.__Name + '_Enveloppe_external_faces', aFilter)
                Enveloppe_face_6 = Enveloppe_mesh.GroupOnFilter( SMESH.FACE, 'Enveloppe_external_faces', aFilter)
                
            ### Not_mooving_face_outside_air  --- fot boundary layer insertion
            if btb == True :
                aCriteria = []
                aCriterion = smesh.GetCriterion(SMESH.FACE,SMESH.FT_FreeFaces,SMESH.FT_Undefined,0,SMESH.FT_Undefined,SMESH.FT_LogicalAND)
                aCriteria.append(aCriterion)
                aCriterion = smesh.GetCriterion(SMESH.FACE,SMESH.FT_LyingOnGeom,Enveloppe,SMESH.FT_LogicalNOT,SMESH.FT_LogicalAND)
                aCriteria.append(aCriterion)
                aCriterion = smesh.GetCriterion(SMESH.FACE,SMESH.FT_LyingOnGeom,Inlet,SMESH.FT_LogicalNOT,SMESH.FT_LogicalAND)
                aCriteria.append(aCriterion)
                aCriterion = smesh.GetCriterion(SMESH.FACE,SMESH.FT_LyingOnGeom,Outlet,SMESH.FT_LogicalNOT,SMESH.FT_LogicalAND)
                aCriteria.append(aCriterion)
                aCriterion = smesh.GetCriterion(SMESH.FACE,SMESH.FT_LyingOnGeom,Enveloppe_m,SMESH.FT_LogicalNOT,SMESH.FT_LogicalAND)
                aCriteria.append(aCriterion)
                aCriterion = smesh.GetCriterion(SMESH.FACE,SMESH.FT_LyingOnGeom,Inlet_m,SMESH.FT_LogicalNOT,SMESH.FT_LogicalAND)
                aCriteria.append(aCriterion)
                aCriterion = smesh.GetCriterion(SMESH.FACE,SMESH.FT_LyingOnGeom,Outlet_m,SMESH.FT_LogicalNOT,SMESH.FT_Undefined)
                aCriteria.append(aCriterion)
                aFilter = smesh.GetFilterFromCriteria(aCriteria)
                aFilter.SetMesh(Mesh_Outside.GetMesh())
                No_bl1 = Mesh_Outside.GroupOnFilter ( SMESH.FACE, self.__Name + '_No_bl'+str(i+istart), aFilter)
                No_bl2 = Mesh_Outside.GroupOnFilter ( SMESH.FACE, self.__Name + '_No_bl', aFilter)
                No_bl3 = Mesh_Outside.GroupOnFilter ( SMESH.FACE, 'No_bl', aFilter)
                
            else :
                aCriteria = []
                aCriterion = smesh.GetCriterion(SMESH.FACE,SMESH.FT_FreeFaces,SMESH.FT_Undefined,0,SMESH.FT_Undefined,SMESH.FT_LogicalAND)
                aCriteria.append(aCriterion)
                aCriterion = smesh.GetCriterion(SMESH.FACE,SMESH.FT_LyingOnGeom,Enveloppe,SMESH.FT_LogicalNOT,SMESH.FT_LogicalAND)
                aCriteria.append(aCriterion)
                aCriterion = smesh.GetCriterion(SMESH.FACE,SMESH.FT_LyingOnGeom,Inlet,SMESH.FT_LogicalNOT,SMESH.FT_LogicalAND)
                aCriteria.append(aCriterion)
                aCriterion = smesh.GetCriterion(SMESH.FACE,SMESH.FT_LyingOnGeom,Outlet,SMESH.FT_Undefined,SMESH.FT_LogicalNOT)
                aCriteria.append(aCriterion)
                aFilter = smesh.GetFilterFromCriteria(aCriteria)
                aFilter.SetMesh(Mesh_Outside.GetMesh())
                No_bl1 = Mesh_Outside.GroupOnFilter ( SMESH.FACE, self.__Name + '_No_bl'+str(i+istart), aFilter)
                No_bl2 = Mesh_Outside.GroupOnFilter ( SMESH.FACE, self.__Name + '_No_bl', aFilter)
                No_bl3 = Mesh_Outside.GroupOnFilter ( SMESH.FACE, 'No_bl', aFilter)

            if Mesh_solid == True :
                
                ##Enveloppe_external_ground
                aCriteria = []
                aCriterion = smesh.GetCriterion(SMESH.FACE,SMESH.FT_BelongToGeom,SMESH.FT_Undefined,Enveloppe_external_face_ground,SMESH.FT_Undefined)
                aCriteria.append(aCriterion)
                aFilter = smesh.GetFilterFromCriteria(aCriteria)
                aFilter.SetMesh(Enveloppe_mesh.GetMesh())
                Enveloppe_external_face_ground_1 = Enveloppe_mesh.GroupOnFilter( SMESH.FACE, self.__Name + '_Enveloppe_external_face_ground'+str(i+istart), aFilter)
                Enveloppe_external_face_ground_2 = Enveloppe_mesh.GroupOnFilter( SMESH.FACE, self.__Name + '_Enveloppe_external_face_ground', aFilter)
                Enveloppe_external_face_ground_3 = Enveloppe_mesh.GroupOnFilter( SMESH.FACE, 'Enveloppe_external_face_ground', aFilter)
                
                #Enveloppe_solid
                aCriteria = []
                aCriterion = smesh.GetCriterion(SMESH.VOLUME,SMESH.FT_BelongToGeom,SMESH.FT_Undefined,Enveloppe_solid,SMESH.FT_Undefined)
                aCriteria.append(aCriterion)
                aFilter = smesh.GetFilterFromCriteria(aCriteria)
                aFilter.SetMesh(Enveloppe_mesh.GetMesh())
                Enveloppe_solid1 = Enveloppe_mesh.GroupOnFilter( SMESH.VOLUME, self.__Name + '_Enveloppe_solid'+str(i+istart), aFilter)
                Enveloppe_solid2 = Enveloppe_mesh.GroupOnFilter( SMESH.VOLUME, self.__Name + '_Enveloppe_solid', aFilter)	
                Enveloppe_solid3 = Enveloppe_mesh.GroupOnFilter( SMESH.VOLUME, 'Enveloppe_solid', aFilter)
                
                # Emitter_volume
                aCriteria = []
                aCriterion = smesh.GetCriterion(SMESH.VOLUME,SMESH.FT_BelongToGeom,Emitter,SMESH.FT_Undefined,SMESH.FT_Undefined)
                aCriteria.append(aCriterion)	
                aFilter = smesh.GetFilterFromCriteria(aCriteria)
                aFilter.SetMesh(Emitter_mesh.GetMesh())
                Emitter_solid1 = Emitter_mesh.GroupOnFilter ( SMESH.VOLUME, self.__Name + '_Emitter_solid'+str(i+istart), aFilter)
                Emitter_solid2 = Emitter_mesh.GroupOnFilter ( SMESH.VOLUME, self.__Name + '_Emitter_solid', aFilter)
                Emitter_solid3 = Emitter_mesh.GroupOnFilter ( SMESH.VOLUME, 'Emitter_solid', aFilter)

            if btb == True :
                Air_inside_volume_1_m = Mesh_Inside_m.GroupOnGeom(Air_domain_inside_partition_m,self.__Name + '_Air_inside_volume_m'+str(i+istart),SMESH.VOLUME)
                Air_inside_volume_2_m = Mesh_Inside_m.GroupOnGeom(Air_domain_inside_partition_m,self.__Name + '_Air_inside_volume',SMESH.VOLUME)
                Air_inside_volume_3_m = Mesh_Inside_m.GroupOnGeom(Air_domain_inside_partition_m,'Air_inside_volume',SMESH.VOLUME)
                try :
                    Plate_volume1_m= Plate_inside_mesh_m.GroupOnGeom(Plate_partition_m,self.__Name + '_Plate_volume_m'+str(i+istart),SMESH.VOLUME)
                    Plate_volume2_m = Plate_inside_mesh_m.GroupOnGeom(Plate_partition_m,self.__Name + '_Plate_volume',SMESH.VOLUME)
                    Plate_volume3_m = Plate_inside_mesh_m.GroupOnGeom(Plate_partition_m,'Plate_volume',SMESH.VOLUME)
                except :
                    pass
                
                ###Air inside enveloppe_ faces
                aCriteria = []
                aCriterion = smesh.GetCriterion(SMESH.FACE,SMESH.FT_BelongToGeom,Enveloppe_m,SMESH.FT_Undefined,SMESH.FT_Undefined)	
                aCriteria.append(aCriterion)
                aFilter = smesh.GetFilterFromCriteria(aCriteria)
                aFilter.SetMesh(Mesh_Inside_m.GetMesh())
                Enveloppe_face1 = Mesh_Inside_m.GroupOnFilter ( SMESH.FACE, self.__Name + '_Air_inside_enveloppe_faces_m'+str(i+istart), aFilter)
                Enveloppe_face2 = Mesh_Inside_m.GroupOnFilter ( SMESH.FACE, self.__Name + '_Air_inside_enveloppe_faces', aFilter)
                Enveloppe_face3 = Mesh_Inside_m.GroupOnFilter ( SMESH.FACE, 'Air_inside_enveloppe_faces', aFilter)
                
                ###Air inside volumes
                try :
                    aCriteria = []
                    aCriterion = smesh.GetCriterion(SMESH.VOLUME,SMESH.FT_BelongToGeom,SMESH.FT_Undefined,Cable_column_m)
                    aCriteria.append(aCriterion)
                    aFilter = smesh.GetFilterFromCriteria(aCriteria)
                    aFilter.SetMesh(Mesh_Inside_m.GetMesh())
                    Cable_column_volume1_m = Mesh_Inside_m.GroupOnFilter( SMESH.VOLUME, self.__Name + '_Cable_column_m'+str(i+istart), aFilter)
                    Cable_column_voulme2_m = Mesh_Inside_m.GroupOnFilter( SMESH.VOLUME, self.__Name + '_Cable_column', aFilter)
                    Cable_column_voulme3_m = Mesh_Inside_m.GroupOnFilter( SMESH.VOLUME, 'Cable_column', aFilter)
                except : 
                    pass
                
                for s, Drawer in enumerate(Drawer_mooved_m,0) : 
                    aCriteria = []
                    aCriterion = smesh.GetCriterion(SMESH.VOLUME,SMESH.FT_BelongToGeom,SMESH.FT_Undefined,Drawer)
                    aCriteria.append(aCriterion)
                    aFilter = smesh.GetFilterFromCriteria(aCriteria)
                    aFilter.SetMesh(Mesh_Inside_m.GetMesh())
                    Drawer1 = Mesh_Inside_m.GroupOnFilter( SMESH.VOLUME, self.__Name + '_Drawer_m'+str(i+istart)+'_'+str(s), aFilter)
                    Drawer2 = Mesh_Inside_m.GroupOnFilter( SMESH.VOLUME, self.__Name + '_Drawer', aFilter)
                    Drawer3 = Mesh_Inside_m.GroupOnFilter( SMESH.VOLUME, 'Drawer', aFilter)	
                    
                for s, Grid_drawer in enumerate(Grid_drawer_mooved_m, 0):
                    aCriteria = []
                    aCriterion = smesh.GetCriterion(SMESH.VOLUME,SMESH.FT_BelongToGeom,SMESH.FT_Undefined,Grid_drawer)
                    aCriteria.append(aCriterion)
                    aFilter = smesh.GetFilterFromCriteria(aCriteria)
                    aFilter.SetMesh(Mesh_Inside_m.GetMesh())
                    Grid_drawer1 = Mesh_Inside_m.GroupOnFilter( SMESH.VOLUME, self.__Name + '_Grid_drawer_m'+str(i+istart)+'_'+str(s), aFilter)
                    Grid_drawer2 = Mesh_Inside_m.GroupOnFilter( SMESH.VOLUME, self.__Name + '_Grid_drawer', aFilter)
                    Grid_drawer3 = Mesh_Inside_m.GroupOnFilter( SMESH.VOLUME, 'Grid_drawer', aFilter)
                
                for s, Grid_cable_column in enumerate(Grid_cable_column_mooved_m, 0):
                    aCriteria = []
                    aCriterion = smesh.GetCriterion(SMESH.VOLUME,SMESH.FT_BelongToGeom,SMESH.FT_Undefined,Grid_cable_column)
                    aCriteria.append(aCriterion)
                    aFilter = smesh.GetFilterFromCriteria(aCriteria)
                    aFilter.SetMesh(Mesh_Inside_m.GetMesh())
                    Grid_drawer1 = Mesh_Inside_m.GroupOnFilter( SMESH.VOLUME, self.__Name + '_Grid_cable_column_m'+str(i+istart)+'_'+str(s), aFilter)
                    Grid_drawer2 = Mesh_Inside_m.GroupOnFilter( SMESH.VOLUME, self.__Name + '_Grid_cable_column', aFilter)	
                    Grid_drawer3 = Mesh_Inside_m.GroupOnFilter( SMESH.VOLUME, 'Grid_cable_column', aFilter)	
                
                ###Air outside enveloppe_ faces
                aCriteria = []
                aCriterion = smesh.GetCriterion(SMESH.FACE,SMESH.FT_BelongToGeom,Enveloppe_m,SMESH.FT_Undefined,SMESH.FT_Undefined)	
                aCriteria.append(aCriterion)
                aCriterion = smesh.GetCriterion(SMESH.FACE,SMESH.FT_BelongToGeom,Enveloppe_m,SMESH.FT_Undefined,SMESH.FT_Undefined)	
                aCriteria.append(aCriterion)
                aFilter = smesh.GetFilterFromCriteria(aCriteria)
                aFilter.SetMesh(Mesh_Outside.GetMesh())
                Enveloppe_face1 = Mesh_Outside.GroupOnFilter ( SMESH.FACE, self.__Name + '_Air_outside_enveloppe_faces_m'+str(i+istart), aFilter)
                Enveloppe_face2 = Mesh_Outside.GroupOnFilter ( SMESH.FACE, self.__Name + '_Air_outside_enveloppe_faces', aFilter)
                Enveloppe_face3 = Mesh_Outside.GroupOnFilter ( SMESH.FACE, 'Air_outside_enveloppe_faces', aFilter)
                
                        ###Air outside inlet_outlet_faces
                aCriteria = []
                aCriterion = smesh.GetCriterion(SMESH.FACE,SMESH.FT_FreeFaces,0,SMESH.FT_Undefined,SMESH.FT_LogicalAND)	
                aCriteria.append(aCriterion)
                aCriterion = smesh.GetCriterion(SMESH.FACE,SMESH.FT_LyingOnGeom,Air_domain_inside_partition_m,SMESH.FT_Undefined,SMESH.FT_Undefined)	
                aCriteria.append(aCriterion)
                aFilter = smesh.GetFilterFromCriteria(aCriteria)
                aFilter.SetMesh(Mesh_Outside.GetMesh())
                Enveloppe_face1 = Mesh_Outside.GroupOnFilter ( SMESH.FACE, self.__Name + '_Air outside inlet_outlet_faces_m'+str(i+istart), aFilter)
                Enveloppe_face2 = Mesh_Outside.GroupOnFilter ( SMESH.FACE, self.__Name + '_Air outside inlet_outlet_faces', aFilter)
                Enveloppe_face3 = Mesh_Outside.GroupOnFilter ( SMESH.FACE, 'Air outside inlet_outlet_faces', aFilter)
                
                # Air_inside_Emitter_face
                aCriteria = []
                aCriterion = smesh.GetCriterion(SMESH.FACE,SMESH.FT_BelongToGeom,Emitter_m,SMESH.FT_Undefined,SMESH.FT_Undefined)
                aCriteria.append(aCriterion)
                aFilter = smesh.GetFilterFromCriteria(aCriteria)
                aFilter.SetMesh(Mesh_Inside_m.GetMesh())
                Emitter_face1 = Mesh_Inside_m.GroupOnFilter ( SMESH.FACE, self.__Name + '_Air_inside_emitter_faces_m'+str(i+istart), aFilter)
                Emitter_face2 = Mesh_Inside_m.GroupOnFilter ( SMESH.FACE, self.__Name + '_Air_inside_emitter_faces', aFilter)
                Emitter_face3 = Mesh_Inside_m.GroupOnFilter ( SMESH.FACE, 'Air_inside_emitter_faces', aFilter)
                
                # Emitter_faces
                aCriteria = []
                aCriterion = smesh.GetCriterion(SMESH.FACE,SMESH.FT_FreeFaces,0,SMESH.FT_Undefined,SMESH.FT_Undefined)
                aCriteria.append(aCriterion)
                aFilter = smesh.GetFilterFromCriteria(aCriteria)
                aFilter.SetMesh(Emitter_mesh_m.GetMesh())
                Emitter_face1 = Emitter_mesh_m.GroupOnFilter ( SMESH.FACE, self.__Name + '_Emitter_faces_m'+str(i+istart), aFilter)
                Emitter_face2 = Emitter_mesh_m.GroupOnFilter ( SMESH.FACE, self.__Name + '_Emitter_faces', aFilter)
                Emitter_face3 = Emitter_mesh_m.GroupOnFilter ( SMESH.FACE, 'Emitter_faces', aFilter)
                
                try :
                #Air_inside_Plate_faces
                    aCriteria = []
                    aCriterion = smesh.GetCriterion(SMESH.FACE,SMESH.FT_BelongToGeom,Plate_partition_m,SMESH.FT_Undefined,SMESH.FT_Undefined)
                    aCriteria.append(aCriterion)
                    aFilter = smesh.GetFilterFromCriteria(aCriteria)
                    aFilter.SetMesh(Mesh_Inside_m.GetMesh())
                    Emitter_face1 = Mesh_Inside_m.GroupOnFilter ( SMESH.FACE, self.__Name + '_Air_inside_plate_faces_m'+str(i+istart), aFilter)
                    Emitter_face2 = Mesh_Inside_m.GroupOnFilter ( SMESH.FACE, self.__Name + '_Air_inside_plate_faces', aFilter)
                    Emitter_face3 = Mesh_Inside_m.GroupOnFilter ( SMESH.FACE, 'Air_inside_plate_faces', aFilter)
                    #Plate_faces
                    aCriteria = []
                    aCriterion = smesh.GetCriterion(SMESH.FACE,SMESH.FT_FreeFaces,0,SMESH.FT_Undefined,SMESH.FT_Undefined)
                    aCriteria.append(aCriterion)
                    aFilter = smesh.GetFilterFromCriteria(aCriteria)
                    aFilter.SetMesh(Plate_inside_mesh_m.GetMesh())
                    Emitter_face1 = Plate_inside_mesh_m.GroupOnFilter ( SMESH.FACE, self.__Name + '_Air_inside_plate_faces_m'+str(i+istart), aFilter)
                    Emitter_face2 = Plate_inside_mesh_m.GroupOnFilter ( SMESH.FACE, self.__Name + '_Air_inside_plate_faces', aFilter)
                    Emitter_face3 = Plate_inside_mesh_m.GroupOnFilter ( SMESH.FACE, 'Air_inside_plate_faces', aFilter)
                    ### Exchange_grid_inside
                    aCriteria = []
                    aCriterion = smesh.GetCriterion(SMESH.VOLUME,SMESH.FT_BelongToGeom,SMESH.FT_Undefined,Exchange_grid_m,SMESH.FT_Undefined)
                    aCriteria.append(aCriterion)
                    aFilter = smesh.GetFilterFromCriteria(aCriteria)
                    aFilter.SetMesh(Mesh_Inside_m.GetMesh())
                    Exchange_grid_volume1 = Mesh_Inside_m.GroupOnFilter(SMESH.VOLUME, self.__Name + '_Exchange_grid_volume_m'+str(i+istart), aFilter)
                    Exchange_grid_volume2 = Mesh_Inside_m.GroupOnFilter(SMESH.VOLUME, self.__Name + '_Exchange_grid_volume', aFilter)
                    Exchange_grid_volume3 = Mesh_Inside_m.GroupOnFilter(SMESH.VOLUME, 'Exchange_grid_volume', aFilter)
                except:
                    pass
                
                ### Cabinet_Inlet_face
                aCriteria = []
                aCriterion = smesh.GetCriterion(SMESH.FACE,SMESH.FT_BelongToGeom,SMESH.FT_Undefined,Inlet_m)
                aCriteria.append(aCriterion)
                aFilter = smesh.GetFilterFromCriteria(aCriteria)
                aFilter.SetMesh(Mesh_Inside_m.GetMesh())
                Inlet_face = Mesh_Inside_m.GroupOnFilter( SMESH.FACE, self.__Name + '_Inlet_face_m'+str(i+istart), aFilter)
                Inlet_face2 = Mesh_Inside_m.GroupOnFilter( SMESH.FACE, self.__Name + '_Inlet_face', aFilter)
                Inlet_face3 = Mesh_Inside_m.GroupOnFilter( SMESH.FACE, 'Inlet_face', aFilter)
                
                ###Cabinet_inlet_volume
                aCriteria = []
                aCriterion = smesh.GetCriterion(SMESH.VOLUME,SMESH.FT_BelongToGeom,SMESH.FT_Undefined,Inlet_m)
                aCriteria.append(aCriterion)
                aFilter = smesh.GetFilterFromCriteria(aCriteria)
                aFilter.SetMesh(Mesh_Inside_m.GetMesh())
                Inlet_volume = Mesh_Inside_m.GroupOnFilter( SMESH.VOLUME, self.__Name + '_Inlet_volume_m'+str(i+istart), aFilter)
                Inlet_volume2 = Mesh_Inside_m.GroupOnFilter( SMESH.VOLUME, self.__Name + '_Inlet_volume', aFilter)
                Inlet_volume3 = Mesh_Inside_m.GroupOnFilter( SMESH.VOLUME, 'Inlet_volume', aFilter)

                ###Cabinet_outlet_volume
                aCriteria = []
                aCriterion = smesh.GetCriterion(SMESH.VOLUME,SMESH.FT_BelongToGeom,SMESH.FT_Undefined,Outlet_m)
                aCriteria.append(aCriterion)
                aFilter = smesh.GetFilterFromCriteria(aCriteria)
                aFilter.SetMesh(Mesh_Inside_m.GetMesh())
                Outlet_volume = Mesh_Inside_m.GroupOnFilter( SMESH.VOLUME, self.__Name + '_Outlet_volume_m'+str(i+istart), aFilter)
                Outlet_volume2 = Mesh_Inside_m.GroupOnFilter( SMESH.VOLUME, self.__Name + '_Outlet_volume', aFilter)
                Outlet_volume3 = Mesh_Inside_m.GroupOnFilter( SMESH.VOLUME, 'Outlet_volume', aFilter)
                
                ###Cabinet_Outlet_face
                aCriteria = []
                aCriterion = smesh.GetCriterion(SMESH.FACE,SMESH.FT_BelongToGeom,SMESH.FT_Undefined,Outlet_m)
                aCriteria.append(aCriterion)
                aFilter = smesh.GetFilterFromCriteria(aCriteria)
                aFilter.SetMesh(Mesh_Inside_m.GetMesh())
                Outlet_face = Mesh_Inside_m.GroupOnFilter( SMESH.FACE, self.__Name + '_Outlet_face_m'+str(i+istart), aFilter)
                Outlet_face2 = Mesh_Inside_m.GroupOnFilter( SMESH.FACE, self.__Name + '_Outlet_face', aFilter)
                Outlet_face3 = Mesh_Inside_m.GroupOnFilter( SMESH.FACE, 'Outlet_face', aFilter)
                
                ##Enveloppe_internal_faces
                aCriteria = []
                aCriterion = smesh.GetCriterion(SMESH.FACE,SMESH.FT_BelongToGeom,SMESH.FT_Undefined,Enveloppe_m,SMESH.FT_Undefined)
                aCriteria.append(aCriterion)
                aFilter = smesh.GetFilterFromCriteria(aCriteria)
                aFilter.SetMesh(Mesh_Inside.GetMesh())
                Enveloppe_face_1 = Mesh_Inside_m.GroupOnFilter( SMESH.FACE, self.__Name + '_Enveloppe_internal_faces_m'+str(i+istart), aFilter)
                Enveloppe_face_2 = Mesh_Inside_m.GroupOnFilter( SMESH.FACE, self.__Name + '_Enveloppe_internal_faces', aFilter)
                Enveloppe_face_2 = Mesh_Inside_m.GroupOnFilter( SMESH.FACE, 'Enveloppe_internal_faces', aFilter)
                
                ##Enveloppe_external_faces
                if H_air_out1 == 0 :
                    aCriteria = []
                    aCriterion = smesh.GetCriterion(SMESH.FACE,SMESH.FT_BelongToGeom,SMESH.FT_Undefined,Enveloppe_external_faces_m,SMESH.FT_LogicalAND)
                    aCriteria.append(aCriterion)
                    aFilter = smesh.GetFilterFromCriteria(aCriteria)
                    aFilter.SetMesh(Enveloppe_mesh_m.GetMesh())
                    Enveloppe_face_4 = Enveloppe_mesh_m.GroupOnFilter( SMESH.FACE, self.__Name + '_Enveloppe_external_faces_m'+str(i+istart), aFilter)
                    Enveloppe_face_5 = Enveloppe_mesh_m.GroupOnFilter( SMESH.FACE, self.__Name + '_Enveloppe_external_faces', aFilter)
                    Enveloppe_face_6 = Enveloppe_mesh_m.GroupOnFilter( SMESH.FACE, 'Enveloppe_external_faces', aFilter)

                if Mesh_solid == True :
                    ##Enveloppe_external_ground
                    aCriteria = []
                    aCriterion = smesh.GetCriterion(SMESH.FACE,SMESH.FT_BelongToGeom,SMESH.FT_Undefined,Enveloppe_external_face_ground_m,SMESH.FT_Undefined)
                    aCriteria.append(aCriterion)
                    aFilter = smesh.GetFilterFromCriteria(aCriteria)
                    aFilter.SetMesh(Enveloppe_mesh_m.GetMesh())
                    Enveloppe_external_face_ground_1 = Enveloppe_mesh_m.GroupOnFilter( SMESH.FACE, self.__Name + '_Enveloppe_external_face_ground_m'+str(i+istart), aFilter)
                    Enveloppe_external_face_ground_2 = Enveloppe_mesh_m.GroupOnFilter( SMESH.FACE, self.__Name + '_Enveloppe_external_face_ground', aFilter)
                    Enveloppe_external_face_ground_3 = Enveloppe_mesh_m.GroupOnFilter( SMESH.FACE, 'Enveloppe_external_face_ground', aFilter)
                    
                    #Enveloppe_solid
                    aCriteria = []
                    aCriterion = smesh.GetCriterion(SMESH.VOLUME,SMESH.FT_BelongToGeom,SMESH.FT_Undefined,Enveloppe_solid_m,SMESH.FT_Undefined)
                    aCriteria.append(aCriterion)
                    aFilter = smesh.GetFilterFromCriteria(aCriteria)
                    aFilter.SetMesh(Enveloppe_mesh_m.GetMesh())
                    Enveloppe_solid1 = Enveloppe_mesh_m.GroupOnFilter( SMESH.VOLUME, self.__Name + '_Enveloppe_solid_m'+str(i+istart), aFilter)
                    Enveloppe_solid2 = Enveloppe_mesh_m.GroupOnFilter( SMESH.VOLUME, self.__Name + '_Enveloppe_solid', aFilter)	
                    Enveloppe_solid3 = Enveloppe_mesh_m.GroupOnFilter( SMESH.VOLUME, 'Enveloppe_solid', aFilter)
                    
                    # Emitter_volume
                    aCriteria = []
                    aCriterion = smesh.GetCriterion(SMESH.VOLUME,SMESH.FT_BelongToGeom,Emitter_m,SMESH.FT_Undefined,SMESH.FT_Undefined)
                    aCriteria.append(aCriterion)	
                    aFilter = smesh.GetFilterFromCriteria(aCriteria)
                    aFilter.SetMesh(Emitter_mesh_m.GetMesh())
                    Emitter_solid1 = Emitter_mesh_m.GroupOnFilter ( SMESH.VOLUME, self.__Name + '_Emitter_solid_m'+str(i+istart), aFilter)
                    Emitter_solid2 = Emitter_mesh_m.GroupOnFilter ( SMESH.VOLUME, self.__Name + '_Emitter_solid', aFilter)
                    Emitter_solid3 = Emitter_mesh_m.GroupOnFilter ( SMESH.VOLUME, 'Emitter_solid', aFilter)


        if btb == True :
            
            Output_outside_air_L = (n-1)*Distance_var+ n*Cabinet_external_L + outside_size*2 
            Output_outside_air_W = Cabinet_external_W*2 + outside_size*2
            Output_outside_air_H = Cabinet_external_H + H_air_out1

        else :

            Output_outside_air_L = (n-1)*Distance_var+ n*Cabinet_external_L + outside_size*2 
            Output_outside_air_W = Cabinet_external_W + outside_size*2
            Output_outside_air_H = Cabinet_external_H + H_air_out1
            
        if (angle == 0)\
            or (angle==180)\
            or (angle==-180) :	
            Box_L=Output_outside_air_L
            Box_W=Output_outside_air_W
            Box_H=Output_outside_air_H	
        elif (angle == 90)\
            or (angle==270) \
            or (angle==-90) :
            Box_L=Output_outside_air_W
            Box_W=Output_outside_air_L
            Box_H=Output_outside_air_H
            
        Box1 = other_boxes.box(name=self.__Name+'_'+str(istart))
        Box1.set_dimension(L=Box_L,W=Box_W,H=Box_H,DL=DL_room-outside_size,DW=DW_room-outside_size,DH=DH,Cut=True)

            
            
class Meshes():
    """
    Class to store Cabinet Meshes once computed 
    Enable to loop on them and dump them in a path
    """
    def __init__(self):
        self.Meshes=[]
        self.Names=[]
        self.dumpPathes=[]
        
    def addMesh(self,mesh, name, dumpPath):
        self.Meshes.append(mesh)
        self.Names.append(name)
        self.dumpPathes.append(dumpPath)
        
    def dumpMeshes(self):
        mesh_list=[]
        for m_id in range(len(self.Meshes)):
            mesh=self.Meshes[m_id]
            name=self.Names[m_id]
            dumpPath=self.dumpPathes[m_id]
            m=self.export_Mesh(mesh=mesh, 
                               name=name, 
                               dumpPath=dumpPath)
            mesh_list.append(m)
            
        return mesh_list
            
    def export_Mesh(self,mesh,name,dumpPath):
        filename=os.path.join(dumpPath,
                              name+'.med')
        filename=os.path.abspath(filename)
        
        try :
            mesh.ExportMED(filename,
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
