"""Descriptive observations. All boxes use local board units."""
import numpy as np
from PIL import ImageFilter

def luma(rgb):
    return (rgb.astype('f')*np.array([.2126,.7152,.0722],dtype='f')).sum(axis=-1)/255

def describe(panel,box):
    s=panel.rect(box)
    light=luma(panel.rgb[s])
    # Compare local detail at two scales to avoid scoring weave as a contour.
    view=panel.image(box,gray=True)
    sm=np.asarray(view.filter(ImageFilter.GaussianBlur(2)),float)
    low=np.asarray(view.filter(ImageFilter.GaussianBlur(9)),float)
    return dict(box=box,value=float(light.mean()),
                spread=float(np.percentile(light,90)-np.percentile(light,10)),
                detail=float(np.mean(abs(sm-low))/255),
                bright=float((light>.86).mean()),
                height_um=float(panel.height[s].mean()),mobile_um=float(panel.mobile[s].mean()))

def hierarchy(panel,focus,quiet):
    a,b=describe(panel,focus),describe(panel,quiet)
    return dict(focus=a,quiet=b,contrast_ratio=a['detail']/max(.001,b['detail']),
                value_gap=a['value']-b['value'])

def response(before,after,box,ink):
    """Change along the proposed pigment direction inside a fixed artist window.

    The upper quintile measures the body of a broken stroke without having to
    specify an outline. Values outside the window cannot improve this score.
    """
    rect=before.rect(box)
    base=before.rgb[rect].astype('f')
    delta=after.rgb[rect].astype('f')-base
    direction=np.array(list(bytes.fromhex(ink)),dtype='f')-base
    power=np.square(direction).sum(2)
    projection=(delta*direction).sum(2)/np.maximum(power,40**2)
    height=after.height[rect]-before.height[rect]
    return dict(color_step=float(np.clip(np.percentile(projection,80),0,1.5)),
                raise_um=float(np.maximum(0,np.percentile(height,90))),
                changed_fraction=float((np.linalg.norm(delta,axis=2)>12).mean()),
                edge_after=describe(after,box)['detail'])

def contour(panel,light,dark):
    """Difference of median values, independent of lighting or cast shadows."""
    def tone(box):return float(np.median(luma(panel.rgb[panel.rect(box)])))
    return abs(tone(light)-tone(dark))
