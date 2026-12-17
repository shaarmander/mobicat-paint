"""Validated SI controls for a physical easel study. Order matches Physics in physical.inc."""
import math

FIELDS = {
    'flow_s': (0, 0, 5),
    'tilt_deg': (0, 0, 90),
    'downhill_deg': (90, -360, 360),
    'viscosity_pa_s': (6, .05, 500),
    'yield_pa': (2, 0, 500),
    'surface_tension_n_m': (.032, 0, .1),
    'density_kg_m3': (1250, 700, 3000),
    'pour_ul': (0, 0, 5000),
    'lift_mm': (.18, 0, .4),
}


def parameters(mark):
    result = []
    for key, (default, low, high) in FIELDS.items():
        x = mark.get(key, default)
        if type(x) not in (int, float) or not math.isfinite(x) or not low <= x <= high:
            raise ValueError(f'{key} outside {low} to {high}')
        result.append(x)
    return result


def configure(source):
    defaults = source.get('physics', {})
    if not isinstance(defaults, dict) or set(defaults) - (FIELDS.keys() - {'pour_ul'}):
        raise ValueError('Unknown physical defaults')
    parameters(defaults)
    rows = []
    for original in source['marks']:
        m = {**defaults, **original}
        pour = m.get('action') == 'pour'
        parameters(m)
        if pour != (m.get('pour_ul', 0) > 0):
            raise ValueError('A pour needs action=pour and a positive pour_ul')
        if pour:
            if m.get('other') or 'supply_ul' in m or m.get('close'):
                raise ValueError('Pour uses one metered pigment without a brush insert')
            # The renderer already reserves a zero-hair path for a blade.
            # No blade contact is run for a stream.
            m.update(tool='knife', pressure=0, load=1, brush='stream')
        rows.append(m)
    return rows
