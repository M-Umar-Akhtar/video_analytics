PATHS = [
    # Refrigerator
    {"name": "Refrigerator", "pts": [(34,127), (778,127)], "region": "Refrigerator"},
    
    # Coffee
    {"name": "Coffee_1", "pts": [(148,132), (148,304)], "region": "Coffee"},
    {"name": "Coffee_2", "pts": [(143,305), (11,305)], "region": "Coffee"},

    # Aisle 1
    {"name": "Aisle1_left",  "pts": [(186,132), (186,472)], "region": "Aisle1"}, 
    {"name": "Aisle1_right", "pts": [(294,132), (294,472)], "region": "Aisle1"},  

    # Cash
    {"name": "Cash", "pts": [(184,578), (320,578)], "region": "Cash"},

    # ATM
    {"name": "ATM_2", "pts": [(85,383), (85,584)], "region": "ATM"},   

    # Aisle 2
    {"name": "Aisle2_left",  "pts": [(335,295), (335,573)], "region": "Aisle2"},  
    {"name": "Aisle2_right", "pts": [(445,295), (445,573)], "region": "Aisle2"}, 

    # Aisle 4
    {"name": "Aisle4_top",    "pts": [(338,161), (695,161)], "region": "Aisle4"},
    {"name": "Aisle4_bottom", "pts": [(338,290), (695,290)], "region": "Aisle4"},

    # Aisle 3
    {"name": "Aisle3_left",  "pts": [(593,295), (593,582)], "region": "Aisle3"},  
    {"name": "Aisle3_right", "pts": [(703,295), (703,582)], "region": "Aisle3"}, 

    # Generic paths
    {"name": "G0", "pts": [(330,477), (90,477)], "region": None},
    {"name": "G1", "pts": [(335,132), (335,295)], "region": None}, 
    {"name": "G2", "pts": [(703,132), (703,295)], "region": None},  
    {"name": "G3", "pts": [(520,645), (520,583)], "region": None}, 
    {"name": "G4", "pts": [(320,578), (713,578)], "region": None},
    {"name": "G5", "pts": [(148,472), (148,304)], "region": None}, 
    {"name": "G6", "pts": [(240,482), (240,573)], "region": None},  
]   

FLOOR_PLAN_REGIONS = [
    {"name": "Refrigerator", "coords": [[15, 14],  [795, 14],  [795, 105], [15, 105]]},
    {"name": "Aisle1",       "coords": [[212, 438], [212, 183], [267, 183], [267, 438]]},
    {"name": "Aisle2",       "coords": [[362, 314], [362, 569], [417, 569], [417, 314]]},
    {"name": "Aisle3",       "coords": [[614, 309], [614, 567], [668, 567], [668, 309]]},
    {"name": "Aisle4",       "coords": [[365, 259], [365, 179], [668, 179], [668, 259]]},
    {"name": "Coffee",       "coords": [[11, 166],  [132, 166], [132, 296], [11, 296]]},
    {"name": "ATM",          "coords": [[5, 365],   [5, 600],   [68, 600],  [68, 365]]},
    {"name": "Cash",         "coords": [[179, 597], [328, 597], [328, 667], [179, 667]]},
]
