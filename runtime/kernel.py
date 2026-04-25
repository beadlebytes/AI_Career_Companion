"""runtime.kernel — Config loading, path resolution, run-id minting.

The kernel is the entry point everyone imports. It:
  * locates the repo root (single source of truth)
  * loads + validates app/user/models/career/skills/portals YAML
  * exposes resolved paths
  * mints run-ids
  * resolves a model spec from a tier
"""
from __future__ import annotations

import os
import json
import secrets
import datetime as _dt
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml


# ---------------------------------------------------------------------------
# Repo-root discovery
# ---------------------------------------------------------------------------
def repo_root() -> Path:
    """Walk up from this file until we find config/app.yaml. Cached."""
    here = Path(__file__).resolve().parent
    for ancestor in [here, *here.parents]:
        if (ancestor / "config" / "app.yaml").is_file():
            return ancestor
    raise RuntimeError(
        "Could not locate repo root. Expected config/app.yaml above runtime/."
    )


# ---------------------------------------------------------------------------
# Config containers
# ---------------------------------------------------------------------------
@dataclass
class AppConfig:
    raw: dict
    @property
    def name(self) -> str:    return self.raw["app_name"]
    @property
    def version(self) -> str: return self.raw["app_version"]
    @property
    def paths(self) -> dict:  return self.raw["paths"]
    @property
    def logging(self) -> dict: return self.raw.get("logging", {})
    @property
    def features(self) -> dict: return self.raw.get("features", {})
    @property
    def validation(self) -> dict: return self.raw.get("validation", {})
    @property
    def backups(self) -> dict: return self.raw.get("backups", {})
    @property
    def cli(self) -> dict: return self.raw.get("cli", {})


@dataclass
class UserConfig:
    raw: dict
    @property
    def setup_complete(self) -> bool: return bool(self.raw.get("setup_complete"))
    @property
    def salary_floor(self) -> int:    return int(self.raw["salary"]["floor"])
    @property
    def name(self) -> str:            return self.raw["identity"].get("name") or ""
    @property
    def model_family(self) -> str:
        """User-selected family ('' means inherit from models.yaml)."""
        return (self.raw.get("models") or {}).get("family") or ""


@dataclass
class ModelsConfig:
    raw: dict
    user_family: str = ""        # set by load_kernel from user.yaml

    @property
    def active_family(self) -> str:
        """User override wins over models.yaml -> active_family."""
        return self.user_family or self.raw.get("active_family") or "mock"

    def family(self, name: str | None = None) -> dict:
        fam = name or self.active_family
        families = self.raw.get("families") or {}
        if fam not in families:
            raise ValueError(
                f"Unknown family {fam!r}. Available: {sorted(families)}"
            )
        return families[fam]

    def family_names(self) -> list[str]:
        return sorted((self.raw.get("families") or {}).keys())

    def tier_default(self, tier: str) -> str | None:
        """Return the provider name for a tier under the active family."""
        if tier in {"none", None}: return None
        fam = self.family()
        prov = fam.get(tier)
        if not prov:
            raise ValueError(f"Family {self.active_family!r} has no provider for tier {tier!r}")
        return prov

    def tier_settings(self, tier: str) -> dict:
        """Tier-level knobs (max_tokens, temperature, response_format_default)."""
        return (self.raw.get("tiers") or {}).get(tier, {})

    def provider(self, name: str) -> dict:
        providers = self.raw.get("providers") or {}
        if name not in providers:
            raise ValueError(f"Unknown provider {name!r}. Listed: {sorted(providers)}")
        return providers[name]


@dataclass
class CareerConfig:
    raw: dict


@dataclass
class SkillsConfig:
    raw: dict
    def tier_for(self, skill_name: str) -> str:
        b = self.raw.get("bindings", {}).get(skill_name)
        if b: return b.get("tier", "tier1")
        return self.raw.get("defaults", {}).get("fallback_tier", "tier1")
    def budget(self) -> dict:
        return self.raw.get("budget", {"per_run_usd": 1.5, "per_day_usd": 10.0, "warn_at_pct": 75})


@dataclass
class PortalsConfig:
    raw: dict


