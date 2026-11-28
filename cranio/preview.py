"""NumPy adapter: a Blender snapshot goes through the same unified solver as the CLI."""
from .identity import active_components
from .observations import NORMAL_SKIP_REASON, SIGMA_SKIP_REASON
from .solver import Observation, build_prior, solve


def observations_from_snapshot(snapshot):
    """One Observation per snapshot marker with its declared sigma. Returns (observations, skipped).

    `weights` are already the explicit multipliers. A marker without sigma, or a NORMAL/MINIMUM or
    anisotropic marker without a normal, is skipped with the reason shared with the CLI.
    """
    fields = ('labels', 'verts', 'targets', 'weights', 'sigma_n', 'sigma_t', 'constraints', 'normals')
    expected = len(snapshot['labels'])
    for field in fields:
        if len(snapshot[field]) != expected:
            raise ValueError(f"Snapshot field '{field}' has {len(snapshot[field])} entries "
                             f"but 'labels' has {expected}")
    observations, skipped = [], []
    rows = zip(snapshot['labels'], snapshot['verts'], snapshot['targets'], snapshot['weights'],
               snapshot['sigma_n'], snapshot['sigma_t'], snapshot['constraints'], snapshot['normals'])
    for label, vertex, target, weight, sigma_n, sigma_t, constraint, normal in rows:
        if sigma_n is None or (sigma_t is None and constraint == 'FULL'):
            skipped.append((label, SIGMA_SKIP_REASON))
            continue
        if normal is None and (constraint != 'FULL' or sigma_n != sigma_t):
            skipped.append((label, NORMAL_SKIP_REASON))
            continue
        observations.append(Observation(
            label=label, vertex=int(vertex), target=tuple(float(c) for c in target), sigma_n=float(sigma_n),
            sigma_t=None if sigma_t is None else float(sigma_t), constraint=constraint,
            normal=None if normal is None else tuple(float(c) for c in normal), weight=float(weight)))
    return observations, skipped


def fitted_markers(snapshot):
    """(labels, vertices, targets) of the snapshot markers that become observations.

    The chords resolve against these only, as the CLI and the guided flow resolve them against
    their fitted markers: a chord whose skin endpoint has no sigma or normal is skipped (C6).
    """
    observations, _ = observations_from_snapshot(snapshot)
    return ([o.label for o in observations], [o.vertex for o in observations],
            [o.target for o in observations])


def fit_preview(model, snapshot, settings, prior=None):
    """Solve a snapshot. Returns (Solution, skipped [(label, reason)]).

    `settings` carries identity_subspace, prior_strength and prior_weight; `prior` is the
    load_prior dict or None. The Prior is built exactly as the CLI builds it. The optional
    snapshot key `feature_observations` (solver Observations, e.g. the eyes) is appended to the
    marker observations; absent means none.
    """
    observations, skipped = observations_from_snapshot(snapshot)
    observations = observations + list(snapshot.get('feature_observations', ()))
    active = active_components(model, settings.get('identity_subspace', 'all'))
    prior_object = build_prior(prior, active, float(settings.get('prior_strength', 1.)),
                               float(settings.get('prior_weight', 1.)))
    return solve(model, observations, snapshot.get('chords', ()), prior_object), skipped
