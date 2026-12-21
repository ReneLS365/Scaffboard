"""Saved 13 m side shared by the multi-side and packing tests."""


def legacy_side():
    # The unnamed v1 record predates the side picker. No generated name in storage.
    bays = [dict(id=f'b{i}', length=n) for i, n in enumerate([3000,3000,3000,2000,2000])]
    frames = [dict(id=f'r{i}', start=start, hoist=i==2)
              for i, start in enumerate(['66','80','66','66','80','66'])]
    levels = []
    for i, height in enumerate([1000,3000,5000,7000,9000]):
        parts = [dict(id=f'c{i}-{j}', kind='console', catalogId='company-044', bay=b['id'])
                 for j, b in enumerate(bays)]
        parts.append(dict(id=f'd{i}', kind='brace', bay='b0'))
        parts.append(dict(id=f'l{i}', kind='ladder', bay='b3' if i==4 else 'b2'))
        level = dict(id=f'floor{i}', height=height, role='work', parts=parts)
        if i:
            level['anchors'] = dict(id=f'a{i}', qty=6, catalogId=None)
        else:
            parts.append(dict(id='door', kind='swap', bay='b3'))
        levels.append(level)
    return dict(id='original', version=1, job='facade', target=13000, door=10000,
                bays=bays, frames=frames, levels=levels)
