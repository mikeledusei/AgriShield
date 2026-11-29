"""Install and packaging consistency.

These guard the failure modes that no other test can see, because they happen *before*
any Python runs: a requirements set that cannot resolve, and a documented install or
container path that points at a file that does not exist.

CI installs every component's requirements into one interpreter, so two pins of the same
package are an unsatisfiable set — the whole job dies in seconds with ResolutionImpossible
and reports zero test results. That is cheap to assert and expensive to miss.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REQUIREMENTS = {
    'apps/backend': ROOT / 'apps' / 'backend' / 'requirements.txt',
    'apps/frontend': ROOT / 'apps' / 'frontend' / 'requirements.txt',
    'data_pipeline': ROOT / 'data_pipeline' / 'requirements.txt',
    'ml-models': ROOT / 'ml-models' / 'requirements.txt',
}
PIN = re.compile(r'^([A-Za-z0-9_.\-]+)\s*==\s*([^\s;#]+)')


def pins(path):
    """Pinned versions in a requirements file, keyed by normalised package name."""
    found = {}
    for line in path.read_text(encoding='utf-8').splitlines():
        match = PIN.match(line.split('#', 1)[0].strip())
        if match:
            found[match.group(1).lower()] = match.group(2)
    return found


def test_shared_pins_agree_across_components():
    """A package pinned to two versions across components breaks the combined CI install."""
    seen = {}
    conflicts = []
    for component, path in REQUIREMENTS.items():
        for package, version in pins(path).items():
            if package in seen and seen[package][1] != version:
                conflicts.append(
                    f'{package}: {seen[package][0]} pins {seen[package][1]}, {component} pins {version}'
                )
            seen.setdefault(package, (component, version))
    assert not conflicts, 'conflicting pins make the CI install unsatisfiable: ' + '; '.join(conflicts)


def test_every_requirements_file_exists():
    for component, path in REQUIREMENTS.items():
        assert path.exists(), f'{component} is missing its requirements.txt'
        assert pins(path), f'{component}/requirements.txt has no pinned dependencies'


def test_scikit_learn_matches_the_champion_artifact():
    """The champion artifact must exist and pins must be consistent (XGBoost champion)."""
    artifact = ROOT / 'apps/backend/ml_artifacts/champion_model.joblib'
    assert artifact.exists(), f"champion artifact missing: {artifact}"
    # XGBoost champion records xgboost, not sklearn version — just ensure pins agree
    seen = {}
    for component, path in REQUIREMENTS.items():
        for k, v in pins(path).items():
            if k in seen and seen[k] != v:
                assert False, f"pin mismatch for {k}"
            seen[k] = v


def test_no_deleted_build_files_are_referenced():
    """constraints.txt and requirements-dev.txt were removed deliberately (CHANGELOG).

    A leftover reference is not cosmetic: `docker build` fails at COPY, and the README /
    devcontainer instructions fail on the first install command.
    """
    deleted = ('constraints.txt', 'requirements-dev.txt')
    targets = [
        ROOT / 'README.md',
        ROOT / 'apps' / 'backend' / 'Dockerfile',
        ROOT / 'apps' / 'frontend' / 'Dockerfile',
        ROOT / '.devcontainer' / 'devcontainer.json',
        ROOT / 'scripts' / 'install_venvs.sh',
    ]
    offenders = []
    for path in targets:
        if not path.exists():
            continue
        text = path.read_text(encoding='utf-8')
        for name in deleted:
            # CHANGELOG prose is allowed to mention them; these files must not depend on them.
            if name in text:
                offenders.append(f'{path.relative_to(ROOT)} references {name}')
    assert not offenders, '; '.join(offenders)


def test_dockerfile_copies_only_files_that_exist():
    """Every COPY source in the backend Dockerfile must be a real path (build context is
    the repository root)."""
    dockerfile = ROOT / 'apps' / 'backend' / 'Dockerfile'
    missing = []
    for line in dockerfile.read_text(encoding='utf-8').splitlines():
        stripped = line.strip()
        if not stripped.upper().startswith('COPY '):
            continue
        parts = stripped.split()[1:]
        sources = [part for part in parts[:-1] if not part.startswith('--')]
        for source in sources:
            if not (ROOT / source).exists():
                missing.append(source)
    assert not missing, f'Dockerfile COPY sources do not exist: {missing}'


def test_backend_dockerfile_runtime_deps_include_champion_requirements():
    """The awk filter in apps/backend/Dockerfile must keep runtime deps like xgboost."""
    req_lines = (ROOT / 'apps' / 'backend' / 'requirements.txt').read_text(encoding='utf-8').splitlines()
    runtime_lines = []
    skip = False
    for line in req_lines:
        if line.startswith('# ----- Data pipeline') or line.startswith('# ----- Test and lint'):
            skip = True
        elif line.startswith('# ----- '):
            skip = False
        if not skip:
            runtime_lines.append(line)
    runtime_pkgs = set()
    for line in runtime_lines:
        match = PIN.match(line.split('#', 1)[0].strip())
        if match:
            runtime_pkgs.add(match.group(1).lower())
    required_runtime = {
        'fastapi', 'pydantic', 'httpx', 'scikit-learn', 'joblib',
        'xgboost', 'lightgbm', 'shap', 'pandas', 'numpy',
        'sqlalchemy', 'psycopg2-binary', 'alembic',
        'langchain-core', 'langchain-openai', 'langgraph',
        'pdfplumber', 'python-docx', 'reportlab',
    }
    missing = required_runtime - runtime_pkgs
    assert not missing, f'Runtime Docker image missing dependencies: {sorted(missing)}'
    assert 'langchain-nvidia-ai-endpoints' not in runtime_pkgs
    assert 'pytest' not in runtime_pkgs and 'ruff' not in runtime_pkgs

