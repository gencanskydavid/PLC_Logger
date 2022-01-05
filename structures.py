############################################
# Device data settings
############################################
# Please specify following settings based on settings of connected device

# Sample settings for Mitsubishi PLC
# DEVICE_DATA = {
#     "encoding": "bytes",
#     "byteorder": "little",
#     "signed": False,
# }

# Sample settings for Omron PLC
# DEVICE_DATA = {
#     "encoding": "bytes",
#     "byteorder": "big",
#     "signed": True,
# }

# Sample settings for ROBOT
DEVICE_DATA = {
    "encoding": "string",
    "delimiter": "\r"
}
############################################

PROCESS_TEXT_DIC = {
1:"Unit1_Glue",
2:"Unit2_Reflector",
3:"Unit3_Lever&Spring",
4:"Unit4_Slider",
5:"Unit5_Laser",
6:"Unit6_ShaftAssy",
7:"Unit7_Screw",
8:"Unit8_LightGuideA",
9:"Unit9_LightGudieBCD",
10:"Unit10_Grease",
11:"Unit11_Rotator",
51:"Master PLC",
}
#
EVENT_CODE_DIC = {
1:"A0",
2:"A1",
3:"A2",
4:"B0",
5:"B1",
9:"D00",
10:"D01",
11:"D02",
13:"D04",
14:"D05",
15:"D06",
16:"D16",
24:"D15",
34:"E0",
35:"E1",
36:"E2",
37:"E03",
}
# Here specify the list of event codes which should be printed in the console
EVENT_PRINT_LIST = ["E03"]
#
EVENT_TEXT_DIC = {
1:"Mass Production Start",
2:"Mass Production Finish",
3:"Edit screen switch",
4:"Model change",
5:"Operation mode change",
9:"Start origin return",
10:"Origin return complete",
11:"Origin return error",
13:"1 cycle start",
14:"Start continuous operation",
15:"1cycle operation is completed",
16:"Log message",
24:"Error reset",
34:"Production counter Up",
35:"Quantity counter Up",
36:"NG counter Up",
37:"Increment arbitrary counter",
}
#
MODEL_TEXT_DIC = {
1:"A011",
2:"B011",
3:"C011",
4:"D011",
5:"E011",
6:"F011",
7:"G011",
8:"H011",
9:"C012",
10:"D012",
11:"G012",
12:"H012",
13:"A013",
14:"B013",
15:"C013",
16:"D013",
17:"E013",
18:"F013",
19:"A020",
20:"B020",
21:"C020",
22:"D020",
23:"E020",
24:"F020",
25:"G020",
26:"H020",
}



