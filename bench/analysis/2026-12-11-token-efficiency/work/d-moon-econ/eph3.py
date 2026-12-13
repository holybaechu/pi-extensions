# Rule-based "shown once" results with a re-fetch penalty when a later turn uses the hidden text.
# saving if not used late: tok*(Pw-Pi) + tok*Pr*(later reads) - stub carry
# if used late: assume the model re-runs the command once: + one turn overhead + the result again at normal cost
import sys
sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/d-moon-econ')
from load import *
exec(open('D:/Projects/epsilon/.audit/edge3/work/d-moon-econ/eph_common.py').read())
