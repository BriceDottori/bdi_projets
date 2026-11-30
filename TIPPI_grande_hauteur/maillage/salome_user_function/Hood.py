import math

class Hoods() :
    def __init__(self,geompy,smesh):
        self.__Names=[] #list of name of created Hoods
        self.__Hoods = [] # list of Hoods object
        self.__n_Hoods=0 # Number of Hood objects
        
        #geom and mesh builder
        self.__geompy=geompy
        self.__smesh=smesh
        
    #Function to select a Hood, the hood is created if not already existed
    def hood(self,name):
        hood_index=0
        if name not in self.__Names:
            self.__Hoods.append(Hood(geompy=self.__geompy,smesh=self.__smesh,name=name))
            self.__Names.append(name)
            self.__n_Hoods += 1
    
        hood_index=self.__Names.index(name)
        
        return self.__Hoods[hood_index] #Return the hood object
    
    #Function to get the list of all Hoods objects
    def get_hood(self):
        return self.__Hoods
    
    #Function to get the list of all Hood objects
    def get_names(self) :
        return self.__Names   

class Hood() : 
    def __init__(self,geompy,smesh,name):
        self.__Name = name #Hood name
        self.Outlet_L= 0.0 #Length of the base of the hood (generally the Length of the outlet)
        self.Outlet_W= 0.0 # Width of the base of the hood, generally the width of the outlet
        self.Outlet_DL=0.0 #Hood X translation (Origin translation)
        self.Outlet_DW=0.0 #Hood Y translation (Origin translation)
        self.Outlet_DH=0.0 #Hood Z translation (Origin translation)
        self.Tool = 'Geom' #Tool used to create CAD, default : geom
        self.Thickness =0.0 # Steel thickness
        self.H1 = 0.0 # Duct height , see userguide
        self.H2 = 0.0 # total height of the hood
        self.Hood_L = 0.0 # Length of the larger dimension of the hood (downside)
        self.Hood_W = 0.0 # WIdth of the larger dimension of the hood[downside)
        self.Duct_angle = 0.0 # Angle of the ducted hood, not used for rectangular hood
        self.Exhaust_hood_test = 0 # Hood configuration : 1 : rectangular hood, 2 : ducted hood
        self.other_boxes = None # Class to store boxes used to cut the room with
    
        #geompy object for consruction
        self.__geompy=geompy
        self.__smesh=smesh
        
    def set_dimension(self,
                      Outlet_L,
                      Outlet_W,
                      Outlet_DL,
                      Outlet_DW,
                      Outlet_DH,
                      Thickness,
                      H1,
                      H2,
                      Hood_L,
                      Hood_W,
                      Duct_angle,
                      Exhaust_hood_test,
                      other_boxes) :
    
        self.Outlet_L= Outlet_L #Length of the base of the hood (generally the Length of the outlet)
        self.Outlet_W= Outlet_W # Width of the base of the hood, generally the width of the outlet
        self.Outlet_DL=Outlet_DL #Hood X translation (Origin translation)
        self.Outlet_DW=Outlet_DW #Hood Y translation (Origin translation)
        self.Outlet_DH=Outlet_DH #Hood Z translation (Origin translation)
        self.Tool = 'Geom' #Tool used to create CAD, default : geom
        self.Thickness =Thickness # Steel thickness
        self.H1 = H1# Duct height , see userguide
        self.H2 = H2# total height of the hood
        self.Hood_L = Hood_L# Length of the larger dimension of the hood (downside)
        self.Hood_W = Hood_W# WIdth of the larger dimension of the hood[downside)
        self.Duct_angle = Duct_angle# Angle of the ducted hood, not used for rectangular hood
        self.Exhaust_hood_test = Exhaust_hood_test# Hood configuration : 1 : rectangular hood, 2 : ducted hood
        self.other_boxes = other_boxes # Class to store boxes used to cut the room with
    
    def Generate(self) :
        #Generation with geom method
        if self.Tool == 'Geom' :
            self.Generate_Geom()
            
        #Generation with shaper method
        elif self.Tool == 'Shaper' :
            print('Error, Shaper CAD is not supported yet for creation of %s' %self.__Name)
            
        #Generation with other method not recognized : error
        else :
            print('Error, The tool specified is not recognize for creation of %s' %self.__Name)
            
    def Generate_Geom(self) :
        
        geompy=self.__geompy
        
        ind_outlet = ''
        
        Box_hood = []
        Box_hood_partition = []
        
        self.Duct_angle_rad = math.radians(self.Duct_angle)
        Diff_high = self.Outlet_L*math.tan(self.Duct_angle_rad)
        X1 = self.Hood_L/2 - self.Outlet_L/2
        Y1 = math.sqrt(X1**2 + self.H2**2)
        X2 = self.Hood_W/2 - self.Outlet_W/2
        Y2 = math.sqrt(X2**2 + self.H2**2)
        
    ###Creation of the point and line of the duct and the hood
        ##point below the duct and in the center of the hood. "bis" is for the point created with the thickness 
        if self.Exhaust_hood_test == 1 :
            
            Vertex_1 = geompy.MakeVertex(0, 0, -self.H1-self.Thickness)
            Vertex_2 = geompy.MakeVertex(self.Outlet_L, 0, -self.H1-self.Thickness)
            Vertex_3 = geompy.MakeVertex(self.Outlet_L, self.Outlet_W, -self.H1-self.Thickness)
            Vertex_4 = geompy.MakeVertex(0, self.Outlet_W, -self.H1-self.Thickness)
            
            Vertex_1bis = geompy.MakeVertex(-self.Thickness, -self.Thickness, -self.H1)
            Vertex_2bis = geompy.MakeVertex(self.Outlet_L+self.Thickness, -self.Thickness, -self.H1)
            Vertex_3bis = geompy.MakeVertex(self.Outlet_L+self.Thickness, self.Outlet_W+self.Thickness, -self.H1)
            Vertex_4bis = geompy.MakeVertex(-self.Thickness, self.Outlet_W+self.Thickness, -self.H1)

                ##Point upside the duct. "bis" is for the point created with the thickness:
            Vertex_01 = geompy.MakeVertex(0,0,0)
            Vertex_02 = geompy.MakeVertex(self.Outlet_L, 0,0)
            Vertex_03 = geompy.MakeVertex(self.Outlet_L, self.Outlet_W,0)
            Vertex_04 = geompy.MakeVertex(0,self.Outlet_W, 0)
            
            Vertex_01bis = geompy.MakeVertex(-self.Thickness,-self.Thickness,0)
            Vertex_02bis = geompy.MakeVertex(self.Outlet_L+self.Thickness, -self.Thickness,0)
            Vertex_03bis = geompy.MakeVertex(self.Outlet_L+self.Thickness, self.Outlet_W+self.Thickness,0)
            Vertex_04bis = geompy.MakeVertex(-self.Thickness,self.Outlet_W+self.Thickness, 0)

                #point in the extremmity of the hood. "bis" is for the point created with the thickness :
            
            Vertex_5 = geompy.MakeVertex(-X1, -X2, -self.H2)
            Vertex_6 = geompy.MakeVertex(self.Outlet_L+X1,-X2, -self.H2)
            Vertex_7 = geompy.MakeVertex(self.Outlet_L+X1,self.Outlet_W+X2, -self.H2)
            Vertex_8 = geompy.MakeVertex(-X1,self.Outlet_W+X2, -self.H2)

            Vertex_5bis = geompy.MakeVertex(-X1, -X2, -self.H2+self.Thickness)
            Vertex_6bis = geompy.MakeVertex(self.Outlet_L+X1,-X2, -self.H2+self.Thickness)
            Vertex_7bis = geompy.MakeVertex(self.Outlet_L+X1,self.Outlet_W+X2, -self.H2+self.Thickness)
            Vertex_8bis = geompy.MakeVertex(-X1,self.Outlet_W+X2, -self.H2+self.Thickness)

                #point for partionning
            Vertex_partition1 = geompy.MakeVertex(-X1,-X2, 0)
            Vertex_partition2 = geompy.MakeVertex(-self.Thickness, -self.Thickness, 0)
            Vertex_partition3 = geompy.MakeVertex(+self.Outlet_L+X1,-X2, 0)
            Vertex_partition4 = geompy.MakeVertex(self.Thickness+self.Outlet_L,-self.Thickness, 0)

            Vertex_partition5 = geompy.MakeVertex(+self.Outlet_L+X1,+X2+self.Outlet_W, 0)
            Vertex_partition6 = geompy.MakeVertex(self.Thickness+self.Outlet_L,+self.Thickness+self.Outlet_W, 0)
            Vertex_partition7 = geompy.MakeVertex(-X1,+self.Outlet_W+X2, 0)
            Vertex_partition8 = geompy.MakeVertex(-self.Thickness,+self.Thickness+self.Outlet_W, 0)

            Vertex_partition9 = geompy.MakeVertex(-X1,-X2, -self.H2+self.Thickness)
            Vertex_partition10 = geompy.MakeVertex(-self.Thickness, -self.Thickness, -self.H1)
            Vertex_partition11 = geompy.MakeVertex(self.Outlet_L+X1,-X2, -self.H2+self.Thickness)
            Vertex_partition12 = geompy.MakeVertex(self.Thickness+self.Outlet_L,-self.Thickness, -self.H1)

            Vertex_partition13 = geompy.MakeVertex(+self.Outlet_L+X1,+X2+self.Outlet_W, -self.H2+self.Thickness)
            Vertex_partition14 = geompy.MakeVertex(self.Thickness+self.Outlet_L,+self.Thickness+self.Outlet_W, -self.H1)
            Vertex_partition15 = geompy.MakeVertex(-X1,+self.Outlet_W+X2, -self.H2+self.Thickness)
            Vertex_partition16 = geompy.MakeVertex(-self.Thickness,+self.Thickness+self.Outlet_W, -self.H1)

            #Lines
                ###Duct lines
                    ##Lines below the duct
            Line1_2 = geompy.MakeLineTwoPnt(Vertex_1, Vertex_2)
            Line2_3 = geompy.MakeLineTwoPnt(Vertex_2, Vertex_3)
            Line3_4 = geompy.MakeLineTwoPnt(Vertex_3, Vertex_4)
            Line4_1 = geompy.MakeLineTwoPnt(Vertex_4, Vertex_1)

                    ## Lines upside the duct
            Line01_02 =  geompy.MakeLineTwoPnt(Vertex_01, Vertex_02)
            Line02_03 =  geompy.MakeLineTwoPnt(Vertex_02, Vertex_03)
            Line03_04 =  geompy.MakeLineTwoPnt(Vertex_03, Vertex_04)
            Line04_01 =  geompy.MakeLineTwoPnt(Vertex_04, Vertex_01)

                    ## Lines Below the duct with thickness		
            Line1bis_2bis = geompy.MakeLineTwoPnt(Vertex_1bis, Vertex_2bis)
            Line2bis_3bis = geompy.MakeLineTwoPnt(Vertex_2bis, Vertex_3bis)
            Line3bis_4bis = geompy.MakeLineTwoPnt(Vertex_3bis, Vertex_4bis)
            Line4bis_1bis = geompy.MakeLineTwoPnt(Vertex_4bis, Vertex_1bis)

                    ## Lines upside the duct with thickness around
            Line01bis_02bis =  geompy.MakeLineTwoPnt(Vertex_01bis, Vertex_02bis)
            Line02bis_03bis =  geompy.MakeLineTwoPnt(Vertex_02bis, Vertex_03bis)
            Line03bis_04bis =  geompy.MakeLineTwoPnt(Vertex_03bis, Vertex_04bis)
            Line04bis_01bis =  geompy.MakeLineTwoPnt(Vertex_04bis, Vertex_01bis)

                    ## Thickness Lines upside the duct
            Line01_01bis =  geompy.MakeLineTwoPnt(Vertex_01, Vertex_01bis)
            Line02_02bis =  geompy.MakeLineTwoPnt(Vertex_02, Vertex_02bis)
            Line03_03bis =  geompy.MakeLineTwoPnt(Vertex_03, Vertex_03bis)
            Line04_04bis =  geompy.MakeLineTwoPnt(Vertex_04, Vertex_04bis)

                    ## Thickness Lines below the duct
            Line1_1bis = geompy.MakeLineTwoPnt(Vertex_1bis, Vertex_1)	
            Line2_2bis = geompy.MakeLineTwoPnt(Vertex_2bis, Vertex_2)
            Line3_3bis = geompy.MakeLineTwoPnt(Vertex_3bis, Vertex_3)
            Line4_4bis = geompy.MakeLineTwoPnt(Vertex_4bis, Vertex_4)

                    ## Lines from the top duct to the bottom duct
            Line1_01 = geompy.MakeLineTwoPnt(Vertex_1, Vertex_01)
            Line2_02 = geompy.MakeLineTwoPnt(Vertex_2, Vertex_02)
            Line3_03 = geompy.MakeLineTwoPnt(Vertex_3, Vertex_03)
            Line4_04 = geompy.MakeLineTwoPnt(Vertex_4, Vertex_04)
            Line01bis_1bis = geompy.MakeLineTwoPnt(Vertex_01bis,Vertex_1bis)
            Line02bis_2bis = geompy.MakeLineTwoPnt(Vertex_02bis,Vertex_2bis)
            Line03bis_3bis = geompy.MakeLineTwoPnt(Vertex_03bis,Vertex_3bis)
            Line04bis_4bis = geompy.MakeLineTwoPnt(Vertex_04bis,Vertex_4bis)

                ###Hood_Lines
                    ## Hood_edges "bis" is for the thickness
            Line1_5 = geompy.MakeLineTwoPnt(Vertex_1, Vertex_5)
            Line2_6 = geompy.MakeLineTwoPnt(Vertex_2, Vertex_6)
            Line3_7 = geompy.MakeLineTwoPnt(Vertex_3, Vertex_7)
            Line4_8 = geompy.MakeLineTwoPnt(Vertex_4, Vertex_8)
            Line5_6 = geompy.MakeLineTwoPnt(Vertex_5, Vertex_6)
            Line6_7 = geompy.MakeLineTwoPnt(Vertex_6, Vertex_7)
            Line7_8 = geompy.MakeLineTwoPnt(Vertex_7, Vertex_8)
            Line8_5 = geompy.MakeLineTwoPnt(Vertex_8, Vertex_5)

            Line1bis_5bis = geompy.MakeLineTwoPnt(Vertex_1bis, Vertex_5bis)
            Line2bis_6bis = geompy.MakeLineTwoPnt(Vertex_2bis, Vertex_6bis)
            Line3bis_7bis = geompy.MakeLineTwoPnt(Vertex_3bis, Vertex_7bis)
            Line4bis_8bis = geompy.MakeLineTwoPnt(Vertex_4bis, Vertex_8bis)
            Line5bis_6bis = geompy.MakeLineTwoPnt(Vertex_5bis, Vertex_6bis)
            Line6bis_7bis = geompy.MakeLineTwoPnt(Vertex_6bis, Vertex_7bis)
            Line7bis_8bis = geompy.MakeLineTwoPnt(Vertex_7bis, Vertex_8bis)
            Line8bis_5bis = geompy.MakeLineTwoPnt(Vertex_8bis, Vertex_5bis)

                    ## Hood_Thickness_lines
            Line5_5bis=geompy.MakeLineTwoPnt(Vertex_5, Vertex_5bis)
            Line6_6bis=geompy.MakeLineTwoPnt(Vertex_6, Vertex_6bis)
            Line7_7bis=geompy.MakeLineTwoPnt(Vertex_7, Vertex_7bis)
            Line8_8bis=geompy.MakeLineTwoPnt(Vertex_8, Vertex_8bis)

                    ## Lines for partitioning
            Line_partition1_2 = geompy.MakeLineTwoPnt(Vertex_partition1,Vertex_partition2)
            Line_partition3_4 = geompy.MakeLineTwoPnt(Vertex_partition3,Vertex_partition4)
            Line_partition5_6 = geompy.MakeLineTwoPnt(Vertex_partition5,Vertex_partition6)
            Line_partition7_8 = geompy.MakeLineTwoPnt(Vertex_partition7,Vertex_partition8)
            Line_partition9_10 = geompy.MakeLineTwoPnt(Vertex_partition9,Vertex_partition10)
            Line_partition11_12 = geompy.MakeLineTwoPnt(Vertex_partition11,Vertex_partition12)
            Line_partition13_14 = geompy.MakeLineTwoPnt(Vertex_partition13,Vertex_partition14)
            Line_partition15_16 = geompy.MakeLineTwoPnt(Vertex_partition15,Vertex_partition16)

            Line_partition1_9 = geompy.MakeLineTwoPnt(Vertex_partition1,Vertex_partition9)
            Line_partition2_10 = geompy.MakeLineTwoPnt(Vertex_partition2,Vertex_partition10)
            Line_partition3_11 = geompy.MakeLineTwoPnt(Vertex_partition3,Vertex_partition11)
            Line_partition4_12 = geompy.MakeLineTwoPnt(Vertex_partition4,Vertex_partition12)
            Line_partition5_13 = geompy.MakeLineTwoPnt(Vertex_partition5,Vertex_partition13)
            Line_partition6_14 = geompy.MakeLineTwoPnt(Vertex_partition6,Vertex_partition14)
            Line_partition7_15 = geompy.MakeLineTwoPnt(Vertex_partition7,Vertex_partition15)
            Line_partition8_16 = geompy.MakeLineTwoPnt(Vertex_partition8,Vertex_partition16)
            
                    ##group of lines for  1D hypothesis
                    
            group_line_1D_hypothesis =geompy.MakeFuseList([Line1_1bis,Line2_2bis,Line3_3bis,Line4_4bis,Line01_01bis,Line02_02bis,Line03_03bis,Line04_04bis,Line5_5bis,Line6_6bis,Line7_7bis,Line8_8bis])
            geompy.TranslateDXDYDZ(group_line_1D_hypothesis,self.Outlet_DL,self.Outlet_DW,self.Outlet_DH)
            geompy.addToStudy(group_line_1D_hypothesis,self.__Name + '_group_line_1D_hypothesis')

            ### Faces creation
            ##Duct faces
                #Internal duct faces
            Internal_duct_face1 = geompy.MakeFaceWires([Line01_02,Line2_02,Line1_2,Line1_01],1)
            Internal_duct_face2 = geompy.MakeFaceWires([Line02_03,Line3_03,Line2_3,Line2_02],1)
            Internal_duct_face3 = geompy.MakeFaceWires([Line03_04,Line4_04,Line3_4,Line3_03],1)
            Internal_duct_face4 = geompy.MakeFaceWires([Line04_01,Line1_01,Line4_1,Line4_04],1)
            Internal_duct_faces = geompy.MakeFuseList([Internal_duct_face1,Internal_duct_face2,Internal_duct_face3,Internal_duct_face4], True, True)
            geompy.addToStudy(Internal_duct_faces, self.__Name + '_Internal_duct_faces')
            

                #External duct faces
            External_duct_face1 = geompy.MakeFaceWires([Line01bis_02bis,Line02bis_2bis,Line1bis_2bis,Line01bis_1bis],1)
            External_duct_face2 = geompy.MakeFaceWires([Line02bis_03bis,Line03bis_3bis,Line2bis_3bis,Line02bis_2bis],1)
            External_duct_face3 = geompy.MakeFaceWires([Line03bis_04bis,Line04bis_4bis,Line3bis_4bis,Line03bis_3bis],1)
            External_duct_face4 = geompy.MakeFaceWires([Line04bis_01bis,Line01bis_1bis,Line4bis_1bis,Line04bis_4bis],1)
            External_duct_faces = geompy.MakeFuseList([External_duct_face1, External_duct_face2,External_duct_face3,External_duct_face4], True, False)
            geompy.addToStudy(External_duct_faces, self.__Name + '_External_duct_faces')

                #Thickness duct face from top duct to bot duct
            Thickness_duct_face1 = geompy.MakeFaceWires([Line1_1bis,Line1_01,Line01_01bis,Line01bis_1bis],1)
            Thickness_duct_face2 = geompy.MakeFaceWires([Line2_2bis,Line2_02,Line02_02bis,Line02bis_2bis],1)
            Thickness_duct_face3 = geompy.MakeFaceWires([Line3_3bis,Line3_03,Line03_03bis,Line03bis_3bis],1)
            Thickness_duct_face4 = geompy.MakeFaceWires([Line4_4bis,Line4_04,Line04_04bis,Line04bis_4bis],1)
            Thickness_duct_faces = geompy.MakeFuseList([Thickness_duct_face1,Thickness_duct_face2,Thickness_duct_face3,Thickness_duct_face4], True, False)
            geompy.addToStudy(	Thickness_duct_faces, self.__Name + '_Thickness_duct_faces')
            
                #Thickness top Duct_face for partitionning
            Thickness_top_duct_partition_face1 = geompy.MakeFaceWires([Line01_01bis,Line02_02bis,Line01_02, Line01bis_02bis], 1)
            Thickness_top_duct_partition_face2 = geompy.MakeFaceWires([Line02_02bis,Line03_03bis,Line02_03, Line02bis_03bis], 1)
            Thickness_top_duct_partition_face3 = geompy.MakeFaceWires([Line03_03bis,Line04_04bis,Line03_04, Line03bis_04bis], 1)
            Thickness_top_duct_partition_face4 = geompy.MakeFaceWires([Line04_04bis,Line01_01bis,Line04_01, Line04bis_01bis], 1)
            Thickness_top_duct_partition_faces = geompy.MakeFuseList([Thickness_top_duct_partition_face1,Thickness_top_duct_partition_face2,Thickness_top_duct_partition_face3,Thickness_top_duct_partition_face4], True, False)
            geompy.addToStudy(Thickness_top_duct_partition_faces, self.__Name + '_Thickness_top_duct_partition_faces')
            
                #Thickness bot Duct_face for partitionning						
            Thickness_bot_duct_partition_face1 = geompy.MakeFaceWires([Line1_2, Line1bis_2bis,Line2_2bis , Line1_1bis], 1)
            Thickness_bot_duct_partition_face2 = geompy.MakeFaceWires([Line2_3, Line2bis_3bis,Line2_2bis, Line3_3bis], 1)
            Thickness_bot_duct_partition_face3 = geompy.MakeFaceWires([Line3_4, Line3bis_4bis,Line4_4bis , Line3_3bis], 1)
            Thickness_bot_duct_partition_face4 = geompy.MakeFaceWires([Line4_1, Line4bis_1bis,Line4_4bis , Line1_1bis], 1)
            Thickness_bot_duct_partition_faces=geompy.MakeFuseList([Thickness_bot_duct_partition_face1,Thickness_bot_duct_partition_face2,Thickness_bot_duct_partition_face3,Thickness_bot_duct_partition_face4], True, False)
            geompy.addToStudy(Thickness_bot_duct_partition_faces, self.__Name + '_Thickness_bot_duct_partition_faces')	

                #hood_faces
                    #Internal_hood_faces
            Internal_hood_face1 = geompy.MakeFaceWires([Line1_2, Line1_5, Line2_6, Line5_6], 1)
            Internal_hood_face2 = geompy.MakeFaceWires([Line2_3, Line2_6, Line6_7, Line3_7], 1)
            Internal_hood_face3 = geompy.MakeFaceWires([Line3_4, Line3_7, Line7_8, Line4_8], 1)
            Internal_hood_face4 = geompy.MakeFaceWires([Line4_1, Line1_5, Line8_5, Line4_8], 1)
            Internal_hood_faces = geompy.MakeFuseList([Internal_hood_face1,Internal_hood_face2,Internal_hood_face3,Internal_hood_face4], True, False)
            geompy.addToStudy(Internal_hood_faces, self.__Name + '_Internal_hood_faces')
                
                    #External_hood_faces
            External_hood_face1 = geompy.MakeFaceWires([Line1bis_2bis, Line1bis_5bis, Line2bis_6bis, Line5bis_6bis], 1)
            External_hood_face2 = geompy.MakeFaceWires([Line2bis_3bis, Line2bis_6bis, Line6bis_7bis, Line3bis_7bis], 1)
            External_hood_face3 = geompy.MakeFaceWires([Line3bis_4bis, Line3bis_7bis, Line7bis_8bis, Line4bis_8bis], 1)
            External_hood_face4 = geompy.MakeFaceWires([Line4bis_1bis, Line1bis_5bis, Line8bis_5bis, Line4bis_8bis], 1)
            External_hood_faces = geompy.MakeFuseList([External_hood_face1,External_hood_face2,External_hood_face3,External_hood_face4], True, False)
            geompy.addToStudy(External_hood_faces, self.__Name + '_External_hood_faces')

                    #Thickness_external_hood_faces
            Thickness_external_hood_face1 = geompy.MakeFaceWires([Line5_6, Line5bis_6bis,Line5_5bis , Line6_6bis], 1)
            Thickness_external_hood_face2 = geompy.MakeFaceWires([Line6_7, Line6bis_7bis,Line6_6bis , Line7_7bis], 1)
            Thickness_external_hood_face3 = geompy.MakeFaceWires([Line7_8, Line7bis_8bis,Line8_8bis , Line7_7bis], 1)
            Thickness_external_hood_face4 = geompy.MakeFaceWires([Line8_5, Line8bis_5bis,Line5_5bis , Line8_8bis], 1)
            Thickness_external_hood_faces = geompy.MakeFuseList([Thickness_external_hood_face1,Thickness_external_hood_face2,Thickness_external_hood_face3,Thickness_external_hood_face4], True, False)
            geompy.addToStudy(Thickness_external_hood_faces, 'Thickness_external_hood_faces')


                    #Thickness_edge_hood_faces
            Thickness_edge_hood_face1 = geompy.MakeFaceWires([Line1_5,Line1bis_5bis,Line1_1bis,Line5_5bis],1)
            Thickness_edge_hood_face2 = geompy.MakeFaceWires([Line2_6,Line2bis_6bis,Line2_2bis,Line6_6bis],1)
            Thickness_edge_hood_face3 = geompy.MakeFaceWires([Line3_7,Line3bis_7bis,Line3_3bis,Line7_7bis],1)
            Thickness_edge_hood_face4 = geompy.MakeFaceWires([Line4_8,Line4bis_8bis,Line4_4bis,Line8_8bis],1)
            Thickness_edge_hood_faces = geompy.MakeFuseList([Thickness_edge_hood_face1,Thickness_edge_hood_face2,Thickness_edge_hood_face3,Thickness_edge_hood_face4], True, False)
            geompy.addToStudy(Thickness_edge_hood_faces, self.__Name + '_Thickness_edge_hood_faces')

            #Partition_face for air domain
            face_partition1 = geompy.MakeFaceWires([Line_partition1_2, Line_partition9_10, Line_partition1_9, Line_partition2_10],1)
            face_partition2 = geompy.MakeFaceWires([Line_partition3_4, Line_partition11_12, Line_partition3_11, Line_partition4_12],1)
            face_partition3 = geompy.MakeFaceWires([Line_partition5_6,Line_partition13_14, Line_partition5_13, Line_partition6_14],1)
            face_partition4 = geompy.MakeFaceWires([Line_partition7_8,Line_partition15_16, Line_partition7_15, Line_partition8_16],1)
            Partition_faces = geompy.MakeFuseList([face_partition1,face_partition2,face_partition3,face_partition4], True, False)
            geompy.addToStudy(Partition_faces, self.__Name + '_Partition_faces')

            ###Solid Exhaust hood
                ## Exhaust hood group face, (duct + hood)
            Exhaust_hood1 = geompy.MakeFuseList([Internal_hood_faces,External_hood_faces,Internal_duct_faces,External_duct_faces,Thickness_top_duct_partition_faces,Thickness_bot_duct_partition_faces,Thickness_external_hood_faces], True, False)
            geompy.addToStudy(Exhaust_hood1,self.__Name + '_Exhaust_hood1')

                ##Exhaust hood solid
            Exhaust_hood = geompy.MakeSolid([Exhaust_hood1])
            geompy.addToStudy(Exhaust_hood, self.__Name + '_Exhaust_hood')

            ##Exhaust hood solid partition (solid part)

            Exhaust_hood_partition = geompy.MakePartition([Exhaust_hood],[Thickness_edge_hood_faces,Thickness_duct_faces])
            geompy.TranslateDXDYDZ(Exhaust_hood_partition,self.Outlet_DL,self.Outlet_DW,self.Outlet_DH)
            geompy.addToStudy(Exhaust_hood_partition,self.__Name + '_Exhaust_hood_partition')
            
            ##Group Thickness for 1D hypothesis meshing in the Thickness
            Temp = geompy.GetInPlace(Exhaust_hood_partition,group_line_1D_hypothesis,True)
            Partition_group_line_1D_hypothesis = geompy.SubShapeAll(Temp,geompy.ShapeType["EDGE"])
            Group_group_line_1D_hypothesis = geompy.CreateGroup(Exhaust_hood_partition, geompy.ShapeType["EDGE"])
            geompy.UnionList(Group_group_line_1D_hypothesis,Partition_group_line_1D_hypothesis)
            geompy.addToStudyInFather(Exhaust_hood_partition,Group_group_line_1D_hypothesis, 'Group_line_1D_hood')
            Group_thickness_solid = Group_group_line_1D_hypothesis
            
            Group_Exhaust_hood_partition_solid = geompy.CreateGroup(Exhaust_hood_partition, geompy.ShapeType["SOLID"])
            geompy.UnionIDs(Group_Exhaust_hood_partition_solid, [2, 36, 60, 84, 98, 122, 139, 156])
            geompy.addToStudyInFather(Exhaust_hood_partition,Group_Exhaust_hood_partition_solid,self.__Name + '_Group_Exhaust_hood_partition_solid')

            ### Hood_Air_domain
                ##Air inside the duct
            Boxe_duct1 = geompy.MakeBoxDXDYDZ(self.Outlet_L,self.Outlet_W,self.H1)
            geompy.TranslateDXDYDZ(Boxe_duct1,0,0,-self.H1)
            geompy.addToStudy(Boxe_duct1,self.__Name + '_Boxe_duct1')

                ##Air inside the Hood
            Boxe_hood=geompy.MakeBoxDXDYDZ(self.Hood_L,self.Hood_W,self.H2)
            geompy.TranslateDXDYDZ(Boxe_hood,-X1,-X2,-self.H2)
            geompy.addToStudy(Boxe_hood,self.__Name + '_Boxe_hood')

            hood_air_domain=geompy.MakeCutList(Boxe_hood, [Exhaust_hood], False)
            geompy.addToStudy(hood_air_domain,self.__Name + '_hood_air_domain')

                ##Exhaust_hood_air_partition (duct+ hood)	
            hood_air_domain_partition = geompy.MakePartition([hood_air_domain], [Partition_faces])
            geompy.addToStudy(hood_air_domain_partition,self.__Name + '_hood_air_domain_partition')
            geompy.TranslateDXDYDZ(hood_air_domain_partition,self.Outlet_DL,self.Outlet_DW,self.Outlet_DH)

            Ceiling_cut_hood= geompy.CreateGroup(hood_air_domain_partition,geompy.ShapeType["FACE"])
            geompy.UnionIDs(Ceiling_cut_hood,[21, 55, 79, 90])
            geompy.addToStudyInFather(hood_air_domain_partition, Ceiling_cut_hood,self.__Name + '_Ceiling_cut_hood')


            Boxe_hood2=geompy.MakeBoxDXDYDZ(self.Hood_L,self.Hood_W,self.H2)
            geompy.TranslateDXDYDZ(Boxe_hood2,-X1+self.Outlet_DL,-X2+self.Outlet_DW,-self.H2+self.Outlet_DH)
            geompy.addToStudy(Boxe_hood2,self.__Name + '_Boxe_hood2')
            Box_hood.append(Boxe_hood2)
            
            
            Box1 = self.other_boxes.box(name=self.__Name + '_' + 'Box')
            Box1.set_dimension(L=self.Hood_L,W=self.Hood_W,H=self.H2,DL=-X1+self.Outlet_DL,DW=-X2+self.Outlet_DW,DH=-self.H2+self.Outlet_DH,Cut=True)

            C_Face = geompy.ExtractShapes(Boxe_hood2, geompy.ShapeType["FACE"], True)
            k=0

            for face in C_Face :
                plan = geompy.MakePlaneFace(face, 100)
                geompy.addToStudyInFather(Boxe_hood2,plan,self.__Name + '_Boxe_plan'+'_'+str(k))
                Box_hood_partition.append(plan)
                k = k+1
            
        if self.Exhaust_hood_test == 2 :
            
            ##point below the duct and in the center of the hood. "bis" is for the point created with the thickness 
            Vertex_1 = geompy.MakeVertex(0, 0, -self.H1)
            Vertex_2 = geompy.MakeVertex(self.Outlet_L, 0, -self.H1+Diff_high)
            Vertex_3 = geompy.MakeVertex(self.Outlet_L, self.Outlet_W, -self.H1+Diff_high)
            Vertex_4 = geompy.MakeVertex(0, self.Outlet_W, -self.H1)
            
            Vertex_1bis = geompy.MakeVertex(-self.Thickness, -self.Thickness, -self.H1)
            Vertex_2bis = geompy.MakeVertex(self.Outlet_L+self.Thickness, -self.Thickness, -self.H1+Diff_high)
            Vertex_3bis = geompy.MakeVertex(self.Outlet_L+self.Thickness, self.Outlet_W+self.Thickness, -self.H1+Diff_high)
            Vertex_4bis = geompy.MakeVertex(-self.Thickness, self.Outlet_W+self.Thickness, -self.H1)

                ##Point upside the duct. "bis" is for the point created with the thickness:
            Vertex_01 = geompy.MakeVertex(0,0,0)
            Vertex_02 = geompy.MakeVertex(self.Outlet_L, 0,0)
            Vertex_03 = geompy.MakeVertex(self.Outlet_L, self.Outlet_W,0)
            Vertex_04 = geompy.MakeVertex(0,self.Outlet_W, 0)
            
            Vertex_01bis = geompy.MakeVertex(-self.Thickness,-self.Thickness,0)
            Vertex_02bis = geompy.MakeVertex(self.Outlet_L+self.Thickness, -self.Thickness,0)
            Vertex_03bis = geompy.MakeVertex(self.Outlet_L+self.Thickness, self.Outlet_W+self.Thickness,0)
            Vertex_04bis = geompy.MakeVertex(-self.Thickness,self.Outlet_W+self.Thickness, 0)
            
            ###Duct lines
                    ##Lines below the duct
            Line1_2 = geompy.MakeLineTwoPnt(Vertex_1, Vertex_2)
            Line2_3 = geompy.MakeLineTwoPnt(Vertex_2, Vertex_3)
            Line3_4 = geompy.MakeLineTwoPnt(Vertex_3, Vertex_4)
            Line4_1 = geompy.MakeLineTwoPnt(Vertex_4, Vertex_1)

                    ## Lines upside the duct
            Line01_02 =  geompy.MakeLineTwoPnt(Vertex_01, Vertex_02)
            Line02_03 =  geompy.MakeLineTwoPnt(Vertex_02, Vertex_03)
            Line03_04 =  geompy.MakeLineTwoPnt(Vertex_03, Vertex_04)
            Line04_01 =  geompy.MakeLineTwoPnt(Vertex_04, Vertex_01)

                    ## Lines Below the duct with thickness		
            Line1bis_2bis = geompy.MakeLineTwoPnt(Vertex_1bis, Vertex_2bis)
            Line2bis_3bis = geompy.MakeLineTwoPnt(Vertex_2bis, Vertex_3bis)
            Line3bis_4bis = geompy.MakeLineTwoPnt(Vertex_3bis, Vertex_4bis)
            Line4bis_1bis = geompy.MakeLineTwoPnt(Vertex_4bis, Vertex_1bis)

                    ## Lines upside the duct with thickness around
            Line01bis_02bis =  geompy.MakeLineTwoPnt(Vertex_01bis, Vertex_02bis)
            Line02bis_03bis =  geompy.MakeLineTwoPnt(Vertex_02bis, Vertex_03bis)
            Line03bis_04bis =  geompy.MakeLineTwoPnt(Vertex_03bis, Vertex_04bis)
            Line04bis_01bis =  geompy.MakeLineTwoPnt(Vertex_04bis, Vertex_01bis)

                    ## Thickness Lines upside the duct
            Line01_01bis =  geompy.MakeLineTwoPnt(Vertex_01, Vertex_01bis)
            Line02_02bis =  geompy.MakeLineTwoPnt(Vertex_02, Vertex_02bis)
            Line03_03bis =  geompy.MakeLineTwoPnt(Vertex_03, Vertex_03bis)
            Line04_04bis =  geompy.MakeLineTwoPnt(Vertex_04, Vertex_04bis)

                    ## Thickness Lines below the duct
            Line1_1bis = geompy.MakeLineTwoPnt(Vertex_1bis, Vertex_1)	
            Line2_2bis = geompy.MakeLineTwoPnt(Vertex_2bis, Vertex_2)
            Line3_3bis = geompy.MakeLineTwoPnt(Vertex_3bis, Vertex_3)
            Line4_4bis = geompy.MakeLineTwoPnt(Vertex_4bis, Vertex_4)

                    ## Lines from the top duct to the bottom duct
            Line1_01 = geompy.MakeLineTwoPnt(Vertex_1, Vertex_01)
            Line2_02 = geompy.MakeLineTwoPnt(Vertex_2, Vertex_02)
            Line3_03 = geompy.MakeLineTwoPnt(Vertex_3, Vertex_03)
            Line4_04 = geompy.MakeLineTwoPnt(Vertex_4, Vertex_04)
            Line01bis_1bis = geompy.MakeLineTwoPnt(Vertex_01bis,Vertex_1bis)
            Line02bis_2bis = geompy.MakeLineTwoPnt(Vertex_02bis,Vertex_2bis)
            Line03bis_3bis = geompy.MakeLineTwoPnt(Vertex_03bis,Vertex_3bis)
            Line04bis_4bis = geompy.MakeLineTwoPnt(Vertex_04bis,Vertex_4bis)
            
                            ##group of lines for  1D hypothesis
                    
            group_line_1D_hypothesis =geompy.MakeFuseList([Line1_1bis,Line2_2bis,Line3_3bis,Line4_4bis,Line01_01bis,Line02_02bis,Line03_03bis,Line04_04bis])
            geompy.TranslateDXDYDZ(group_line_1D_hypothesis,self.Outlet_DL,self.Outlet_DW,self.Outlet_DH)
            geompy.addToStudy(group_line_1D_hypothesis,self.__Name + '_group_line_1D_hypothesis')
            
            ### Faces creation
            ##Duct faces
                #Internal duct faces
            Internal_duct_face1 = geompy.MakeFaceWires([Line01_02,Line2_02,Line1_2,Line1_01],1)
            Internal_duct_face2 = geompy.MakeFaceWires([Line02_03,Line3_03,Line2_3,Line2_02],1)
            Internal_duct_face3 = geompy.MakeFaceWires([Line03_04,Line4_04,Line3_4,Line3_03],1)
            Internal_duct_face4 = geompy.MakeFaceWires([Line04_01,Line1_01,Line4_1,Line4_04],1)
            Internal_duct_faces = geompy.MakeFuseList([Internal_duct_face1,Internal_duct_face2,Internal_duct_face3,Internal_duct_face4], True, True)
            geompy.addToStudy(Internal_duct_faces, self.__Name + '_Internal_duct_faces')
            

                #External duct faces
            External_duct_face1 = geompy.MakeFaceWires([Line01bis_02bis,Line02bis_2bis,Line1bis_2bis,Line01bis_1bis],1)
            External_duct_face2 = geompy.MakeFaceWires([Line02bis_03bis,Line03bis_3bis,Line2bis_3bis,Line02bis_2bis],1)
            External_duct_face3 = geompy.MakeFaceWires([Line03bis_04bis,Line04bis_4bis,Line3bis_4bis,Line03bis_3bis],1)
            External_duct_face4 = geompy.MakeFaceWires([Line04bis_01bis,Line01bis_1bis,Line4bis_1bis,Line04bis_4bis],1)
            External_duct_faces = geompy.MakeFuseList([External_duct_face1, External_duct_face2,External_duct_face3,External_duct_face4], True, False)
            geompy.addToStudy(External_duct_faces, self.__Name + '_External_duct_faces')

                #Thickness duct face from top duct to bot duct
            Thickness_duct_face1 = geompy.MakeFaceWires([Line1_1bis,Line1_01,Line01_01bis,Line01bis_1bis],1)
            Thickness_duct_face2 = geompy.MakeFaceWires([Line2_2bis,Line2_02,Line02_02bis,Line02bis_2bis],1)
            Thickness_duct_face3 = geompy.MakeFaceWires([Line3_3bis,Line3_03,Line03_03bis,Line03bis_3bis],1)
            Thickness_duct_face4 = geompy.MakeFaceWires([Line4_4bis,Line4_04,Line04_04bis,Line04bis_4bis],1)
            Thickness_duct_faces = geompy.MakeFuseList([Thickness_duct_face1,Thickness_duct_face2,Thickness_duct_face3,Thickness_duct_face4], True, False)
            geompy.addToStudy(	Thickness_duct_faces, self.__Name + '_Thickness_duct_faces')
            
                #Thickness top Duct_face for partitionning
            Thickness_top_duct_partition_face1 = geompy.MakeFaceWires([Line01_01bis,Line02_02bis,Line01_02, Line01bis_02bis], 1)
            Thickness_top_duct_partition_face2 = geompy.MakeFaceWires([Line02_02bis,Line03_03bis,Line02_03, Line02bis_03bis], 1)
            Thickness_top_duct_partition_face3 = geompy.MakeFaceWires([Line03_03bis,Line04_04bis,Line03_04, Line03bis_04bis], 1)
            Thickness_top_duct_partition_face4 = geompy.MakeFaceWires([Line04_04bis,Line01_01bis,Line04_01, Line04bis_01bis], 1)
            Thickness_top_duct_partition_faces = geompy.MakeFuseList([Thickness_top_duct_partition_face1,Thickness_top_duct_partition_face2,Thickness_top_duct_partition_face3,Thickness_top_duct_partition_face4], True, False)
            geompy.addToStudy(Thickness_top_duct_partition_faces, self.__Name + '_Thickness_top_duct_partition_faces')
            
                #Thickness bot Duct_face for partitionning						
            Thickness_bot_duct_partition_face1 = geompy.MakeFaceWires([Line1_2, Line1bis_2bis,Line2_2bis , Line1_1bis], 1)
            Thickness_bot_duct_partition_face2 = geompy.MakeFaceWires([Line2_3, Line2bis_3bis,Line2_2bis, Line3_3bis], 1)
            Thickness_bot_duct_partition_face3 = geompy.MakeFaceWires([Line3_4, Line3bis_4bis,Line4_4bis , Line3_3bis], 1)
            Thickness_bot_duct_partition_face4 = geompy.MakeFaceWires([Line4_1, Line4bis_1bis,Line4_4bis , Line1_1bis], 1)
            Thickness_bot_duct_partition_faces=geompy.MakeFuseList([Thickness_bot_duct_partition_face1,Thickness_bot_duct_partition_face2,Thickness_bot_duct_partition_face3,Thickness_bot_duct_partition_face4], True, False)
            geompy.addToStudy(Thickness_bot_duct_partition_faces, self.__Name + '_Thickness_bot_duct_partition_faces')
            
            ###Solid Exhaust hood
                ## Exhaust hood group face, (duct + hood)
            Exhaust_hood1 = geompy.MakeFuseList([Internal_duct_faces,External_duct_faces,Thickness_top_duct_partition_faces,Thickness_bot_duct_partition_faces], True, False)
            geompy.addToStudy(Exhaust_hood1,self.__Name + '_Exhaust_hood1')

                ##Exhaust hood solid
            Exhaust_hood = geompy.MakeSolid([Exhaust_hood1])
            geompy.addToStudy(Exhaust_hood, self.__Name + '_Exhaust_hood')

            ##Exhaust hood solid partition (solid part)

            Exhaust_hood_partition = geompy.MakePartition([Exhaust_hood],[Thickness_duct_faces])
            geompy.TranslateDXDYDZ(Exhaust_hood_partition,self.Outlet_DL,self.Outlet_DW,self.Outlet_DH)
            geompy.addToStudy(Exhaust_hood_partition,self.__Name + '_Exhaust_hood_partition')
            
            Ceiling_cut_hood= geompy.CreateGroup(Exhaust_hood_partition,geompy.ShapeType["FACE"])
            geompy.UnionIDs(Ceiling_cut_hood,[14,45,69,90])
            geompy.addToStudyInFather(Exhaust_hood_partition, Ceiling_cut_hood,self.__Name + '_Ceiling_cut_hood')
            
            ##Group Thickness for 1D hypothesis meshing in the Thickness with solid
            Temp = geompy.GetInPlace(Exhaust_hood_partition,group_line_1D_hypothesis,True)
            Partition_group_line_1D_hypothesis = geompy.SubShapeAll(Temp,geompy.ShapeType["EDGE"])
            Group_group_line_1D_hypothesis = geompy.CreateGroup(Exhaust_hood_partition, geompy.ShapeType["EDGE"])
            geompy.UnionList(Group_group_line_1D_hypothesis,Partition_group_line_1D_hypothesis)
            geompy.addToStudyInFather(Exhaust_hood_partition,Group_group_line_1D_hypothesis, self.__Name + '_Group_line_1D_hood')
            Group_thickness_solid = Group_group_line_1D_hypothesis
            
            ### Hood_Air_domain
                ##Air inside the duct
            if Diff_high == 0 :
                Boxe_duct1 = geompy.MakeBoxDXDYDZ(self.Outlet_L+2*self.Thickness,self.Outlet_W+2*self.Thickness,self.H1)
                geompy.TranslateDXDYDZ(Boxe_duct1,-self.Thickness,-self.Thickness,-self.H1)
            else :
                Boxe_duct1 = geompy.MakeBoxDXDYDZ(self.Outlet_L+2*self.Thickness,self.Outlet_W+2*self.Thickness,self.H1+self.Thickness)
                geompy.TranslateDXDYDZ(Boxe_duct1,-self.Thickness,-self.Thickness,-self.H1-self.Thickness)
            geompy.addToStudy(Boxe_duct1,self.__Name + '_Boxe_duct1')

                ##Air inside the Hood

            hood_air_domain= geompy.MakeCutList(Boxe_duct1,[Exhaust_hood])
            geompy.addToStudy(hood_air_domain,self.__Name + '_hood_air_domain')

                ##Exhaust_hood_air_partition (duct+ hood)	
                
            hood_face = geompy.ExtractShapes(Exhaust_hood, geompy.ShapeType["FACE"], True)
            k=0
            Plan_hood_solid = []
            for face in hood_face :
                plane = geompy.MakePlaneFace(face, 100)
                Plan_hood_solid.append(plane)
                k = k+1
                
            hood_air_domain_partition = hood_air_domain #geompy.MakePartitionNonSelfIntersectedShape([hood_air_domain],Plan_hood_solid)
            geompy.TranslateDXDYDZ(hood_air_domain_partition,self.Outlet_DL,self.Outlet_DW,self.Outlet_DH)
            geompy.addToStudy(hood_air_domain_partition,self.__Name + '_hood_air_domain_partition')
            
            ##Group Thickness for 1D hypothesis meshing in the Thickness with air
            Temp = geompy.GetInPlace(hood_air_domain_partition,group_line_1D_hypothesis,True)
            Partition_group_line_1D_hypothesis = geompy.SubShapeAll(Temp,geompy.ShapeType["EDGE"])
            Group_group_line_1D_hypothesis = geompy.CreateGroup(hood_air_domain_partition, geompy.ShapeType["EDGE"])
            geompy.UnionList(Group_group_line_1D_hypothesis,Partition_group_line_1D_hypothesis)
            geompy.addToStudyInFather(hood_air_domain_partition,Group_group_line_1D_hypothesis, self.__Name + '_Group_line_1D_hood')
            Group_thickness_air = Group_group_line_1D_hypothesis
            
            if Diff_high == 0 :
                Boxe_hood2=geompy.MakeBoxDXDYDZ(self.Outlet_L+2*self.Thickness,self.Outlet_W+2*self.Thickness,self.H1)
                geompy.TranslateDXDYDZ(Boxe_hood2,self.Outlet_DL-self.Thickness,self.Outlet_DW-self.Thickness,-self.H1+self.Outlet_DH)
                geompy.addToStudy(Boxe_hood2,self.__Name + '_Boxe_hood2')
                Box_hood.append(Boxe_hood2)
                Box1 = self.other_boxes.box(name=self.__Name + '_' + 'Box')
                Box1.set_dimension(L=self.Outlet_L+2*self.Thickness,W=self.Outlet_W+2*self.Thickness,H=self.H1,DL=self.Outlet_DL-self.Thickness,DW=self.Outlet_DW-self.Thickness,DH=-self.H1+self.Outlet_DH,Cut=True)
                
            else :
                Boxe_hood2=geompy.MakeBoxDXDYDZ(self.Outlet_L+2*self.Thickness,self.Outlet_W+2*self.Thickness,self.H1+self.Thickness)
                geompy.TranslateDXDYDZ(Boxe_hood2,self.Outlet_DL-self.Thickness,self.Outlet_DW-self.Thickness,-self.H1-self.Thickness+self.Outlet_DH)
                geompy.addToStudy(Boxe_hood2,self.__Name + '_Boxe_hood2')
                Box_hood.append(Boxe_hood2)
                
                Box1 = self.other_boxes.box(name=self.__Name + '_' + 'Box')
                Box1.set_dimension(L=self.Outlet_L+2*self.Thickness,W=self.Outlet_W+2*self.Thickness,H=self.H1+self.Thickness,DL=self.Outlet_DL-self.Thickness,DW=self.Outlet_DW-self.Thickness,DH=-self.H1-self.Thickness+self.Outlet_DH,Cut=True)
                

            C_Face = geompy.ExtractShapes(Boxe_hood2, geompy.ShapeType["FACE"], True)
            k=0

            for face in C_Face :
                plane = geompy.MakePlaneFace(face, 100)
                Box_hood_partition.append(plane)
                k = k+1
            
        ###
        ### SMESH component
        ###

        import  SMESH, SALOMEDS
        from salome.smesh import smeshBuilder
        smesh = smeshBuilder.New()

        if self.Exhaust_hood_test == 1 :
        
            Exhaust_hood_air = smesh.Mesh(hood_air_domain_partition)
            Regular_1D_0 = Exhaust_hood_air.Segment()
            Number_of_Segments_0 = Regular_1D_0.NumberOfSegments(10)
            Quadrangle_2D_0 = Exhaust_hood_air.Quadrangle(algo=smeshBuilder.QUADRANGLE)
            Hexa_3D_0 = Exhaust_hood_air.Hexahedron(algo=smeshBuilder.Hexa)
            isDone = Exhaust_hood_air.Compute()
            smesh.SetName(Exhaust_hood_air.GetMesh(), self.__Name + '_air')
            
            aCriteria = []
            aCriterion = smesh.GetCriterion(SMESH.FACE,SMESH.FT_BelongToGeom,SMESH.FT_Undefined,Ceiling_cut_hood)
            aCriteria.append(aCriterion)
            aFilter = smesh.GetFilterFromCriteria(aCriteria)
            aFilter.SetMesh(Exhaust_hood_air.GetMesh())
            Group_1 = Exhaust_hood_air.GroupOnFilter(SMESH.FACE, self.__Name + '_Room_ceiling', aFilter)
            Group_2 = Exhaust_hood_air.GroupOnFilter(SMESH.FACE,  'Hood_Room_ceiling', aFilter)
            
        elif self.Exhaust_hood_test == 2 :
            
            Exhaust_hood_air = smesh.Mesh(hood_air_domain_partition)
            Regular_1D_0 = Exhaust_hood_air.Segment()
            Number_of_Segments_0 = Regular_1D_0.NumberOfSegments(10)
            Regular_1D_1 = Exhaust_hood_air.Segment(geom=Group_thickness_air)
            Number_of_Segments_1 = Regular_1D_1.NumberOfSegments(1)
            Quadrangle_2D_0 = Exhaust_hood_air.Quadrangle(algo=smeshBuilder.QUADRANGLE)
            Hexa_3D_0 = Exhaust_hood_air.Hexahedron(algo=smeshBuilder.Hexa)
            isDone = Exhaust_hood_air.Compute()
            smesh.SetName(Exhaust_hood_air.GetMesh(), self.__Name + '_Exhaust_hood_air')
            
        Exhaust_hood_solid = smesh.Mesh(Exhaust_hood_partition)
        Regular_1D_0 = Exhaust_hood_solid.Segment()
        Number_of_Segments_0 = Regular_1D_0.NumberOfSegments(10)
        Regular_1D_1 = Exhaust_hood_solid.Segment(geom=Group_thickness_solid)
        Number_of_Segments_1 = Regular_1D_1.NumberOfSegments(1)
        Quadrangle_2D_0 = Exhaust_hood_solid.Quadrangle(algo=smeshBuilder.QUADRANGLE)
        Hexa_3D_0 =Exhaust_hood_solid.Hexahedron(algo=smeshBuilder.Hexa)
        isDone = Exhaust_hood_solid.Compute()
        Sub_mesh_1 = Regular_1D_1.GetSubMesh()

        smesh.SetName(Exhaust_hood_solid.GetMesh(), self.__Name + '_solid')
            
        if self.Exhaust_hood_test == 2 :
            aCriteria = []
            aCriterion = smesh.GetCriterion(SMESH.FACE,SMESH.FT_BelongToGeom,SMESH.FT_Undefined,Ceiling_cut_hood)
            aCriteria.append(aCriterion)
            aFilter = smesh.GetFilterFromCriteria(aCriteria)
            aFilter.SetMesh(Exhaust_hood_air.GetMesh())
            Group_1 = Exhaust_hood_solid.GroupOnFilter(SMESH.FACE,  'Room_ceiling', aFilter)
            Group_2 = Exhaust_hood_solid.GroupOnFilter(SMESH.FACE, self.__Name + '_Room_ceiling', aFilter)
        
        aCriteria = []
        aCriterion = smesh.GetCriterion(SMESH.VOLUME,SMESH.FT_BelongToGeom,SMESH.FT_Undefined,Exhaust_hood_partition,SMESH.FT_LogicalOR)
        aCriteria.append(aCriterion)
        aFilter = smesh.GetFilterFromCriteria(aCriteria)
        aFilter.SetMesh(Exhaust_hood_solid.GetMesh())
        Group_1 = Exhaust_hood_solid.GroupOnFilter( SMESH.VOLUME, self.__Name + '_solid_volume', aFilter)
        Group_1 = Exhaust_hood_solid.GroupOnFilter( SMESH.VOLUME, 'Hood_solid_volume', aFilter)
        
        aCriteria = []
        aCriterion = smesh.GetCriterion(SMESH.FACE,SMESH.FT_BelongToGeom,SMESH.FT_Undefined,Exhaust_hood_partition,SMESH.FT_LogicalOR)
        aCriteria.append(aCriterion)
        aFilter = smesh.GetFilterFromCriteria(aCriteria)
        aFilter.SetMesh(Exhaust_hood_solid.GetMesh())
        Group_1 = Exhaust_hood_solid.GroupOnFilter( SMESH.FACE, self.__Name + '_solid_face', aFilter)
        Group_1 = Exhaust_hood_solid.GroupOnFilter( SMESH.FACE, 'Hood_solid_face', aFilter)
        
                
        

