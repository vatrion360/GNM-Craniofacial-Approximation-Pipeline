import copy
import json

import numpy as np
import pytest

from cranio import surface_origin as origin
from cranio.backend import GNMBackend
from cranio.config import PipelineConfig
from cranio.io_csv import read_marker_csv,write_marker_csv_v3
from cranio.pipeline import run_pipeline
from cranio.record import compile_record
from cranio.uncertainty import main


def policy():
    return dict(schema='gnm.origin-factors.v1',case_id='fixture',status='calibrate',source='Synthetic factors only',
                mirrored=dict(weight_factor=.5,placement_sd_factor=2.),
                donor=dict(weight_factor=.25,placement_sd_factor=3.))


@pytest.mark.parametrize('key,value',[('weight_factor',0),('weight_factor',2),('placement_sd_factor',.5),
    ('placement_sd_factor',float('inf')),('placement_sd_factor',True)])
def test_reject_invalid_factors(key,value):
    p=policy()
    p['donor'][key]=value
    with pytest.raises(ValueError):
        origin.policy(p)


def test_named_origins_survive_csv_fit_record_and_mc(tmp_path,model_file):
    model=GNMBackend(str(model_file)).load()
    p=policy()
    rows=[]
    meta=dict(case_id='fixture',face_origins={},face_origin_policy=p,face_origin_base_weights={})
    plac={}
    expected=[]
    for i,(xyz,kind) in enumerate(zip(model.mu,['original','mirrored','donor','original','mirrored','donor'])):
        k='P'+str(i)
        bone=(xyz-[0,0,1]).tolist()
        rec=dict(origin=kind,polygon=i,point_mm=bone,source_id=kind,geometry_sha256='c'*64,lineage_sha256='e'*64)
        meta['face_origins'][k]=rec
        meta['face_origin_base_weights'][k]=.8
        factor=1 if kind=='original' else p[kind]['weight_factor']
        expected.append(.8*factor)
        rows.append(dict(label=k,vertex=i,placed=1,weight=expected[-1],x=xyz[0],y=xyz[1],z=xyz[2],
            bone_x=bone[0],bone_y=bone[1],bone_z=bone[2],tissue_depth_mm=1,tissue_source='Synthetic fixture',
            bone_source_id=kind,bone_source_geometry_sha256='c'*64,bone_status='observed' if kind=='original' else 'reconstructed'))
        plac[k]=dict(sigma_mm=.2,source='Synthetic baseline')
    csv=tmp_path/'markers.csv'
    write_marker_csv_v3(csv,rows,meta)
    t,_,m=read_marker_csv(csv,{},{})
    assert [v.weight for v in t]==expected
    conf=PipelineConfig(input=str(csv),npz=str(model_file),output=str(tmp_path/'fit.obj'),sigma_n_mm=1., sigma_t_mm=1.)
    assert run_pipeline(conf)==0
    from pathlib import Path
    record=compile_record(json.loads(Path(conf.output_json).read_text()))
    assert [r['provenance']['face_origin']['origin'] for r in record['markers']]==[r['bone_source_id'] for r in rows]
    sp=tmp_path/'sd.json'
    sp.write_text(json.dumps(dict(schema_version=1,placement=plac)))
    ensemble=tmp_path/'mc.json'
    assert main(['--placement',str(sp),'--input',str(csv),'--npz',str(model_file),'--output',str(ensemble),
                 '--samples','2','--seed','17','--sigma-n-mm','1','--sigma-t-mm','1'])==0
    a=json.loads(ensemble.read_text())
    sd=np.array([.2,.4,.6,.2,.4,.6])
    np.testing.assert_allclose([a['placement'][r['label']]['sigma_mm'] for r in rows],sd)
    np.testing.assert_allclose(a['placement_draws_mm'],np.random.Generator(np.random.PCG64(17)).normal(size=(2,6,3))*sd[None,:,None])
    # The fit weight is the face-origin factor only; the catalog base weight never reaches it.
    assert a['weights']==[w/.8 for w in expected]
    empty=copy.deepcopy(plac)
    empty['P1']['sigma_mm']=None
    m['face_origin_policy']['donor']['placement_sd_factor']=None
    out=origin.apply_sd(empty,m)
    assert out['P1']['sigma_mm'] is None and out['P2']['sigma_mm'] is None
    bad=copy.deepcopy(meta)
    bad['face_origin_base_weights']['P1']=1
    with pytest.raises(ValueError,match='CSV weight'):
        write_marker_csv_v3(tmp_path/'bad.csv',rows,bad)
    bad=copy.deepcopy(meta)
    bad['face_origins']['P1']['origin']='original'
    with pytest.raises(ValueError,match='disagrees'):
        write_marker_csv_v3(tmp_path/'bad.csv',rows,bad)


def test_origin_policy_csv_with_old_labels_reads_under_catalog_ids(tmp_path):
    """Rows, receipts and pre-factor weights written under pre-catalog labels validate and come back keyed by ID."""
    from cranio.catalog import BY_ID,canonical_label
    p=policy()
    old,kinds=['Orbita_Dr_Ext','Suborbitale_St','Zygion_Dr'],['original','mirrored','donor']
    new=['Ectoconchion_Right','Orbitale_Left','Zygion_Right']
    meta=dict(case_id='fixture',face_origin_policy=p,face_origins={},face_origin_base_weights={})
    rows=[]
    for i,(label,kind) in enumerate(zip(old,kinds)):
        bone=[10.*i,0.,0.]
        meta['face_origins'][label]=dict(origin=kind,polygon=i,point_mm=bone,source_id=kind,
                                         geometry_sha256='c'*64,lineage_sha256='e'*64)
        meta['face_origin_base_weights'][label]=.8
        factor=1 if kind=='original' else p[kind]['weight_factor']
        rows.append(dict(label=label,vertex=BY_ID[canonical_label(label)].gnm_vertex,placed=1,weight=.8*factor,
            x=bone[0],y=bone[1]+5.,z=bone[2],bone_x=bone[0],bone_y=bone[1],bone_z=bone[2],tissue_depth_mm=5.,
            tissue_source='Synthetic fixture',bone_source_id=kind,bone_source_geometry_sha256='c'*64,
            bone_status='observed' if kind=='original' else 'reconstructed'))
    path=tmp_path/'old-labels.csv'
    write_marker_csv_v3(path,rows,meta)  # the writer validates the file through the reader
    targets,_,m=read_marker_csv(path,{},{})
    assert [t.label for t in targets]==new and [t.weight for t in targets]==[.8,.4,.2]
    assert set(m['face_origins'])==set(m['face_origin_base_weights'])==set(m['marker_records'])==set(new)
    for label,kind,source in zip(new,kinds,old):
        record=m['marker_records'][label]
        assert record['face_origin']==meta['face_origins'][source] and record['face_origin']['origin']==kind
        assert record['weight_before_origin_factor']==.8
    # Metadata keyed by catalog IDs validates the same old-label rows.
    keyed=dict(meta,face_origins={canonical_label(k):v for k,v in meta['face_origins'].items()},
               face_origin_base_weights={canonical_label(k):v for k,v in meta['face_origin_base_weights'].items()})
    write_marker_csv_v3(tmp_path/'id-keys.csv',rows,keyed)
    assert [t.label for t in read_marker_csv(tmp_path/'id-keys.csv',{},{})[0]]==new
    # Two spellings of one landmark are refused, never merged.
    both=copy.deepcopy(meta)
    both['face_origin_base_weights']['Zygion_Right']=.8
    with pytest.raises(ValueError,match='Duplicate landmark'):
        write_marker_csv_v3(tmp_path/'both.csv',rows,both)
