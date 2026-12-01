"""
ranking_msc.rules
~~~~~~~~~~~~~~~~~

Submódulo de regras de validação.

Cada regra fica em seu próprio arquivo (r082.py, r083.py…).
Ao criar uma regra nova, importe-a aqui para que o @register_rule
a registre automaticamente no RULE_REGISTRY.

Exemplo:
    from ranking_msc.rules.r082 import R082  # noqa: F401
"""

from ranking_msc.rules.r001 import R001  # noqa: F401
from ranking_msc.rules.r0010 import R0010  # noqa: F401
from ranking_msc.rules.r0011 import R0011  # noqa: F401
from ranking_msc.rules.r002 import R002  # noqa: F401
from ranking_msc.rules.r003 import R003  # noqa: F401
from ranking_msc.rules.r004 import R004  # noqa: F401
from ranking_msc.rules.r005 import R005  # noqa: F401
from ranking_msc.rules.r006 import R006  # noqa: F401
from ranking_msc.rules.r007 import R007  # noqa: F401
from ranking_msc.rules.r008 import R008  # noqa: F401
from ranking_msc.rules.r009 import R009  # noqa: F401
from ranking_msc.rules.r010 import R010  # noqa: F401
from ranking_msc.rules.r011 import R011  # noqa: F401
from ranking_msc.rules.r012 import R012  # noqa: F401
from ranking_msc.rules.r020 import R020  # noqa: F401
from ranking_msc.rules.r021 import R021  # noqa: F401
from ranking_msc.rules.r022 import R022  # noqa: F401
from ranking_msc.rules.r023 import R023  # noqa: F401
from ranking_msc.rules.r024 import R024  # noqa: F401
from ranking_msc.rules.r025 import R025  # noqa: F401
from ranking_msc.rules.r026 import R026  # noqa: F401
from ranking_msc.rules.r027 import R027  # noqa: F401
from ranking_msc.rules.r028 import R028  # noqa: F401
from ranking_msc.rules.r029 import R029  # noqa: F401
from ranking_msc.rules.r030 import R030  # noqa: F401
from ranking_msc.rules.r031 import R031  # noqa: F401
from ranking_msc.rules.r032 import R032  # noqa: F401
from ranking_msc.rules.r033 import R033  # noqa: F401
from ranking_msc.rules.r034 import R034  # noqa: F401
from ranking_msc.rules.r035 import R035  # noqa: F401
from ranking_msc.rules.r036 import R036  # noqa: F401
from ranking_msc.rules.r037 import R037  # noqa: F401
from ranking_msc.rules.r038 import R038  # noqa: F401
from ranking_msc.rules.r039 import R039  # noqa: F401
from ranking_msc.rules.r040 import R040  # noqa: F401
from ranking_msc.rules.r041 import R041  # noqa: F401
from ranking_msc.rules.r042 import R042  # noqa: F401
from ranking_msc.rules.r043 import R043  # noqa: F401
from ranking_msc.rules.r044 import R044  # noqa: F401
from ranking_msc.rules.r045 import R045  # noqa: F401
from ranking_msc.rules.r046 import R046  # noqa: F401
from ranking_msc.rules.r047 import R047  # noqa: F401
from ranking_msc.rules.r048 import R048  # noqa: F401
from ranking_msc.rules.r050 import R050  # noqa: F401
from ranking_msc.rules.r051 import R051  # noqa: F401
from ranking_msc.rules.r052 import R052  # noqa: F401
from ranking_msc.rules.r053 import R053  # noqa: F401
from ranking_msc.rules.r054 import R054  # noqa: F401
from ranking_msc.rules.r055 import R055  # noqa: F401
from ranking_msc.rules.r060 import R060  # noqa: F401
from ranking_msc.rules.r061 import R061  # noqa: F401
from ranking_msc.rules.r062 import R062  # noqa: F401
from ranking_msc.rules.r063 import R063  # noqa: F401
from ranking_msc.rules.r064 import R064  # noqa: F401
from ranking_msc.rules.r065 import R065  # noqa: F401
from ranking_msc.rules.r066 import R066  # noqa: F401
from ranking_msc.rules.r067 import R067  # noqa: F401
from ranking_msc.rules.r068 import R068  # noqa: F401
from ranking_msc.rules.r069 import R069  # noqa: F401
from ranking_msc.rules.r070 import R070  # noqa: F401
from ranking_msc.rules.r071 import R071  # noqa: F401
from ranking_msc.rules.r072 import R072  # noqa: F401
from ranking_msc.rules.r073 import R073  # noqa: F401
from ranking_msc.rules.r074 import R074  # noqa: F401
from ranking_msc.rules.r080 import R080  # noqa: F401
from ranking_msc.rules.r081 import R081  # noqa: F401
from ranking_msc.rules.r082 import R082  # noqa: F401
from ranking_msc.rules.r083 import R083  # noqa: F401
from ranking_msc.rules.r084 import R084  # noqa: F401
from ranking_msc.rules.r085 import R085  # noqa: F401
from ranking_msc.rules.r086 import R086  # noqa: F401
from ranking_msc.rules.r087 import R087  # noqa: F401
from ranking_msc.rules.r088 import R088  # noqa: F401
from ranking_msc.rules.r089 import R089  # noqa: F401
from ranking_msc.rules.r090 import R090  # noqa: F401
from ranking_msc.rules.r091 import R091  # noqa: F401
from ranking_msc.rules.r092 import R092  # noqa: F401
from ranking_msc.rules.r093 import R093  # noqa: F401
from ranking_msc.rules.r094 import R094  # noqa: F401
from ranking_msc.rules.r095 import R095  # noqa: F401
from ranking_msc.rules.r096 import R096  # noqa: F401
from ranking_msc.rules.r097 import R097  # noqa: F401
from ranking_msc.rules.r098 import R098  # noqa: F401
from ranking_msc.rules.r099 import R099  # noqa: F401
from ranking_msc.rules.r100 import R100  # noqa: F401
from ranking_msc.rules.r101 import R101  # noqa: F401
from ranking_msc.rules.r102 import R102  # noqa: F401
from ranking_msc.rules.r103 import R103  # noqa: F401
from ranking_msc.rules.r104 import R104  # noqa: F401
from ranking_msc.rules.r105 import R105  # noqa: F401
from ranking_msc.rules.r106 import R106  # noqa: F401
from ranking_msc.rules.r107 import R107  # noqa: F401
from ranking_msc.rules.r108 import R108  # noqa: F401
from ranking_msc.rules.r109 import R109  # noqa: F401
from ranking_msc.rules.r110 import R110  # noqa: F401
from ranking_msc.rules.r111 import R111  # noqa: F401
from ranking_msc.rules.r112 import R112  # noqa: F401
from ranking_msc.rules.r113 import R113  # noqa: F401
from ranking_msc.rules.r114 import R114  # noqa: F401
from ranking_msc.rules.r115 import R115  # noqa: F401
from ranking_msc.rules.r116 import R116  # noqa: F401
from ranking_msc.rules.r117 import R117  # noqa: F401
from ranking_msc.rules.r118 import R118  # noqa: F401
from ranking_msc.rules.r119 import R119  # noqa: F401
from ranking_msc.rules.r120 import R120  # noqa: F401
from ranking_msc.rules.r121 import R121  # noqa: F401
from ranking_msc.rules.r122 import R122  # noqa: F401
from ranking_msc.rules.r123 import R123  # noqa: F401
from ranking_msc.rules.r124 import R124  # noqa: F401