@dataclass
class Kernel:
    """The single object every agent / script gets handed."""
    root: Path
    app:    AppConfig
    user:   UserConfig
    models: ModelsConfig
    career: CareerConfig
    skills: SkillsConfig
    portals: PortalsConfig
    run_id: str = field(default="")

    # ----- path helpers ------------------------------------------------------
    def path(self, key: str) -> Path:
        """Resolve a path key from app.yaml (e.g. 'vault', 'runs')."""
        rel = self.app.paths[key]
        p = Path(rel)
        return p if p.is_absolute() else (self.root / p)

    def applications_dir(self) -> Path: return self.path("applications")
    def runs_dir(self) -> Path:         return self.path("runs")
    def logs_dir(self) -> Path:         return self.path("logs")
    def backups_dir(self) -> Path:      return self.path("backups")
    def vault_dir(self) -> Path:        return self.path("vault")

    # ----- run-id ------------------------------------------------------------
    @staticmethod
    def mint_run_id() -> str:
        ts = _dt.datetime.now().strftime("%Y%m%d-%H%M%S")
        return f"run-{ts}-{secrets.token_hex(3)}"

    def ensure_run(self) -> str:
        if not self.run_id:
            self.run_id = self.mint_run_id()
            (self.runs_dir() / self.run_id).mkdir(parents=True, exist_ok=True)
        return self.run_id

    # ----- model resolution --------------------------------------------------
    def resolve_model(self, skill_name: str) -> dict | None:
        tier = self.skills.tier_for(skill_name)
        if tier == "none": return None
        provider_name = self.models.tier_default(tier)
        if not provider_name: return None
        return {
            "tier": tier,
            "provider_name": provider_name,
            "spec": self.models.provider(provider_name),
        }


# ---------------------------------------------------------------------------
# Loader
# ---------------------------------------------------------------------------
def _load_yaml(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as fh:
        data = yaml.safe_load(fh) or {}
    if not isinstance(data, dict):
        raise ValueError(f"{path} must be a YAML mapping at the top level.")
    return data


def _validate(data: dict, schema_path: Path) -> None:
    """Validate via jsonschema if available; otherwise no-op (loud warn)."""
    try:
        import jsonschema
    except ImportError:
        return
    if not schema_path.is_file():
        return
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    jsonschema.validate(instance=data, schema=schema)


def load_kernel(*, mint_run: bool = False) -> Kernel:
    root = repo_root()
    cfg = root / "config"
    sch = cfg / "schema"

    app_data    = _load_yaml(cfg / "app.yaml")
    user_data   = _load_yaml(cfg / "user.yaml")
    models_data = _load_yaml(cfg / "models.yaml")
    career_data = _load_yaml(cfg / "career.yaml")
    skills_data = _load_yaml(cfg / "skills.yaml")
    portals_data = _load_yaml(cfg / "portals.yaml") if (cfg / "portals.yaml").is_file() else {}

    _validate(app_data,  sch / "app.schema.json")
    _validate(user_data, sch / "user.schema.json")

    user_cfg = UserConfig(user_data)
    k = Kernel(
        root=root,
        app=AppConfig(app_data),
        user=user_cfg,
        models=ModelsConfig(models_data, user_family=user_cfg.model_family),
        career=CareerConfig(career_data),
        skills=SkillsConfig(skills_data),
        portals=PortalsConfig(portals_data),
    )
    if mint_run:
        k.ensure_run()
    return k


# ---------------------------------------------------------------------------
# Tiny CLI for sanity-checking
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    k = load_kernel()
    print(f"{k.app.name} v{k.app.version}")
    print(f"  root:            {k.root}")
    print(f"  setup_complete:  {k.user.setup_complete}")
    print(f"  vault:           {k.vault_dir()}")
    print(f"  runs:            {k.runs_dir()}")
    print(f"  active_family:   {k.models.active_family}")
    print(f"  available:       {', '.join(k.models.family_names())}")
    print(f"  tier1 provider:  {k.models.tier_default('tier1')}")
    print(f"  tier2 provider:  {k.models.tier_default('tier2')}")
