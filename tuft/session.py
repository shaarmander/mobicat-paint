"""Use the dense engine from an agent. Physical previews use single-threaded fork."""
import os
from atelier.easel import Easel
from practice.brushes import ROOT,SETUP

class PhysicalEasel(Easel):
    def __init__(self,folder,side=200,ground=None,*,backend=None):
        self.backend=backend or os.environ.get('MOBICAT_BACKEND','cpu')
        if self.backend not in ('cpu','cuda'):raise ValueError('Unknown contact backend')
        env=dict(os.environ,MOBICAT_BACKEND=self.backend,
                 MOBICAT_CUBIN=os.environ.get('MOBICAT_CUBIN',str(ROOT/'tuft/sm_120.cubin')))
        if self.backend=='cpu':env['OMP_NUM_THREADS']='1'
        super().__init__(folder,side,ground,engine=ROOT/'tuft-paint',
                         setup='tuft packed\n'+SETUP,env=env)

    def look(self,preview=None):
        if self.backend=='cuda' and preview is not None:
            raise ValueError('Use cpu for forked previews, cuda for committed replays')
        return super().look(preview)
