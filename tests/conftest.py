from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np
import pytest

from cranio import workflow
from cranio.landmarks import LANDMARK_ORDER


def placed_row(vertex=0, **change):
    """A fully reviewed, used marker row (placed, included, depth entered)."""
    row = dict(placed=True, included=True, mapping_reviewed=True, normal_reviewed=True,
               kind='I', constraint='FULL', vertex=vertex, exclusion='', depth=2., direction='NORMAL',
               sigma_n=1., sigma_t=1., source='Fixture', note='Synthetic', target_consistent=True)
    row.update(change)
    return row


def unplaced_row(vertex=None, **change):
    """A catalog-menu row the user has not touched."""
    row = dict(placed=False, included=True, mapping_reviewed=False, normal_reviewed=False,
               kind='', constraint='FULL', vertex=vertex, exclusion='', depth=None, direction='',
               sigma_n=None, sigma_t=None, source='', note='', target_consistent=False)
    row.update(change)
    return row


def ready_state_data():
    """A guided-workflow state in which all 80 catalog markers are used and ready."""
    rows = {label: placed_row(index) for index, label in enumerate(LANDMARK_ORDER)}
    return dict(case={key: 'declared' for key, _ in workflow.CASE_FIELDS}, markers=rows,
                skull=dict(metric=True, sources=['skull'], unregistered=[], measured_mm=10.,
                           known_mm=10., tolerance_mm=.1, laterality=True),
                donor_verified=True, settings=dict(donor_revision=workflow.DONOR_REVISION, radius_mm=35.,
                                                   field_sigma_mm=10., k_sigma=3., protect=True))


@pytest.fixture
def user_tissue_table(tmp_path):
    """A valid user-supplied tissue table (schema.json) keyed by catalog IDs.

    Like the removed bundled defaults it carries central depths only: no SD, no
    source, no age range. Numbers are synthetic and not anatomical estimates.
    """
    import json
    from cranio import tissue

    def row(central):
        return dict(central_mm=central, estimator=None, sd_mm=None, p10_mm=None, p90_mm=None, n=None,
                    measurement_direction=None, direction_notes=None, notes='Synthetic fixture',
                    provenance='user_supplied')

    document = tissue.empty_table('user_fixture')
    document['landmarks'] = {'Nasion': row(6.), 'Rhinion': row(3.), 'Glabella': row(5.)}
    document['regions'] = {name: row(value) for name, value in (
        ('brow_median', 5.), ('punte_nazala', 3.), ('zigomatic', 8.5), ('infraorbital', 7.), ('barbie', 10.), ('scalp', 5.))}
    path = tmp_path / 'user_tissue_table.json'
    path.write_text(json.dumps(tissue.validate_table(document)[0], indent=2) + '\n', encoding='utf-8')
    return path


@pytest.fixture
def ready_state():
    return ready_state_data()


@pytest.fixture
def raw_v3_writer():
    """Deliberately malformed reader fixtures, bypassing the production writer."""
    import csv
    import json
    from cranio.io_csv import V3_MAGIC, V3_FIELDS
    def write(path, rows, metadata=None):
        meta = dict(metadata or {}, version=3, units='mm', coordinate_space='world')
        with open(path, 'w', newline='', encoding='utf-8') as stream:
            stream.write(V3_MAGIC+'\n# '+json.dumps(meta)+'\n')
            writer = csv.DictWriter(stream, fieldnames=V3_FIELDS, lineterminator='\n')
            writer.writeheader()
            writer.writerows(rows)
    return write


@pytest.fixture
def model_file(tmp_path):
    rng = np.random.default_rng(4)
    points = rng.normal(size=(12, 3)) * .04 + [0, .35, .09]
    groups = ['skin', 'ears', 'hockey_mask', 'forehead_region', 'left_temple_region', 'right_temple_region']
    weights = np.zeros((len(groups), len(points)), dtype=np.float32)
    weights[0] = 1
    path = tmp_path / 'model.npz'
    np.savez(path, template_vertex_positions=points.astype(np.float32),
             vertex_identity_basis=rng.normal(size=(3, 12, 3)).astype(np.float32) * .002,
             triangles=np.array([[0, 1, 2], [3, 4, 5]], dtype=np.int32),
             mirror_indices=np.arange(12, dtype=np.int32),
             vertex_groups=weights, vertex_group_names=np.asarray(groups))
    return path


@pytest.fixture
def marker_file(tmp_path, model_file):
    from cranio.backend import GNMBackend
    from cranio.io_csv import write_marker_csv_v3
    from cranio.validation import sha256_file
    model = GNMBackend(str(model_file)).load()
    rows = [dict(label=f'P{i}', vertex=i, placed=1, x=float(x), y=float(y), z=float(z),
                 weight=1, tissue_source='synthetic software fixture')
            for i, (x, y, z) in enumerate(model.mu)]
    path = tmp_path / 'markers.csv'
    write_marker_csv_v3(path, rows, {'model_sha256': sha256_file(model_file), 'synthetic': True})
    return path
